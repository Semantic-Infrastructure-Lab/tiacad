"""Every piece of every language model, built again on a second geometry kernel (TCAD-50).

The other checks measure what OpenCascade built. These build each piece a second time with manifold3d
and separate code for every word (testing/differential_language.py), and compare volume, sides and
centre of mass. A piece made with a word that has no second version is skipped by name, never quietly.
"""

from pathlib import Path

import pytest

from tiacad_core.language import evaluator
from tiacad_core.loader import LANGUAGE, detect_format
from tiacad_core.testing.differential import check_pieces, differential_check

REPO = Path(__file__).resolve().parents[3]
MODELS = sorted(str(p.relative_to(REPO)) for root in ("examples", "tiacad_core/stdlib") for p in (REPO / root).rglob("*.tiacad")
                if detect_format(p.read_text()) == LANGUAGE)

# Words with no second version. A word leaves this list when differential_language.py learns it. Another word turning up
# here means a model's pieces are no longer checked: teach the module the word, or add it knowingly.
ONE_KERNEL_ONLY = {"fillet", "chamfer", "where", "shell", "offset", "hull", "torus", "extrude", "revolve", "sweep", "loft",
                   "polygon", "rect", "circle", "ellipse", "ngon", "slot", "path", "line", "arc", "text", "parallel"}


@pytest.mark.parametrize("model", MODELS)
def test_both_kernels_build_the_same_pieces(model):
    results = check_pieces(str(REPO / model))
    wrong = [f"{r.final_part}: volume off by {r.volume_diff_relative:.3%}, sides by {r.bbox_diff_max:.4f} mm, "
             f"centre of mass by {r.center_diff:.4f} mm" for r in results if r.eligible and not r.agrees]
    assert not wrong, "\n".join(wrong)
    skipped = {r.reason.split("(")[0] for r in results if not r.eligible}
    assert skipped <= ONE_KERNEL_ONLY, f"no longer checked on the second kernel: {skipped - ONE_KERNEL_ONLY}"


def test_every_word_that_makes_a_piece_is_checked_or_listed():
    from tiacad_core.testing.differential_language import WORDS
    checks = set(evaluator.RELATIONS)
    assert set(evaluator.FUNCS) - checks == set(WORDS) | ONE_KERNEL_ONLY
    assert not set(WORDS) & ONE_KERNEL_ONLY


def _check(tmp_path, text):
    path = tmp_path / "m.tiacad"
    path.write_text(text)
    return {r.final_part: r for r in check_pieces(str(path))}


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
    "top = move(part, toward=top, by=5)\nout = move(part, toward=right, by=1)",
])
def test_each_word_means_the_same_to_both(tmp_path, line):
    result = _check(tmp_path, L_PART + line + "\n")["out"]
    assert result.eligible, result.reason
    assert result.agrees, result


@pytest.mark.parametrize("word, wrong, line", [
    ("tilt", lambda p, toward, by, about=None: TILT(p, toward, -by, about), "out = tilt(part, toward=right, by=30)"),
    ("turn", lambda p, toward, by, about=None: TURN(p, toward, -by, about), "out = turn(part, toward=right, by=30)"),
    ("drill", lambda side, d, at=None, depth=None: DRILL(side, d, [at[0] + 2, *at[1:]]),      # same volume and box
     "out = foot - drill(foot.top, d=3, at=[20, 10, 4])"),
    ("ring", lambda p, count, center=(0, 0, 0), along=None: RING(p, count, center), "out = ring(part, count=3, center=[0, 60, 0], along=right)"),
])
def test_a_word_that_builds_the_wrong_thing_is_caught(tmp_path, monkeypatch, word, wrong, line):
    monkeypatch.setitem(evaluator.FUNCS, word, wrong)
    assert not _check(tmp_path, L_PART + line + "\n")["out"].agrees


TILT, TURN, DRILL, RING = evaluator.tilt, evaluator.turn, evaluator.drill, evaluator.ring


def test_overrides_reach_a_used_model(tmp_path):
    (tmp_path / "peg.tiacad").write_text("size = 5\ntall = size * 2\npeg = box(width=size, depth=size, height=tall)\n")
    result = _check(tmp_path, 'pegs = use("./peg.tiacad", size=8)\na = pegs.peg\nb = use("./peg.tiacad", size=3).peg\n')
    assert result["a"].agrees and result["a"].volume_manifold == pytest.approx(8 * 8 * 16)
    assert result["b"].agrees and result["b"].volume_manifold == pytest.approx(3 * 3 * 6)


def test_an_unsupported_word_is_named_for_every_piece_made_from_it(tmp_path):
    result = _check(tmp_path, L_PART + "soft = fillet(foot, r=1)\nboth = soft + post\n")
    assert result["part"].eligible
    assert all(not result[name].eligible and "fillet()" in result[name].reason for name in ("soft", "both"))


def test_the_one_result_form_is_the_first_export(tmp_path):
    path = tmp_path / "m.tiacad"
    path.write_text(L_PART + "export(post)\nexport(foot)\n")
    assert differential_check(str(path)).final_part == "post"
