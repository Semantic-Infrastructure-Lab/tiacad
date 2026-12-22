"""Spec rule 8: nothing is silently misread, and every failure names its line and the way out."""

import re
import zipfile

import pytest

from tiacad_core.cli import main
from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract
from tiacad_core.utils.exceptions import TiaCADParserError

B = "b = box(width=20, depth=20, height=10)\n"


@pytest.fixture
def load(tmp_path):
    def _load(text):
        path = tmp_path / "m.tiacad"
        path.write_text(text)
        return load_model(str(path))
    return _load


@pytest.mark.parametrize("text, message", [
    # built something other than what was written, with no error, before 2026-12-21
    ("b = box(width=2, width=3, depth=1, height=1)\n", r":1: box\(\) is given width= twice"),
    ("b = box(20, 20, 10)\n", r":1: box\(\) has 3 values without a label"),
    ("c = cylinder(length=5, d=4, r=9)\n", r":1: cylinder\(\) needs d= or r=, not both"),
    (B + "c = row(b, count=2.5, spacing=30)\n", r":2: row\(\): count needs a whole number, 1 or more, got 2.5"),
    (B + "expect(b)\nexport(b)\n", r":2: expect\(b\) checks nothing"),
    (B + "expect(b, bbox=[20, 20])\nexport(b)\n", r":2: bbox= takes three numbers"),
    (B + "expect(b, 5, top=5)\nexport(b)\n", r":2: expect\(\) takes one piece or relation"),
    (B + "export(b)\nexport(b)\n", r":3: 'b' is exported twice"),
    (B + "expect(b, bbox=[20, 20, 10], volume_tol=1)\nexport(b)\n", r":2: volume_tol= says how far volume= may be off"),
    (B + "expect(b, volume=4000, volume_tol=0)\nexport(b)\n", r":2: volume_tol= is a number of mm\^3 above 0"),
    # was Python's words, or no line
    (B + "c = fillet(b)\n", r":2: fillet\(\) needs r=; it takes piece, r, edges"),
    ("b = box(width=-5, depth=2, height=1)\n", r":1: box\(\): width needs a number above 0, got -5"),
    ('b = box(width="20", depth=2, height=1)\n', r":1: box\(\): width needs a number above 0, got '20'"),
    ("c = cylinder(length=5)\n", r":1: cylinder\(\) needs d= or r="),
    (B + "c = ring(b, count=0)\n", r":2: ring\(\): count needs a whole number"),
    (B + "c = shell(b, t=1, open=top)\n", r":2: shell\(\): open needs a list, got top; write \[top\]"),
    (B + "c = extrude(b, 5)\n", r":2: extrude\(\): profile needs a profile"),
    ("p = rect(XY, width=5, depth=5)\nc = fillet(p, r=1)\n", r":2: fillet\(\): piece needs a piece, got a profile \(extrude it first\)"),
    ("p = rect(XY, width=5, depth=5)\nexport(p)\n", r":2: export\(\) takes pieces; p is not one \(it is a profile"),
    (B + 'export("b")\n', r":2: export\(\) takes pieces; 'b' is not one \(write the name without quotes\)"),
    (B + 'c = fillet(b, r=1, edges="top")\n', r":2: edges= takes the word itself, without quotes: edges=top"),
    (B + "c = b.fillet(1)\n", r":2: there are no methods; write fillet\(b, \.\.\.\)"),
    (B + "c = b - drill(b.top, d=3, depth=-2)\n", r":2: drill\(\): depth needs a length above 0"),
    ("a = 1 / 0\n", r":1: division by zero, in 1 / 0"),
    ("a = c + 1\nc = 2\n", r":1: 'c' is defined on line 2; a name has to be defined before it is used"),
    ('d = use("nope.tiacad")\n', r":1: use\(\): no file 'nope.tiacad' next to this model"),
    ("p = polygon(XY, [0, 0], [10, 10], [10, 0], [0, 10])\n", r":1: polygon\(\): the outline crosses itself between side 1"),
    ("p = polygon(XY, [0, 0], [1, 1])\n", r":1: polygon\(\) needs at least 3 points"),
    (B + "c = b - box(width=50, depth=50, height=50)\n", r":2: the result removes all of the left piece, in b - box"),
    ("def f(x):\n    return x\n", r":1: 'def' is not part of the language; put the reusable part in its own file"),
    ("a = 3 if True else 4\n", r":1: 'if' is not part of the language"),
    ("", r"the file is empty"),
])
def test_message(load, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load(text)


def test_a_concave_outline_is_not_a_crossing_one(load):
    doc = load("p = extrude(polygon(XY, [0, 0], [10, 0], [10, 10], [5, 2], [0, 10]), 1)\nexport(p)\n")
    assert check_contract(doc).ok


@pytest.mark.parametrize("checks, ok", [
    ("volume=4030", True),                      # 1% of it is 40
    ("volume=4030, volume_tol=0.5", False),     # tighter
    ("volume=4300", False),
    ("volume=4300, volume_tol=344", True),      # looser: 8%
    ("volume=4000.4, volume_tol=0.5, bbox=[20.3, 20, 10], tol=0.5", True),
])
def test_volume_tolerance(load, checks, ok):
    assert check_contract(load(B + f"expect(b, {checks})\nexport(b)\n")).ok is ok


def test_zero_holes_can_be_expected(load):
    doc = load(B + "expect(holes_in(b, d=3, count=0))\nexport(b)\n")
    assert check_contract(doc).ok


def test_a_side_does_not_move_when_the_piece_is_meshed():
    """A thickness check meshed the box, its front went from 0 to -0.0009, and drill(outer.front) then failed."""
    from tiacad_core.language import evaluator as ev
    ball = ev.sphere(d=20)
    ball.shape.tessellate(0.5)
    assert float(ev.bound(ball, "top")) == pytest.approx(10, abs=1e-9)


def test_drilling_a_rounded_box_after_hull_used_it(load):
    load("a = fillet(box(width=80, depth=50, height=30, front=0), r=3, edges=vertical)\nh = hull(a, move(a, toward=top, by=5))\n"
         "b = a - drill(a.front, d=5)\nexport(b)\n")


# --- several exports ---

TWO = "a = box(width=10, depth=10, height=10, left=0, front=0, bottom=0)\nb = box(width=10, depth=10, height=10, left={x}, front=0, bottom=0)\n"


def test_exports_that_share_volume_fail(load):
    [violation] = check_contract(load(TWO.format(x=8) + "export(a, b)\n")).violations
    assert "exports a and b" in violation.message and "they share 200.0000 mm^3" in violation.message


def test_touching_exports_and_declared_overlaps_pass(load):
    assert check_contract(load(TWO.format(x=10) + "export(a, b)\n")).ok
    assert check_contract(load(TWO.format(x=8) + 'export(a, b, may_overlap=[["a", "b"]])\n')).ok
    with pytest.raises(TiaCADParserError, match="takes pairs of exported names"):
        load(TWO.format(x=8) + 'export(a, b, may_overlap=[["a", "z"]])\n')


def objects(path):
    with zipfile.ZipFile(path) as z:
        [model] = [n for n in z.namelist() if n.endswith(".model")]
        return re.findall(r'<object [^>]*name="([^"]*)"', z.read(model).decode())


def test_3mf_holds_the_exports_and_not_the_cutters(tmp_path, capsys):
    """Every named piece went into the file, so a slicer filled each cavity with its own cutter."""
    path = tmp_path / "m.tiacad"
    path.write_text("body = box(width=30, depth=20, height=5)\nmark = box(width=4, depth=4, height=1, top=2.5)\n"
                    "plate = body - mark\nexport(plate, color=\"black\")\nexport(mark, color=\"white\")\n")
    assert main(["build", str(path)]) == 0
    assert objects(tmp_path / "m.3mf") == ["plate", "mark"]
    capsys.readouterr()
    assert main(["build", str(path), "-o", str(tmp_path / "m.stl")]) == 0
    out = capsys.readouterr()
    assert "this is plate. The model also exports mark" in out.out + out.err


# --- a check that cannot fail ---

def test_expect_numbers_copied_from_parameters_are_a_warning(load):
    doc = load("w = 20\nb = box(width=w, depth=20, height=10)\nexpect(b, bbox=[w, 20, 10])\nexport(b)\n")
    assert check_contract(doc).ok
    [message] = doc.model_warnings()
    assert "line 3: this expect() takes its numbers from w" in message
