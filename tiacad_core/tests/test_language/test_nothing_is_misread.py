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
    # built the wrong thing, or nothing, with no error, before 2026-12-23
    ("p = sweep(circle(XY, d=5), path=[[10, 0, 0], [10, 0, 30]])\n", r":1: sweep\(\): the path starts at \[10.0, 0.0, 0.0\], but the profile"),
    ("p = sweep(circle(XY, d=5), path=[[0, 0, 0], [30, 0, 0]])\n", r":1: sweep\(\): the path leaves along the profile's own plane"),
    ("p = revolve(circle(XY, d=4, center=[20, 0]))\n", r":1: the result has no volume: the profile spins in its own plane"),
    ("p = revolve(circle(XZ, d=4, center=[20, 0]), angle=400)\n", r":1: revolve\(\): angle=400"),
    ("p = loft(circle(XY, d=9), circle(XY, d=5))\n", r":1: the result has no volume: the profiles lie on one plane"),
    ("p = loft(circle(XY, d=9) - circle(XY, d=5), circle(XY, d=9, at=9))\n", r":1: loft\(\) blends outlines, so a hole"),
    ("p = extrude(rect(XY, width=10, depth=10), 20, taper=30)\n", r":1: extrude\(\): with taper=30 the shape closes to an edge at 8.66"),
    ('p = extrude(text(XY, "A", size=9), 2, taper=5)\n', r":1: extrude\(\): text cannot be tapered"),
    ('p = extrude(text(XY, "A", size=9, font="No Such Font"), 2)\n', r":1: text\(\): no font 'No Such Font'"),
    ("p = circle(XY, d=9) - circle(XY, d=5, at=5)\n", r":1: two profiles join only on one plane"),
    ("p = extrude(circle(XY, d=5) - circle(XY, d=5, center=[20, 0]), 2)\n", r":1: the profile taken away misses"),
    (B + "p = extrude(rect(b.top, width=5, depth=5, at=3), 2)\n", r":2: at= places XY, YZ or XZ"),
    (B + "p = shell(b, t=12, open=[top])\n", r":2: shell\(\): a wall of t=12 leaves no hollow"),
    (B + "p = inset(b, wall=-1)\n", r":2: inset\(\): wall=-1 is a thickness"),
    (B + "p = ring(b, count=4)\n", r":2: ring\(\): all 4 copies land in the same place"),
    (B + "p = place(b)\n", r":2: place\(\) is not told where"),
    # built half or double the size meant, or nothing like it, before 2026-12-31
    ("p = sphere(5)\n", r":1: sphere\(\): write d=5 or r=5"),
    ("p = cylinder(10, 5)\n", r":1: cylinder\(\): write d=5 or r=5"),
    ("p = circle(XY, 5)\n", r":1: circle\(\): write d=5 or r=5"),
    ("p = revolve(polygon(XZ, [3, 0], [9, 0], [3, 5], at=4))\n", r":1: revolve\(\): the profile is drawn 4 mm to one side of the axis"),
    # said what was wrong, but not what to write
    (B + 'p = text(b.top, "A", size=5, at=[1, 1, 10])\n', r":2: text\(\): at is how far .* the position is center="),
    (B + "p = mirror(b, across=YZ)\n", r":2: mirror\(\) has no 'across'; write x=, y= or z="),
    (B + "p = cylinder(d=5, length=9, start=b.top)\n", r":2: cylinder\(\): start needs a point .* write name.top.center"),
    (B + "p = cylinder(d=5, length=9, bottom=b.top)\n", r":2: cylinder\(\) has no 'bottom'; write start=.*place\(cylinder\("),
    (B + "p = box(width=1, depth=1, height=1, on=b)\n", r":2: box\(\) has no 'on'; write place\(box\(\.\.\.\), on=plate\)"),
    (B + "p = drill(b, d=3)\n", r":2: drill\(\) needs to know which side of the piece"),
    (B + "p = drill(b.top, r=3)\n", r":2: drill\(\) has no 'r'; write d=, the diameter"),
    (B + "p = fillet(b.top, r=1)\n", r":2: fillet\(\): piece needs a piece, .*edges=top"),
    (B + "p = chamfer(b, r=1)\n", r":2: chamfer\(\) has no 'r'; write d="),
    (B + 'p = move(b, toward="right", by=1)\n', r":2: toward= takes the word itself, without quotes: toward=right"),
    (B + "p = move(b, toward=up, by=1)\n", r":2: unknown name 'up'.*write top"),
    (B + "p = place(b, center=[0, 0, 0])\n", r":2: place\(\) has no 'center'; write where its sides or middle go"),
    (B + "p = place(b, on=b.top)\n", r":2: on= takes the piece itself"),
    (B + "p = turn(b, toward=back, by=5)\n", r":2: turn\(\) spins .* write tilt\(p, toward=back, by=\)"),
    (B + "p = ring(b, count=3, angle=90)\n", r":2: ring\(\) has no 'angle'; write count= alone"),
    (B + "p = ring(b, count=3, r=90)\n", r":2: ring\(\) has no 'r'; write the distance into the piece itself"),
    (B + "p = copies(b, [10, 0, 0])\n", r":2: copies\(\): offsets is a list of points"),
    (B + "p = row(b, count=3, spacing=[30, 0, 0])\n", r":2: row\(\): spacing .* toward= says which way"),
    ("p = circle(d=5)\n", r":1: circle\(\) starts with what to draw on"),
    ("p = cone(d=5, length=9)\n", r":1: cone\(\) has no 'd'; write d1= and d2="),
    (B + "p = b.width()\n", r":2: write it without the \( \): b.width"),
    (B + "p = b.top + b.center\n", r":2: a point and a number do not join"),
    ('p = use("std/hardware/m3_screw.tiacad", len=5)\n', r":1: use\(\): .* has no parameter 'len'; it has length, head_height"),
    ('p = use("m3_screw")\n', r":1: use\(\): no file .* is 'std/hardware/m3_screw.tiacad'"),
    (B + "exprt(b)\n", r":2: unknown statement exprt\(\); did you mean export\(\)\?"),
    (B + "box(width=1, depth=1, height=1)\n", r":2: box\(\) makes something, so give it a name"),
    (B + "expect(b.width == 20)\n", r":2: expect\(\) takes labelled numbers, not b.width == 20"),
    (B + 'expect("b", top=5)\n', r":2: expect\(\) takes the piece itself; write b without quotes"),
    (B + "expect(holes_in(b, d=4, count=0), tol=1)\nexport(b)\n", r":2: .*write it inside: holes_in\(\.\.\., tol=\)"),
    (B + "expect(b, manifold=True)\n", r":2: expect\(\) has no 'manifold'; write watertight="),
    (B + "p = fillet(b, r=1, edges=b.top)\n", r":2: edges= takes the side word alone: edges=top"),
    (B + "p = fillet(b, r=1, edges=[top, bottom])\n", r":2: edges= takes one selector"),
    (B + "p = fillet(b, radius=1)\n", r":2: fillet\(\) has no 'radius'; write r="),
    (B + "p = b + [b]\n", r":2: cannot mix a piece and a list; join pieces one by one"),
    ("p = loft([circle(XY, d=9), circle(XY, d=5, at=9)])\n", r":1: loft\(\): profiles needs .* got \[a profile, a profile\]; list them one after another"),
    (B + "p = text(b.top, M4, size=5)\n", r""":2: unknown name 'M4'; text is written in quotes: "M4\""""),
    ("w = 5 mm\n", r":1: not valid TiaCAD syntax: .*a unit joins its number with no space: 5mm"),
    (B + "expect(b, width=20)\n", r":2: expect\(\) has no 'width'; write bbox=\[width, depth, height\]"),
    (B + "p = b - pocket\n", r":2: unknown name 'pocket' \(no line above defines it\)"),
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


PLATE = "p = box(width=80, depth=60, height=6, left=0, front=0, bottom=0)\n"


@pytest.mark.parametrize("profile, sides", [
    # polygon, path, slot, ngon and ellipse measured from the middle of the side, mirrored on the back, left and bottom
    ("slot(p.back, start=[10, 60, 3], end=[30, 60, 3], d=2)", "left=9, right=31, bottom=2, top=4, back=62"),
    ("polygon(p.bottom, [10, 5, 0], [20, 5, 0], [20, 30, 0])", "left=10, right=20, front=5, back=30, bottom=-2"),
    ("path(p.right, [80, 5, 1], line([80, 20, 1]), arc([80, 12, 5], [80, 5, 1]))", "front=5, back=20, bottom=1, right=82"),
    ("ngon(p.left, sides=6, d=4, center=[0, 50, 3])", "left=-2, cy=50, cz=3"),
    ("ngon(p.top, sides=6, d=4)", "cx=40, cy=30, top=8"),
    ("ellipse(p.front, rx=5, ry=2, center=[70, 0, 3])", "left=65, right=75, bottom=1, top=5, front=-2"),
    ("circle(p.back, d=4, center=[10, 60, 3])", "left=8, right=12, back=62"),
])
def test_a_position_on_a_side_is_a_point_of_the_model(load, profile, sides):
    doc = load(PLATE + f"q = extrude({profile}, 2)\nexpect(q, {sides}, tol=0.001)\nexport(q)\n")
    result = check_contract(doc)
    assert result.ok, result.summary()


@pytest.mark.parametrize("points, message", [
    ("p.back, start=[10, 3], end=[30, 3]", r"a position on a side is a point \[x, y, z\] on it, .*got \[10, 3\]"),
    ("p.back, start=[10, 0, 3], end=[30, 0, 3]", r"is not on this back side \(y = 60\)"),
    ("YZ, start=[10, 0, 3], end=[30, 0, 3]", r"slot\(\): a point on YZ is \[y, z\]; got \[10, 0, 3\]"),
])
def test_a_position_written_for_the_other_kind_of_plane(load, points, message):
    with pytest.raises(TiaCADParserError, match=message):
        load(PLATE + f"q = slot({points}, d=2)\n")


def test_expect_measures_the_exact_shape_after_a_thickness_check(load):
    """thickness_min meshes the piece; its bottom then read -0.039, so a tight check failed on a correct part."""
    doc = load("d = shell(extrude(ellipse(XY, rx=55, ry=38), 22, taper=-8), t=2.4, open=[top])\n"
               "expect(d, thickness_min=2)\nexpect(d, bottom=0, top=22, tol=0.001)\nexport(d)\n")
    result = check_contract(doc)
    assert result.ok, result.summary()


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


@pytest.mark.parametrize("written, mm", [("3/8in", 9.525), ("1/2in", 12.7), ("1 / 4in", 6.35), ("2 + 1/2in", 14.7), ("2.5in", 63.5), ("50.8 / 2in * 1in", 25.4),
                                         ("60mm/2in", 60 / 50.8), ("10mm", 10)])
def test_a_fraction_of_an_inch_is_read_as_it_is_written(load, written, mm):
    """3/8in was 3 divided by 8 inches, 0.015 mm, with no error, before 2026-12-31."""
    assert load(f"size = {written}\nb = box(width=1, depth=1, height=1)\n").parameters["size"] == pytest.approx(mm)


def test_a_unit_in_quoted_text_or_a_comment_is_left_alone(load):
    """A label "5in" was engraved as (5*_unit_in) before 2026-12-31."""
    doc = load('"""A 5in plate."""\nlabel = "5in"\nother = \'3/8in\'   # 2in, and it\'s "fine"\nw = 2in\nb = box(width=w, depth=1, height=1)\n')
    assert (doc.parameters["label"], doc.parameters["other"], doc.metadata["description"]) == ("5in", "3/8in", "A 5in plate.")
    assert doc.parameters["w"] == 50.8
