"""Warnings and failures that point at the real problem, and stay quiet otherwise (TCAD-30, 57, 59, 61, 67, 69)."""

from pathlib import Path

import pytest

from tiacad_core.cli import main
from tiacad_core.language.describe import describe
from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract
from tiacad_core.utils.exceptions import TiaCADParserError
from tiacad_core.validation.assembly_validator import AssemblyValidator
from tiacad_core.visual.trust_renderer import _collect_visible_part_names, _part_color

REPO = Path(__file__).resolve().parents[3]
HOLLOW = """outer = box(width=20, depth=20, height=20, left=0, front=0, bottom=0)
cavity = box(width=16, depth=16, height=18, cx=10, cy=10, bottom=2)
rib = box(width=16, depth=2, height=10, cx=10, cy=10, bottom=2)
"""


@pytest.fixture
def load(tmp_path):
    def _load(text):
        path = tmp_path / "m.tiacad"
        path.write_text(text)
        return load_model(str(path))
    return _load


def warnings(doc):
    return [i for i in AssemblyValidator().validate_document(doc).issues if i.severity.name != "INFO"]


@pytest.mark.parametrize("model", ["examples/sticker_drawer/sticker_tray_numbered.tiacad",
                                   "examples/spool_holder/spool_holder.tiacad",
                                   "examples/language/mounting_plate.tiacad"])
def test_a_sound_model_has_no_warnings(model):
    doc = load_model(str(REPO / model))
    assert [i.message for i in warnings(doc)] == []
    assert doc.model_warnings() == []


def test_a_piece_nothing_reads_is_flagged_once(load):
    doc = load(HOLLOW + "part = outer - cavity\nexport(part)\n")
    assert [i.part_name for i in warnings(doc)] == ["rib"]


def test_a_piece_read_only_for_its_position_is_used(load):
    doc = load("guide = box(width=5, depth=5, height=5)\npart = box(width=2, depth=2, height=2, bottom=guide.top)\nexport(part)\n")
    assert warnings(doc) == []


# --- render draws the exports ---

def test_an_export_used_by_a_probe_is_still_drawn(load):
    doc = load(HOLLOW + "part = outer - cavity\nprobe = part & box(width=1, depth=1, height=50, cx=10, cy=10)\n"
                        "expect(probe, top=2)\nexport(part)\n")
    assert _collect_visible_part_names(doc) == ["part"]


def test_a_black_part_is_drawn_gray_and_other_colors_as_they_are():
    assert _part_color({"color": (0.0, 0.0, 0.0, 1.0)}, 0) == (0.4, 0.4, 0.4)
    assert _part_color({"color": (0.9, 0.1, 0.0, 1.0)}, 0) == (0.9, 0.1, 0.0)


def test_render_rejects_a_part_that_does_not_exist(tmp_path, capsys):
    path = tmp_path / "m.tiacad"
    path.write_text(HOLLOW + "export(outer)\n")
    assert main(["render", str(path), "-p", "nope", "-o", str(tmp_path / "x.png")]) == 1
    assert "no part named 'nope'" in capsys.readouterr().err


# --- a cut that removes something added before it ---

@pytest.mark.parametrize("join", ["part = outer + rib - cavity\n", "solid = outer + rib\npart = solid - cavity\n"])
def test_a_later_cut_that_removes_an_addition_is_reported(load, join):
    [message] = [m for m in load(HOLLOW + join + "export(part)\n").model_warnings() if "removes all" in m]
    assert "(part): '- cavity' removes all of rib" in message


def test_cutting_first_or_cutting_part_of_an_addition_is_fine(load):
    assert load(HOLLOW + "part = outer - cavity + rib\nexport(part)\n").model_warnings() == []
    assert load(HOLLOW + "slot = box(width=4, depth=30, height=30, cx=10, cy=10)\n"
                         "part = outer - cavity + rib - slot\nexport(part)\n").model_warnings() == []


def test_a_step_that_changes_nothing_is_reported(load):
    doc = load(HOLLOW + "peg = box(width=2, depth=2, height=2, left=50)\nlump = box(width=2, depth=2, height=2, cx=10, cy=10, bottom=0)\n"
                        "part = outer - peg + lump\nexport(part)\n")
    missed, inside = doc.model_warnings()
    assert "(part): '- peg' removes nothing" in missed and "(part): '+ lump' adds nothing" in inside


def test_verify_and_describe_show_it(tmp_path, capsys):
    path = tmp_path / "m.tiacad"
    path.write_text(HOLLOW + "part = outer + rib - cavity\nexpect(part, solids=1)\nexport(part)\n")
    assert main(["verify", str(path)]) == 0
    assert "removes all of rib" in capsys.readouterr().out
    assert len(describe(path, "part")["lost"]) == 1


# --- messages ---

def test_overlap_failure_says_how_much_and_where(load):
    doc = load("a = box(width=10, depth=10, height=10, left=0, front=0, bottom=0)\n"
               "b = box(width=10, depth=10, height=10, left=8, front=0, bottom=6)\nexpect(no_overlap(a, b))\nexport(a)\n")
    [violation] = check_contract(doc).violations
    assert "they share 80.0000 mm^3 (allowed 1) at x 8.00 to 10.00, y 0.00 to 10.00, z 6.00 to 10.00" in violation.message


def test_a_fillet_that_is_too_large_says_what_fits(load):
    block = "b = box(width=20, depth=6, height=20)\n"
    with pytest.raises(TiaCADParserError, match=r"r=4 is too large .* about r=(2\.9\d|3)\."):
        load(block + "p = fillet(b, r=4, edges=vertical)\nexport(p)\n")
    load(block + "p = fillet(b, r=2.9, edges=vertical)\nexport(p)\n")


@pytest.mark.parametrize("call", ["cylinder(d=5, height=4)", "cone(d1=5, d2=2, height=4)"])
def test_height_on_a_round_piece_hints_length(load, call):
    with pytest.raises(TiaCADParserError, match="has no 'height'; write length="):
        load(f"a = {call}\nexport(a)\n")
