"""The production sticker tray in the TiaCAD language (spec section 20.2, phase 3).

scripts/tray_batch.py builds -p sticker_tray and -p number_inlay with --set number=N (and sometimes
inlay= or wall=), so those names and parameters are an interface. The volumes below are from
sticker_tray_rim.yaml, the model this file replaced; the two matched with zero symmetric-difference
volume for numbers 1 to 150 and the overrides tested here (session spectral-fate-1207)."""

import subprocess
from pathlib import Path

import pytest
import trimesh

from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract

REPO = Path(__file__).resolve().parents[3]
TRAY = REPO / "examples/sticker_drawer/sticker_tray_numbered.tiacad"


def volume(doc, name):
    return doc.get_part(name).geometry.val().Volume()


@pytest.mark.parametrize("overrides, tray, inlay", [
    ({}, 72730.318, 18.570),                                # 49, the file's default
    ({"number": "1"}, 72741.792, 7.096),
    ({"number": "118"}, 72724.197, 24.691),
    ({"number": 53}, 72730.601, 18.286),                    # a plain number from --set is its digits
    ({"number": "64", "inlay": 0.56}, 72731.735, 17.152),   # the 0.8 nozzle's two layers
    ({"number": "77", "wall": 1.2}, 73394.934, 12.774),
])
def test_tray_matches_the_yaml_it_replaced(overrides, tray, inlay):
    doc = load_model(TRAY, param_overrides=overrides)
    assert volume(doc, "sticker_tray") == pytest.approx(tray, abs=1e-3)
    assert volume(doc, "number_inlay") == pytest.approx(inlay, abs=1e-3)


@pytest.mark.parametrize("number", ["1", "88", "150"])
def test_contracts_hold_for_any_number(number):
    result = check_contract(load_model(TRAY, param_overrides={"number": number}))
    assert result.ok, result.summary()


def test_exports_are_the_tray_then_the_number():
    doc = load_model(TRAY)
    assert doc.export_config["exports"] == ["sticker_tray", "number_inlay"]


def test_tray_batch_build_command(tmp_path):
    """The exact command tray_batch.py runs: the CLI, -p, and --set with inner quotes."""
    out = tmp_path / "inlay.stl"
    result = subprocess.run([str(REPO / "tiacad"), "build", str(TRAY), "-p", "number_inlay", "-o", str(out),
                             "--set", 'number="7"', "--set", "inlay=0.56"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    mesh = trimesh.load_mesh(out)
    assert mesh.bounds[1][2] == pytest.approx(50.8, abs=1e-3)       # flush with the shelf top
    assert mesh.bounds[0][2] == pytest.approx(50.8 - 0.56, abs=1e-3)
