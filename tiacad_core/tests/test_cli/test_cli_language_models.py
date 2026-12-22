"""Every command works on a TiaCAD language model, not only on the YAML it was first written for."""

import json
import threading

import pytest

from tiacad_core.cli import main
from tiacad_core.watcher import FileWatcher

MODEL = """thick = 4
plate = box(width=40, depth=30, height=thick, left=0, front=0, bottom=0)
pin = cylinder(d=6, length=20, start=[20, 15, 14])
lid = box(width=10, depth=10, height=2, left=0, front=0, bottom=plate.top + 1.5)
expect(plate, top=4)
export(plate, pin, lid)
"""


@pytest.fixture
def model(tmp_path):
    path = tmp_path / "m.tiacad"
    path.write_text(MODEL)
    return path


@pytest.mark.parametrize("command", ["validate", "info", "check", "verify", "audit", "validate-geometry"])
def test_command_accepts_it(command, model, capsys):
    assert main([command, str(model)]) == 0
    assert "(?)" not in capsys.readouterr().out


@pytest.mark.parametrize("a, b, distance", [
    ("plate.top", "lid.bottom", 1.5), ("plate", "lid", 1.5), ("plate", "pin.start", 10),
    ("pin.start", "pin.end", 20), ("plate.top.center", "pin.start", 10), ("plate.left", "[-3, 15, 2]", 3),
])
def test_measure(a, b, distance, model, capsys):
    assert main(["measure", str(model), a, b, "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["distance"] == pytest.approx(distance)


def test_measure_says_what_it_takes(model, capsys):
    assert main(["measure", str(model), "thick", "plate"]) == 1
    assert "measure takes a piece (plate), a side (plate.top), or a point" in capsys.readouterr().err


def test_geometry_is_validated_for_every_export(model, capsys):
    assert main(["validate-geometry", str(model)]) == 0
    out = capsys.readouterr().out
    assert all(f"Validating part: {name}" in out for name in ("plate", "pin", "lid"))


def test_debug_bundle_holds_the_source_and_the_contract(model, tmp_path):
    first, second = tmp_path / "one", tmp_path / "two"
    assert main(["debug", str(model), "--bundle", str(first), "--no-trust-render"]) == 0
    steps = {n["name"]: n for n in json.loads((first / "build_trace.json").read_text())["nodes"]}
    assert steps["lid"]["spec"]["source"].startswith("box(") and steps["lid"]["spec"]["line"] == 4
    model.write_text(MODEL.replace("thick = 4", "thick = 5"))
    assert main(["debug", str(model), "--bundle", str(second), "--compare", str(first), "--no-trust-render"]) == 0
    assert "plate" in [p["name"] for p in json.loads((second / "compare_report.json").read_text())["changed_parts"]]
    contract = json.loads((second / "contract_report.json").read_text())
    assert contract["ok"] is False and "expected=4" in contract["violations"][0]["message"]


def test_watch_rebuilds_checks_and_follows_used_files(tmp_path):
    part, model = tmp_path / "part.tiacad", tmp_path / "m.tiacad"
    part.write_text("w = 10\nblock = box(width=w, depth=5, height=5)\nexport(block)\n")
    model.write_text('block = use("./part.tiacad").block\nexpect(block, bbox=[10, 5, 5])\nexport(block)\n')
    results, seen = [], threading.Event()

    def on_rebuild(result):
        results.append(result)
        seen.set()

    watcher = FileWatcher(model, on_rebuild, debounce=0.05, export_path=tmp_path / "out.stl")
    thread = threading.Thread(target=watcher.start, daemon=True)
    thread.start()
    assert seen.wait(20) and results[0].ok and (tmp_path / "out.stl").exists()
    seen.clear()
    for _ in range(20):                         # the observer may need a moment before it sees changes
        part.write_text("w = 12\nblock = box(width=w, depth=5, height=5)\nexport(block)\n")
        if seen.wait(1):
            break
    watcher.stop()
    thread.join(10)
    assert "expected=10" in results[-1].error
