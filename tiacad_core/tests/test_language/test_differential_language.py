"""Every piece of every language model, built again on a second geometry kernel (TCAD-50).

The other checks measure what OpenCascade built. These build each piece a second time with manifold3d
and separate code for every word (testing/differential_language.py), and compare volume, sides and
centre of mass. A piece made with a word that has no second version is skipped by name, never quietly.
"""

import re
from pathlib import Path

import pytest

from tiacad_core.language import evaluator
from tiacad_core.loader import LANGUAGE, detect_format
from tiacad_core.testing.differential import check_pieces

REPO = Path(__file__).resolve().parents[3]
MODELS = sorted(str(p.relative_to(REPO)) for root in ("examples", "tiacad_core/stdlib") for p in (REPO / root).rglob("*.tiacad")
                if detect_format(p.read_text()) == LANGUAGE)

# Words with no second version. A word leaves this list when differential_language.py learns it. Another word turning up
# here means a model's pieces are no longer checked: teach the module the word, or add it knowingly.
ONE_KERNEL_ONLY = {"fillet", "chamfer", "where", "parallel", "shell", "offset", "sweep", "loft", "text"}


@pytest.mark.parametrize("model", MODELS)
def test_both_kernels_build_the_same_pieces(model):
    results = check_pieces(str(REPO / model))
    wrong = [str(r) for r in results if not r.unsupported and not r.agrees]
    assert not wrong, "\n".join(wrong)
    skipped = {re.match(r"\w+", r.unsupported)[0] for r in results if r.unsupported} - {"taper"}
    assert skipped <= ONE_KERNEL_ONLY, f"no longer checked on the second kernel: {skipped - ONE_KERNEL_ONLY}"


def test_every_word_that_makes_a_piece_is_checked_or_listed():
    from tiacad_core.testing.differential_language import WORDS
    checks = set(evaluator.RELATIONS)
    assert set(evaluator.FUNCS) - checks == set(WORDS) | ONE_KERNEL_ONLY
    assert not set(WORDS) & ONE_KERNEL_ONLY


def _check(tmp_path, text):
    path = tmp_path / "m.tiacad"
    path.write_text(text)
    return {r.name: r for r in check_pieces(str(path))}


L_PART = ("foot = box(width=30, depth=20, height=4, left=0, front=0, bottom=0)\n"
          "post = cylinder(d=6, length=15, start=[5, 5, 4])\n"
          "part = foot + post\n")


@pytest.mark.parametrize("line", [
    "out = tilt(part, toward=right, by=30)", "out = tilt(part, toward=front, by=30, about=[0, 0, 0])",
    "out = turn(part, toward=left, by=35)", "out = mirror(part, x=3)", "out = mirror(part, y=-2)",
    "out = move(part, toward=back, by=7)", "out = place(part, right=2, cy=1, top=0)", "out = place(post, on=foot, left=foot.left)",
    "out = place(post, end=[1, 2, 3])", "out = place(tilt(post, toward=back, by=90), start=foot.top.center)",
    "out = row(part, count=3, spacing=40, toward=front)", "out = ring(part, count=3, center=[50, 0, 0])",
    "out = ring(part, count=5, center=[0, 60, 0], along=right)", "out = copies(part, offsets=[[0, 0, 0], [40, 5, 6]])",
    "out = part - drill(foot.front, d=2, at=[10, 0, 2], depth=6)", "out = part - drill(foot.top, d=3, at=[[20, 5, 4], [25, 15, 4]])",
    "out = part & box(left=3, right=50, front=-5, cy=5, bottom=1, height=9)", "out = foot - inset(foot, wall=2, floor=1, open=[top, left])",
    "out = cone(d1=0, d2=8, length=9, along=left, start=[1, 2, 3])", "out = cone(r1=5, r2=2, length=9, along=bottom, center=[1, 2, 3])",
    "out = cylinder(r=2, length=9, along=front) + sphere(d=7, center=[3, 0, 0])",
    "out = torus(major=9, minor=2, center=[1, 2, 3])", "out = hull(foot, place(post, left=40))",
    "out = extrude(polygon(XY, [0, 0], [9, 0], [0, 5], at=3), 4)", "out = extrude(polygon(YZ, [0, 0], [9, 0], [0, 5], at=3), 4)",
    "out = extrude(polygon(XZ, [0, 0], [9, 0], [0, 5], at=3), 4)", "out = extrude(polygon(XZ, [0, 0], [9, 0], [0, 5]), -4)",
    *(f"b = box(width=30, depth=20, height=15, left=4, front=5, bottom=6)\nout = extrude({shape}, 2)" for shape in (
        "polygon(b.top, [5, 6, 21], [15, 6, 21], [5, 12, 21])", "polygon(b.bottom, [5, 6, 6], [15, 6, 6], [5, 12, 6])",
        "polygon(b.back, [5, 25, 8], [15, 25, 8], [5, 25, 12])", "polygon(b.left, [4, 6, 8], [4, 16, 8], [4, 6, 12])",
        "ellipse(b.back, rx=6, ry=2, rotation=30)", "ellipse(b.front, rx=6, ry=2, rotation=30)", "ellipse(b.bottom, rx=6, ry=2, rotation=30)",
        "ngon(b.right, sides=5, d=6, center=[34, 10, 12])", "ngon(b.left, sides=5, d=6, center=[4, 10, 12])",
        "slot(b.top, start=[10, 10, 21], end=[20, 15, 21], d=4)", "rect(b.back, left=6, width=5, bottom=8, height=3)",
        "rect(b.top, width=10, cx=12, front=7, depth=4) - circle(b.top, d=2, center=[10, 9, 21])",
        "circle(b.back, d=6) - circle(XZ, d=3, center=[18, 13], at=25)")),
    "out = extrude(rect(XY, width=20, depth=10), 5, taper=10)", "out = extrude(rect(XY, width=20, depth=10), 5, taper=-10)",
    "out = extrude(rect(foot.front, left=3, width=20, bottom=0, height=4), -5, taper=10)", "out = extrude(circle(XY, d=10), 5, taper=20)",
    "out = extrude(path(XZ, [0, 0], line(to=[10, 0]), arc(through=[13, 5], to=[10, 10]), arc(through=[5, 7], to=[0, 10])), 3)",
    "out = revolve(polygon(XZ, [3, 0], [9, 0], [3, 5]), angle=100)", "out = revolve(polygon(XZ, [-3, 0], [-9, 0], [-3, 5]), angle=100)",
    "out = revolve(polygon(XZ, [3, 2], [9, 2], [3, 5]), axis=X, angle=-70)", "out = revolve(polygon(YZ, [3, 2], [9, 2], [3, 5]), axis=Y, angle=200)",
    "out = revolve(polygon(XY, [3, 2], [9, 2], [3, 5], at=2), axis=Y, about=[1, 0, 2], angle=45)",
    "top = move(part, toward=top, by=5)\nout = move(part, toward=right, by=1)",
])
def test_each_word_means_the_same_to_both(tmp_path, line):
    result = _check(tmp_path, L_PART + line + "\n")["out"]
    assert result.agrees, str(result)


@pytest.mark.parametrize("word, wrong, line", [
    ("tilt", lambda p, toward, by, about=None: TILT(p, toward, -by, about), "out = tilt(part, toward=right, by=30)"),
    ("turn", lambda p, toward, by, about=None: TURN(p, toward, -by, about), "out = turn(part, toward=right, by=30)"),
    ("drill", lambda side, d, at=None, depth=None: DRILL(side, d, [at[0] + 2, *at[1:]]),      # same volume and box
     "out = foot - drill(foot.top, d=3, at=[20, 10, 4])"),
    ("ring", lambda p, count, center=(0, 0, 0), along=None: RING(p, count, center), "out = ring(part, count=3, center=[0, 60, 0], along=right)"),
    ("revolve", lambda profile, axis=None, angle=360, about=(0, 0, 0): REVOLVE(profile, evaluator.Z, -angle, about),
     "out = revolve(polygon(XZ, [3, 0], [9, 0], [3, 5]), angle=90)"),
])
def test_a_word_that_builds_the_wrong_thing_is_caught(tmp_path, monkeypatch, word, wrong, line):
    monkeypatch.setitem(evaluator.FUNCS, word, wrong)
    assert not _check(tmp_path, L_PART + line + "\n")["out"].agrees


TILT, TURN, DRILL, RING, REVOLVE = evaluator.tilt, evaluator.turn, evaluator.drill, evaluator.ring, evaluator.revolve


def test_overrides_reach_a_used_model(tmp_path):
    (tmp_path / "peg.tiacad").write_text("size = 5\ntall = size * 2\npeg = box(width=size, depth=size, height=tall)\n")
    result = _check(tmp_path, 'pegs = use("./peg.tiacad", size=8)\na = pegs.peg\nb = use("./peg.tiacad", size=3).peg\n')
    assert result["a"].agrees and result["a"].volume == pytest.approx(8 * 8 * 16)
    assert result["b"].agrees and result["b"].volume == pytest.approx(3 * 3 * 6)


def test_an_unsupported_word_is_named_for_every_piece_made_from_it(tmp_path):
    result = _check(tmp_path, L_PART + "soft = fillet(foot, r=1)\nboth = soft + post\n")
    assert result["part"].agrees
    assert all("fillet()" in result[name].unsupported and not result[name].agrees for name in ("soft", "both"))

