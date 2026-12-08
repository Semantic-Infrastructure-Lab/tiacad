"""The YAML-to-language converter (TCAD-44). Each mapping is checked by building both files and
comparing solids (scripts/compare_models.py), never by comparing text: a rotation sign or an origin
mode that is wrong still produces tidy source."""

import importlib.util
from pathlib import Path

import pytest

from tiacad_core.language.convert import Unsupported, convert_text

REPO = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("compare_models", REPO / "scripts/compare_models.py")
compare_models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare_models)

HEAD = 'schema_version: "3.0"\nparameters:\n  w: 20\n  t: 4\n'


def roundtrip(tmp_path, body, default):
    old = tmp_path / "old.yaml"
    old.write_text(HEAD + body + f"export:\n  default_part: {default}\n")
    src, renamed = convert_text(old.read_text())
    new = tmp_path / "new.tiacad"
    new.write_text(src)
    results = compare_models.compare(old, new, renamed=renamed)
    assert results and all(ok for _, ok, _ in results), (src, results)
    return src


@pytest.mark.parametrize("origin", ["center", "corner", "base", "[3, -2, 5]"])
def test_box_origins_with_a_part_translate(tmp_path, origin):
    roundtrip(tmp_path, f"parts:\n  b:\n    primitive: box\n    size: ['${{w}}', 10, '${{t}}']\n"
                        f"    origin: {origin}\n    translate: [1, 2, 3]\n", "b")


@pytest.mark.parametrize("axis", ["X", "Y", "Z"])
@pytest.mark.parametrize("origin", ["center", "base", "[5, 6, 7]"])
def test_cylinder_axis_and_origin(tmp_path, axis, origin):
    roundtrip(tmp_path, f"parts:\n  c:\n    primitive: cylinder\n    radius: 3\n    length: 12\n"
                        f"    axis: {axis}\n    origin: {origin}\n", "c")


@pytest.mark.parametrize("axis", ["X", "Y", "Z"])
@pytest.mark.parametrize("angle", [30, -30])
def test_rotation_signs_map_to_tilt_and_turn(tmp_path, axis, angle):
    """An asymmetric part, so a rotation the wrong way cannot match."""
    src = roundtrip(tmp_path, "parts:\n  b:\n    primitive: box\n    size: [20, 6, 3]\n    origin: corner\n"
                              "operations:\n  r:\n    type: transform\n    input: b\n    transforms:\n"
                              f"      - rotate: {{axis: {axis}, angle: {angle}, origin: [2, 1, 0]}}\n"
                              "      - translate: [0, -4, '${t}']\n", "r")
    assert ("turn(" if axis == "Z" else "tilt(") in src


def test_booleans_cone_sphere_torus_and_expect(tmp_path):
    src = roundtrip(tmp_path, """parts:
  plate:
    primitive: box
    size: [40, 40, 5]
    origin: base
  knob:
    primitive: cone
    parameters: {radius1: 6, radius2: 2, length: 8}
    origin: [0, 0, 5]
  ball:
    primitive: sphere
    parameters: {radius: 4}
    translate: [12, 0, 2]
  ring:
    primitive: torus
    parameters: {major_radius: 12, minor_radius: 1.5}
    origin: center
operations:
  joined:
    type: boolean
    operation: union
    inputs: [plate, knob]
  cut:
    type: boolean
    operation: difference
    base: joined
    subtract: [ball, ring]
expect:
  final: cut
  bbox: [40, 40, 13]
  components: 1
""", "cut")
    assert "ring_piece" in src and "# Renamed from the YAML" in src      # `ring` is a built-in word
    assert "expect(cut, bbox=[40, 40, 13], solids=1)" in src


@pytest.mark.parametrize("body, construct", [
    ("parts:\n  b:\n    primitive: box\n    size: [1, 1, 1]\nsketches: {}\n", "top-level ['sketches']"),
    ("parts:\n  b:\n    primitive: wedge\n", "primitive 'wedge'"),
    ("parts:\n  b:\n    primitive: box\n    size: [1, 1, 1]\n    translate: {to: a.face_top}\n", "expected [x, y, z]"),
    ("parts:\n  b:\n    primitive: box\n    size: [1, 1, 1]\noperations:\n  p:\n    type: pattern\n", "operation type 'pattern'"),
])
def test_unsupported_constructs_are_named(body, construct):
    with pytest.raises(Unsupported, match=construct.replace("[", r"\[").replace("]", r"\]")):
        convert_text(HEAD + body)
