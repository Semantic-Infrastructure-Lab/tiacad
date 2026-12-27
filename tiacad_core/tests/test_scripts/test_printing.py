"""The print scripts (slice_orca, gcode_report, gcode_wall_check, print_part, tray_batch) without running a slicer."""

import re
import sys
from pathlib import Path

import pytest
import trimesh

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts"))

import gcode_report  # noqa: E402
import gcode_wall_check  # noqa: E402
import print_part  # noqa: E402
import slice_orca  # noqa: E402

HEADER = "; estimated printing time (normal mode) = 0d 0h 5m 2s\n; total filament used [g] = 3.50\nM83\n"


@pytest.fixture
def fake_profiles(monkeypatch):
    """Profiles that only record their own name, so a test sees exactly what the script sets."""
    monkeypatch.setattr(slice_orca, "resolve", lambda root, kind, name: {"official": name})


def square(z, kind, x0=100.0, size=20.0, e=1.0):
    """One closed square of extrusion on layer z."""
    x1, y0, y1 = x0 + size, 100.0, 100.0 + size
    return (f";LAYER_CHANGE\n;Z:{z}\n;TYPE:{kind}\nG1 X{x0} Y{y0}\n"
            + "".join(f"G1 X{x} Y{y} E{e}\n" for x, y in ((x1, y0), (x1, y1), (x0, y1), (x0, y0))))


def write(path, *layers):
    path.write_text(HEADER + "".join(layers))
    return path


# --- slice_orca: settings ---

def test_a_part_does_not_inherit_the_tray_recipe(fake_profiles):
    _, process, _ = slice_orca.profiles(None, 4, "0.4")
    tray_only = {"sparse_infill_density", "sparse_infill_pattern", "wall_loops", "outer_wall_line_width"}
    assert not tray_only & set(process)
    assert process["wall_generator"] == "arachne"


def test_wide_nozzle_goes_on_the_body_slot_only(fake_profiles):
    machine, process, filaments = slice_orca.profiles(None, 3, "0.8")
    assert machine["nozzle_diameter"] == ["0.4", "0.4", "0.8", "0.4"]
    assert process["layer_height"] == "0.28"
    assert ["filament_retraction_length" in f for f in filaments] == [False, False, True, False]


def test_process_items_win_and_the_last_one_wins(fake_profiles):
    _, process, _ = slice_orca.profiles(None, 3, "0.8", supports="bed", process=["wall_loops=1", "wall_loops=5"])
    assert process["wall_loops"] == "5"
    assert (process["enable_support"], process["support_on_build_plate_only"]) == ("1", "1")


@pytest.mark.parametrize("material", slice_orca.MATERIALS)
def test_material_picks_the_filament_profile(fake_profiles, material):
    _, _, filaments = slice_orca.profiles(None, 3, "0.8", material=material)
    assert {f["official"] for f in filaments} == {slice_orca.MATERIALS[material]}


def test_command_passes_one_slot_per_mesh(tmp_path):
    one = slice_orca.command(tmp_path, ["a.stl"], (3,), "a.gcode.3mf", arrange=True)
    two = slice_orca.command(tmp_path, ["a.stl", "b.stl"], (3, 2), "a.gcode.3mf", arrange=False)
    assert one[one.index("--load-filament-ids") + 1] == "3" and one[-1] == "a.stl"
    assert two[two.index("--load-filament-ids") + 1] == "3,2" and two[-2:] == ["a.stl", "b.stl"]
    assert one[one.index("--arrange") + 1] == "1" and two[two.index("--arrange") + 1] == "0"


def test_a_folder_the_sandbox_cannot_see_is_refused():
    with pytest.raises(SystemExit, match="flatpak cannot see"):
        slice_orca.visible("/usr/share/part.stl")
    assert slice_orca.visible(Path.home() / "part.stl") == (Path.home() / "part.stl").resolve()


def test_slots_match_the_installed_setup_table():
    """PRINTERS.md is what a person updates at the printer; the script's table must follow it."""
    text = (REPO / "docs/developer/PRINTERS.md").read_text()
    rows = re.findall(r"^\| (\d) \| (\w+)[^|]*\| \**([\d.]+) mm", text, re.M)
    assert {int(n): (color, nozzle) for n, color, nozzle in rows} == \
        {n: (slot.color, slot.nozzle) for n, slot in slice_orca.SLOTS.items()}


# --- reading the G-code back ---

def test_report_counts_support_bridge_and_placement(tmp_path):
    gcode = write(tmp_path / "p.gcode", square(0.2, "Outer wall"), square(0.4, "Bridge", size=12.0),
                  square(0.4, "Support"), square(0.4, "Support interface"))
    found = gcode_report.report(gcode, gcode_wall_check.read_moves(gcode))
    assert (found.time, found.grams, found.bridge) == ("5m 2s", 3.5, 12.0)
    assert found.support == pytest.approx(0.5)
    assert found.extents == (100.0, 120.0, 100.0, 120.0)
    assert found.purge == pytest.approx((96.0 ** 2 + 100.0 ** 2) ** 0.5)


@pytest.fixture
def cube(tmp_path):
    box = trimesh.creation.box((20, 20, 10))
    box.apply_translation((0, 0, 5))
    box.export(tmp_path / "cube.stl")
    return tmp_path / "cube.stl"


def plate(kind="Outer wall", x0=100.0):
    return [square(round(0.5 * i, 2), kind, x0) for i in range(1, 21)]


def test_support_only_layers_do_not_hide_the_walls(tmp_path, cube):
    """TCAD-68: a support layer nearer the sampled height was taken as the layer to compare."""
    support = [square(z, "Support", x0=108.0, size=4.0) for z in (2.501, 5.001, 7.501)]
    gcode = write(tmp_path / "p.gcode", *plate(), *support)
    assert gcode_wall_check.walls_ok(gcode_wall_check.check(gcode_wall_check.read_moves(gcode), [cube]))


def test_a_good_plate_keeps_its_name(tmp_path, cube):
    gcode = write(tmp_path / "plate_1.gcode", *plate())
    slice_orca.inspect(gcode, cube)
    assert gcode.exists()


def test_a_plate_that_lost_a_wall_is_renamed(tmp_path, cube):
    three_sides = [layer.rsplit("G1", 1)[0] for layer in plate()]
    gcode = write(tmp_path / "plate_1.gcode", *three_sides)
    (tmp_path / "cube.gcode.3mf").write_text("same G-code")
    with pytest.raises(SystemExit, match="do not print"):
        slice_orca.inspect(gcode, cube)
    assert sorted(p.name for p in tmp_path.glob("WALLS*")) == ["WALLS_MISSING_cube.gcode.3mf", "WALLS_MISSING_plate_1.gcode"]
    assert not gcode.exists()


def test_a_plate_over_the_purge_line_is_renamed(tmp_path, cube):
    text = HEADER + "".join(plate(x0=220.0)).replace("Y100.0", "Y1.0").replace("Y120.0", "Y21.0")
    gcode = tmp_path / "plate_1.gcode"
    gcode.write_text(text)
    with pytest.raises(SystemExit, match="PURGE_LINE_CLASH"):
        slice_orca.inspect(gcode, cube)


# --- print_part ---

MODEL = """body = box(width=30, depth=20, height=5, left=0, front=0, bottom=0)
mark = box(width=4, depth=4, height=1, cx=body.cx, cy=body.cy, top=5)
plate = body - mark
expect(plate, bbox=[30, 20, 5], solids=1)
export(plate, color="black")
export(mark, color="{mark}")
"""


@pytest.fixture
def model(tmp_path):
    path = tmp_path / "part.tiacad"
    path.write_text(MODEL.format(mark="white"))
    return path


def test_build_puts_each_color_on_its_slot_and_moves_them_together(model, tmp_path):
    slots = print_part.build(model, {}, {}, tmp_path)
    assert set(slots) == {3, 2}
    assert slots[3].bounds.tolist() == [[113, 118, 0], [143, 138, 5]]
    assert slots[2].bounds.tolist() == [[126, 126, 4], [130, 130, 5]]


def test_a_color_that_is_not_loaded_needs_a_slot(model, tmp_path):
    model.write_text(MODEL.format(mark="green"))
    with pytest.raises(SystemExit, match="--slot mark=N"):
        print_part.build(model, {}, {}, tmp_path)
    assert set(print_part.build(model, {}, {"mark": 4}, tmp_path)) == {3, 4}


def test_a_failed_contract_stops_the_slice(model, tmp_path):
    model.write_text(MODEL.format(mark="white").replace("bbox=[30", "bbox=[31"))
    with pytest.raises(SystemExit):
        print_part.build(model, {}, {}, tmp_path)


def test_print_file_rejects_what_it_does_not_know(model):
    path = model.with_suffix(".print.toml")
    path.write_text('material = "PETG"\n[slots]\nplate = 3\n')
    assert print_part.print_file(model) == {"material": "PETG", "slots": {"plate": 3}}
    path.write_text('materal = "PETG"\n')
    with pytest.raises(SystemExit, match="materal"):
        print_part.print_file(model)
    path.write_text('material = "nylon"\n')
    with pytest.raises(SystemExit, match="nylon"):
        print_part.print_file(model)


def test_log_replaces_an_unprinted_slice_and_keeps_a_printed_one(tmp_path):
    log = tmp_path / "print_log.tsv"

    def row(grams):
        return {**dict.fromkeys(print_part.LOG_COLUMNS, ""), "gcode": "a.gcode", "grams": grams}
    print_part.log_slice(log, row("1"))
    print_part.log_slice(log, row("2"))
    print_part.log_result(log, "a.gcode", "fits")
    print_part.log_slice(log, row("3"))
    assert [(r["grams"], r["result"]) for r in print_part.read_log(log)] == [("2", "fits"), ("3", "")]
    with pytest.raises(SystemExit, match="no G-code named"):
        print_part.log_result(log, "b.gcode", "fits")


@pytest.mark.parametrize("one_filament, nozzles, bridge", [(True, ["0.8"] * 4, "100%"), (False, ["0.4", "0.4", "0.8", "0.4"], "0.4")])
def test_a_one_filament_part_bridges_with_full_lines(monkeypatch, one_filament, nozzles, bridge):
    """0.4 mm bridge lines from the 0.8 nozzle drooped on a real part; OrcaSlicer only forbids 0.8 when a 0.4 tool is declared."""
    monkeypatch.setattr(slice_orca, "resolve", lambda *_: {})
    machine, settings, _ = slice_orca.profiles("", 3, "0.8", one_filament=one_filament)
    assert machine["nozzle_diameter"] == nozzles and settings["bridge_line_width"] == bridge
