"""scripts/compare_models.py, which says whether two models build the same solids."""

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("compare_models", REPO / "scripts/compare_models.py")
compare_models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare_models)

def test_same_solid_matches_and_a_moved_one_does_not(tmp_path):
    old = tmp_path / "plate.tiacad"
    old.write_text("w = 20\nplate = box(width=w, depth=10, height=2, left=0, front=0, bottom=0)\nexport(plate)\n")
    same = tmp_path / "same.tiacad"
    same.write_text("w = 20\nplate = box(width=w, depth=10, height=2, cx=w / 2, cy=5, cz=1)\nexport(plate)\n")
    moved = tmp_path / "moved.tiacad"
    moved.write_text("w = 20\nplate = box(width=w, depth=10, height=2, left=0.5, front=0, bottom=0)\nexport(plate)\n")
    [(name, ok, _)] = compare_models.compare(old, same)
    assert name == "plate" and ok
    assert compare_models.compare(old, same, overrides={"w": 30})[0][1]
    [(_, ok, msg)] = compare_models.compare(old, moved)
    assert not ok and "symdiff 20.000000" in msg     # same volume, moved 0.5 mm: 0.5 x 10 x 2 at each end
    [(_, ok, msg)] = compare_models.compare(old, same, parts=["nope"])
    assert not ok and "missing" in msg
