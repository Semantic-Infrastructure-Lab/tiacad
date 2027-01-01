"""`tiacad describe` (TCAD-41): a piece in words, including mistakes no contract was written for."""

import json
import subprocess
from pathlib import Path

import pytest

from tiacad_core.language.describe import describe, format_description
from tiacad_core.utils.exceptions import TiaCADParserError

REPO = Path(__file__).resolve().parents[3]
TRAY = REPO / "examples/sticker_drawer/sticker_tray_numbered.tiacad"
CUP = ("outer = box(width=20, depth=20, height=10, left=0, front=0, bottom=0)\n"
       "hole = box(left=2, right=18, front=2, back=18, bottom=2, top=10)\n")


def write(tmp_path, text):
    p = tmp_path / "m.tiacad"
    p.write_text(text)
    return p


def steps(d):
    return {s["term"]: s for s in d["steps"] if s["op"]}


def test_tray_body_says_where_each_cutter_met_the_part():
    d = describe(TRAY, "body")
    assert d["size"] == {"width": 78.5, "depth": 46.5, "height": 50.8}
    assert d["sides"]["front"] == 0 and d["sides"]["top"] == 50.8 and d["solids"] == 1
    s = steps(d)
    assert s["notch_f"]["volume"] == pytest.approx(1572.0) and s["notch_f"]["reaches"] == ["front", "top"]
    assert s["notch_b"]["reaches"] == ["back", "top"]
    assert s["cavity"]["reaches"] == ["top"]
    assert s["ramp"]["region"]["top"] == pytest.approx(33.159)
    assert "notch_f: removes 1,572.000 mm^3 at x 19.25 to 59.25, y 0 to 2, z 14 to 50.8, " \
           "reaching the part's front, top" in format_description(d)


def test_a_cutter_that_misses_removes_nothing(tmp_path):
    p = write(tmp_path, CUP + "miss = box(width=2, depth=2, height=2, left=30, front=0, bottom=0)\n"
                              "cup = outer - hole - miss\n")
    s = steps(describe(p, "cup"))["miss"]
    assert s["volume"] == 0 and "removes nothing: miss does not reach the part (10.0 mm away)" in s["note"]


def test_an_addition_inside_the_part_adds_nothing_and_one_apart_floats(tmp_path):
    p = write(tmp_path, CUP + "inside = box(width=2, depth=2, height=1, left=5, front=5, bottom=0)\n"
                              "apart = box(width=2, depth=2, height=2, left=25, front=0, bottom=0)\n"
                              "thing = outer + inside + apart\n")
    s = steps(describe(p, "thing"))
    assert "adds nothing" in s["inside"]["note"]
    assert s["apart"]["volume"] == pytest.approx(8.0) and "floats: apart is 5.0 mm from the rest" in s["apart"]["note"]


def test_neighbours_are_exported_pieces_outside_its_own_lineage(tmp_path):
    p = write(tmp_path, CUP + "cup = outer - hole\n"
                              "peg = box(width=4, depth=4, height=12, left=8, front=8, bottom=1)\n"
                              "lid = box(width=20, depth=20, height=1, left=0, front=0, bottom=10)\n"
                              "far = box(width=1, depth=1, height=1, left=40, front=8, bottom=1)\n"
                              "export(cup, peg, lid, far)\n")
    n = {x["piece"]: x for x in describe(p, "peg")["neighbours"]}
    assert n["cup"]["relation"] == "overlaps" and n["cup"]["volume"] == pytest.approx(16.0)   # 1 mm into the floor
    assert n["lid"]["relation"] == "overlaps"
    assert n["far"]["relation"] == "clear" and n["far"]["distance"] == pytest.approx(28.0)
    assert {x["piece"] for x in describe(p, "outer")["neighbours"]} == {"peg", "lid", "far"}   # not cup: built from it


def test_marks_are_world_points(tmp_path):
    p = write(tmp_path, "rod = mark(cylinder(10, d=2), tip=[0, 0, 10])\nmoved = move(rod, toward=right, by=5)\n")
    assert describe(p, "moved")["marks"]["tip"] == [5.0, 0.0, 10.0]


def test_unknown_or_non_piece_name(tmp_path):
    p = write(tmp_path, CUP + "w = 3\n")
    with pytest.raises(TiaCADParserError, match="'w' is not a piece; pieces are hole, outer"):
        describe(p, "w")
    with pytest.raises(TiaCADParserError, match="'cupp' is no name"):
        describe(p, "cupp")


def test_cli_json_and_yaml_refusal():
    run = lambda *a: subprocess.run([str(REPO / "tiacad"), "describe", *a], capture_output=True, text=True)
    r = run(str(TRAY), "-p", "number_inlay", "--set", "number=118", "--json")
    assert r.returncode == 0, r.stderr
    d = json.loads(r.stdout)
    assert d["name"] == "number_inlay" and d["solids"] == 3 and d["sides"]["top"] == 50.8
    r = run(str(REPO / "tiacad_core/tests/fixtures/every_yaml_feature.yaml"))
    assert r.returncode == 1 and "describe reads TiaCAD language files" in r.stdout + r.stderr
