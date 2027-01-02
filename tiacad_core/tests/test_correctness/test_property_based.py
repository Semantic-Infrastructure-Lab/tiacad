"""
Property-Based Correctness Tests (Hypothesis)

Where the metamorphic suite (test_metamorphic.py) checks relationships over a
few hand-picked shapes, this suite checks the Tier-0/1 *analytic* oracles over
hundreds of machine-generated parameter values — the infinity of sizes a
hand-written test never reaches. Each primitive is built through the real
user-facing path, a model file, and its
volume, bounding box, and (where the formula is clean) surface area are checked
against the closed-form analytic value. Moving, turning, mirroring and the three
joins are then checked the same way, through the language's own words.

See docs/developer/VALIDATION_STRENGTHENING.md section 4.2 and the Appendix
"analytic formulas" oracle kit. This is the suite that found the zero-volume
torus bug (a broken revolve on the OCP 7.9 kernel that `assert part is not None`
never noticed).

Determinism note: every test runs under `derandomize=True`, so Hypothesis
generates the *same* examples on every run — a failure reproduces exactly in CI
and locally, and the suite can't flake from run-to-run RNG. `deadline=None`
because OCCT solid construction is far slower and more variable than
Hypothesis's default per-example budget.

Author: TIA
"""

import math
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from tiacad_core.loader import load_model
from tiacad_core.testing.dimensions import get_volume, get_surface_area

# 1% relative tolerance, matching REL_TOL in test_metamorphic.py. The kernel
# computes exact BREP volumes/areas, so the slack is for float noise.
REL_TOL = 0.01

# OCCT solid construction is slow; keep example counts modest but meaningful.
# Primitive-formula tests build one solid per example; the others
# build several, so they get fewer.
PRIMITIVE_SETTINGS = settings(max_examples=30, deadline=None, derandomize=True)
COMPOUND_SETTINGS = settings(max_examples=15, deadline=None, derandomize=True)


# ---------------------------------------------------------------------------
# Build helpers — the real path a user's .tiacad file takes.
# ---------------------------------------------------------------------------
def _model(text):
    """The pieces of a model, loaded like any other."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "m.tiacad"
        path.write_text(text)
        return load_model(path).parts


def _build(name, primitive, **params):
    """One primitive, written in the language, loaded and measured like any model."""
    call = {"box": "box(width={width!r}, depth={depth!r}, height={height!r})", "cylinder": "cylinder(r={radius!r}, length={length!r})",
            "sphere": "sphere(r={radius!r})", "cone": "cone(d1={d1!r}, d2={d2!r}, length={length!r})",
            "torus": "torus(major={major_radius!r}, minor={minor_radius!r})"}[primitive]
    if primitive == "cone":
        params.update(d1=2 * params["radius1"], d2=2 * params["radius2"])
    return _model(f"{name} = {call.format(**params)}\nexport({name})\n").get(name)


def _extents(part):
    """(x, y, z) bounding-box extents of a built part."""
    bb = part.geometry.val().BoundingBox()
    return bb.xlen, bb.ylen, bb.zlen


def _assert_close(actual, expected, rel_tol=REL_TOL, what=""):
    assert abs(actual - expected) < abs(expected) * rel_tol + 1e-9, (
        f"{what}: expected ~{expected:.5f}, got {actual:.5f} "
        f"(diff {abs(actual - expected):.5f}, tol {abs(expected) * rel_tol:.5f})"
    )


# Dimension strategies. Floors keep the kernel out of degenerate territory
# (sub-millimetre features, coincident faces); ceilings keep builds cheap.
dim = st.floats(min_value=1.0, max_value=100.0, allow_nan=False, allow_infinity=False)
radius = st.floats(min_value=1.0, max_value=50.0, allow_nan=False, allow_infinity=False)


# ---------------------------------------------------------------------------
# Primitive analytic oracles (volume / bbox / surface area).
# ---------------------------------------------------------------------------
class TestBoxProperties:
    @given(w=dim, h=dim, d=dim)
    @PRIMITIVE_SETTINGS
    def test_box_volume(self, w, h, d):
        part = _build("b", "box", width=w, height=h, depth=d)
        _assert_close(get_volume(part), w * h * d, what="box volume")

    @given(w=dim, h=dim, d=dim)
    @PRIMITIVE_SETTINGS
    def test_box_bbox_axis_mapping(self, w, h, d):
        # width->X, depth->Y, height->Z. This is exactly the
        # mapping that produced a real disconnected-components bug when it was
        # misunderstood (see VALIDATION_STRENGTHENING 4.1); pin it hard.
        x, y, z = _extents(_build("b", "box", width=w, height=h, depth=d))
        _assert_close(x, w, what="box x-extent (width)")
        _assert_close(y, d, what="box y-extent (depth)")
        _assert_close(z, h, what="box z-extent (height)")

    @given(w=dim, h=dim, d=dim)
    @PRIMITIVE_SETTINGS
    def test_box_surface_area(self, w, h, d):
        part = _build("b", "box", width=w, height=h, depth=d)
        expected = 2 * (w * h + w * d + h * d)
        _assert_close(get_surface_area(part), expected, what="box area")


class TestCylinderProperties:
    @given(r=radius, h=dim)
    @PRIMITIVE_SETTINGS
    def test_cylinder_volume(self, r, h):
        part = _build("cyl", "cylinder", radius=r, length=h)
        _assert_close(get_volume(part), math.pi * r**2 * h, what="cyl volume")

    @given(r=radius, h=dim)
    @PRIMITIVE_SETTINGS
    def test_cylinder_bbox(self, r, h):
        x, y, z = _extents(_build("cyl", "cylinder", radius=r, length=h))
        _assert_close(x, 2 * r, what="cyl x-extent")
        _assert_close(y, 2 * r, what="cyl y-extent")
        _assert_close(z, h, what="cyl z-extent")

    @given(r=radius, h=dim)
    @PRIMITIVE_SETTINGS
    def test_cylinder_surface_area(self, r, h):
        part = _build("cyl", "cylinder", radius=r, length=h)
        expected = 2 * math.pi * r * h + 2 * math.pi * r**2
        _assert_close(get_surface_area(part), expected, what="cyl area")


class TestSphereProperties:
    @given(r=radius)
    @PRIMITIVE_SETTINGS
    def test_sphere_volume(self, r):
        part = _build("sph", "sphere", radius=r)
        _assert_close(get_volume(part), 4 / 3 * math.pi * r**3, what="sphere volume")

    @given(r=radius)
    @PRIMITIVE_SETTINGS
    def test_sphere_bbox(self, r):
        x, y, z = _extents(_build("sph", "sphere", radius=r))
        for axis, ext in zip("xyz", (x, y, z)):
            _assert_close(ext, 2 * r, what=f"sphere {axis}-extent")

    @given(r=radius)
    @PRIMITIVE_SETTINGS
    def test_sphere_surface_area(self, r):
        part = _build("sph", "sphere", radius=r)
        _assert_close(get_surface_area(part), 4 * math.pi * r**2, what="sphere area")


class TestConeProperties:
    @given(r1=radius, h=dim)
    @PRIMITIVE_SETTINGS
    def test_true_cone_volume(self, r1, h):
        # radius2 == 0 takes the builder's dedicated pointed-apex branch.
        part = _build("cone", "cone", radius1=r1, radius2=0, length=h)
        expected = (1 / 3) * math.pi * r1**2 * h
        _assert_close(get_volume(part), expected, what="true-cone volume")

    # frac stops short of 1, where cone() says to write a cylinder, and floors at 0.02 so the top radius stays well above the kernel's
    # ~1e-7 confusion tolerance — a sub-tolerance top circle isn't a cone the
    # loft can build, it's a degenerate input no real model would ask for.
    @given(r1=radius, h=dim, frac=st.floats(min_value=0.02, max_value=0.98))
    @PRIMITIVE_SETTINGS
    def test_frustum_volume(self, r1, h, frac):
        r2 = r1 * frac
        part = _build("cone", "cone", radius1=r1, radius2=r2, length=h)
        expected = (1 / 3) * math.pi * h * (r1**2 + r1 * r2 + r2**2)
        _assert_close(get_volume(part), expected, what="frustum volume")

    @given(r1=radius, h=dim, frac=st.floats(min_value=0.02, max_value=0.98))
    @PRIMITIVE_SETTINGS
    def test_cone_bbox(self, r1, h, frac):
        # Base radius r1 is the widest; top is smaller (frac <= 1), so the
        # widest xy extent is 2*r1 and the height extent is h.
        x, y, z = _extents(_build("cone", "cone", radius1=r1, radius2=r1 * frac, length=h))
        _assert_close(x, 2 * r1, what="cone x-extent")
        _assert_close(y, 2 * r1, what="cone y-extent")
        _assert_close(z, h, what="cone z-extent")


class TestTorusProperties:
    # minor < major keeps the tube from self-intersecting through the hole.
    @given(
        major=st.floats(min_value=5.0, max_value=50.0),
        minor_frac=st.floats(min_value=0.05, max_value=0.9),
    )
    @PRIMITIVE_SETTINGS
    def test_torus_volume(self, major, minor_frac):
        minor = major * minor_frac
        part = _build("torus", "torus", major_radius=major, minor_radius=minor)
        expected = 2 * math.pi**2 * major * minor**2  # Pappus
        _assert_close(get_volume(part), expected, what="torus volume")

    @given(
        major=st.floats(min_value=5.0, max_value=50.0),
        minor_frac=st.floats(min_value=0.05, max_value=0.9),
    )
    @PRIMITIVE_SETTINGS
    def test_torus_bbox(self, major, minor_frac):
        minor = major * minor_frac
        x, y, z = _extents(_build("torus", "torus", major_radius=major, minor_radius=minor))
        _assert_close(x, 2 * (major + minor), what="torus x-extent")
        _assert_close(y, 2 * (major + minor), what="torus y-extent")
        _assert_close(z, 2 * minor, what="torus z-extent (tube diameter)")


# ---------------------------------------------------------------------------
# Moving, turning and mirroring: the volume stays, and the sides land where trigonometry puts them.
# ---------------------------------------------------------------------------
angle = st.floats(min_value=1.0, max_value=179.0)


def _turned(a, b, degrees):
    """The extents of an a-by-b rectangle turned by an angle, along the directions a and b started in."""
    c, s = abs(math.cos(math.radians(degrees))), abs(math.sin(math.radians(degrees)))
    return a * c + b * s, a * s + b * c


class TestMovingAPiece:
    @given(w=dim, d=dim, h=dim, by=dim, toward=st.sampled_from(["left", "right", "front", "back", "bottom", "top"]))
    @COMPOUND_SETTINGS
    def test_move(self, w, d, h, by, toward):
        parts = _model(f"b = box(width={w!r}, depth={d!r}, height={h!r})\nm = move(b, toward={toward}, by={by!r})\n")
        _assert_close(get_volume(parts.get("m")), w * d * h, rel_tol=1e-6, what="volume")
        axis = {"left": 0, "right": 0, "front": 1, "back": 1, "bottom": 2, "top": 2}[toward]
        expected = [0, 0, 0]
        expected[axis] = by if toward in ("right", "back", "top") else -by
        assert parts.get("m").get_center() == pytest.approx(expected, abs=1e-6)

    @given(w=dim, d=dim, h=dim, by=angle, toward=st.sampled_from(["left", "right"]))
    @COMPOUND_SETTINGS
    def test_turn(self, w, d, h, by, toward):
        part = _model(f"b = box(width={w!r}, depth={d!r}, height={h!r})\nm = turn(b, toward={toward}, by={by!r})\n").get("m")
        _assert_close(get_volume(part), w * d * h, rel_tol=1e-6, what="volume")
        assert _extents(part) == pytest.approx((*_turned(w, d, by), h), abs=1e-4)

    @given(w=dim, d=dim, h=dim, by=angle, toward=st.sampled_from(["left", "right", "front", "back"]))
    @COMPOUND_SETTINGS
    def test_tilt(self, w, d, h, by, toward):
        part = _model(f"b = box(width={w!r}, depth={d!r}, height={h!r})\nm = tilt(b, toward={toward}, by={by!r})\n").get("m")
        _assert_close(get_volume(part), w * d * h, rel_tol=1e-6, what="volume")
        if toward in ("left", "right"):
            x, z = _turned(w, h, by)
            expected = (x, d, z)
        else:
            y, z = _turned(d, h, by)
            expected = (w, y, z)
        assert _extents(part) == pytest.approx(expected, abs=1e-4)

    @given(w=dim, d=dim, h=dim, left=dim, at=st.floats(min_value=-50.0, max_value=50.0))
    @COMPOUND_SETTINGS
    def test_mirror(self, w, d, h, left, at):
        parts = _model(f"b = box(left={left!r}, width={w!r}, depth={d!r}, height={h!r})\nm = mirror(b, x={at!r})\n")
        part = parts.get("m")
        _assert_close(get_volume(part), w * d * h, rel_tol=1e-6, what="volume")
        assert part.get_bounds()["max"][0] == pytest.approx(2 * at - left, abs=1e-6)
        assert part.get_bounds()["min"][0] == pytest.approx(2 * at - left - w, abs=1e-6)


# ---------------------------------------------------------------------------
# The three joins, over pairs of boxes that share a corner. What they share is a box too, so each has a formula.
# ---------------------------------------------------------------------------
class TestJoins:
    @given(a=st.tuples(dim, dim, dim), b=st.tuples(dim, dim, dim), share=st.tuples(*[st.floats(0.1, 0.9)] * 3))
    @COMPOUND_SETTINGS
    def test_each_join_has_the_volume_it_should(self, a, b, share):
        both = [s * min(p, q) for s, p, q in zip(share, a, b)]      # how far b reaches into a, on each axis
        box = "box(left={!r}, front={!r}, bottom={!r}, width={!r}, depth={!r}, height={!r})"
        parts = _model(f"a = {box.format(0, 0, 0, *a)}\nb = {box.format(*[p - o for p, o in zip(a, both)], *b)}\n"
                       "together = a + b\ncut = a - b\nshared = a & b\n")
        va, vb, vs = math.prod(a), math.prod(b), math.prod(both)
        _assert_close(get_volume(parts.get("shared")), vs, rel_tol=1e-6, what="a & b")
        _assert_close(get_volume(parts.get("cut")), va - vs, rel_tol=1e-6, what="a - b")
        _assert_close(get_volume(parts.get("together")), va + vb - vs, rel_tol=1e-6, what="a + b")
