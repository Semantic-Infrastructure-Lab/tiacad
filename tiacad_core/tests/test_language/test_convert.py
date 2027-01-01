"""The YAML-to-language converter (TCAD-44). Each mapping is checked on the solid it builds, never by comparing text: a rotation
sign or an origin mode that is wrong still produces tidy source.

fixtures/converter_expected.json holds what the YAML engine built from the same models, recorded just before it was removed
(2027-01-01), when every converted solid also matched it with no volume of difference. It cannot be recorded again: a test that
disagrees with it has found a converter bug."""

import hashlib
import json
from pathlib import Path

import cadquery as cq
import pytest

from tiacad_core.language.convert import Unsupported, convert_text
from tiacad_core.loader import load_model
from tiacad_core.utils.geometry import exact_bounding_box

EXPECTED = json.loads((Path(__file__).resolve().parents[1] / "fixtures/converter_expected.json").read_text())
HEAD = 'schema_version: "3.0"\nparameters:\n  w: 20\n  t: 4\n'


def built(tmp_path, body, default):
    """The converted source, and the solid it builds."""
    src, renamed = convert_text(HEAD + body + f"export:\n  default_part: {default}\n")
    new = tmp_path / "new.tiacad"
    new.write_text(src)
    shapes = load_model(new).parts.get(renamed.get(default, default)).geometry.vals()
    return src, shapes[0] if len(shapes) == 1 else cq.Compound.makeCompound(shapes)


def roundtrip(tmp_path, body, default):
    src, shape = built(tmp_path, body, default)
    want = EXPECTED[hashlib.sha256(f"{body}\n{default}".encode()).hexdigest()[:16]]      # by the model: pytest versions name tests differently
    box, turn = exact_bounding_box(shape), cq.Shape.matrixOfInertia(shape)
    size = max(want["box"][i + 3] - want["box"][i] for i in range(3))
    assert shape.Volume() == pytest.approx(want["volume"], rel=1e-6), src
    assert cq.Shape.centerOfMass(shape).toTuple() == pytest.approx(want["centre"], abs=1e-5), src
    assert (box.xmin, box.ymin, box.zmin, box.xmax, box.ymax, box.zmax) == pytest.approx(want["box"], abs=1e-3), src
    assert [turn[i][j] for i in range(3) for j in range(i, 3)] == pytest.approx(want["inertia"], abs=1e-6 * want["volume"] * size**2), src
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


PLACEHOLDER = "parts:\n  _placeholder: {primitive: box, size: [1, 1, 1]}\n"
OUTLINE = """sketches:
  s:
    plane: %s
    origin: [3, 4, 5]
    shapes:
      - {type: polygon, points: [[0, 0], [20, 0], ['${w}', 6], [0, 12]]}
      - {type: circle, radius: 2, center: [6, 5], operation: subtract}
"""


@pytest.mark.parametrize("plane", ["XY", "XZ", "YZ"])
@pytest.mark.parametrize("extra", ["", ", reverse: true"])
def test_extrude_goes_the_same_way_from_every_plane(tmp_path, plane, extra):
    """The YAML pushes XZ toward -Y and the language toward +Y; the outline is lopsided so a wrong side cannot match."""
    src = roundtrip(tmp_path, PLACEHOLDER + OUTLINE % plane + f"operations:\n  e: {{type: extrude, sketch: s, distance: '${{t}}'{extra}}}\n", "e")
    assert "_placeholder" not in src and "s = polygon(" in src


@pytest.mark.parametrize("shape", [
    "{type: rectangle, width: 9, height: '${t}', center: [2, 3]}",
    "{type: ellipse, x_radius: 8, y_radius: 3, rotation: 20}",
    "{type: path, start: [0, 0], segments: [{line: [10, 0]}, {arc: {through: [13, 4], to: [10, 8]}}, {line: [0, 5]}]}",
])
@pytest.mark.parametrize("plane", ["XY", "XZ"])
def test_sketch_shapes(tmp_path, shape, plane):
    roundtrip(tmp_path, PLACEHOLDER + f"sketches:\n  s: {{plane: {plane}, shapes: [{shape}]}}\n"
                                      "operations:\n  e: {type: extrude, sketch: s, distance: 3}\n", "e")


def test_centred_text(tmp_path):
    """Its solid depends on the fonts installed, so here the source is what is checked."""
    src, shape = built(tmp_path, PLACEHOLDER + "sketches:\n  s: {plane: XY, shapes: [{type: text, text: Hi, size: 9, halign: center, "
                       "valign: center, position: [1, 2]}]}\noperations:\n  e: {type: extrude, sketch: s, distance: 3}\n", "e")
    assert 's = text(XY, "Hi", size=9, center=[1, 2])' in src.replace("'", '"') and shape.Volume() > 0


@pytest.mark.parametrize("operation", [
    "{type: revolve, sketch: a, axis: Z}", "{type: revolve, sketch: a, axis: X, angle: 90, origin: [0, 0, -9]}",
    "{type: loft, profiles: [low, high]}", "{type: loft, profiles: [low, high], ruled: true}",
    "{type: sweep, profile: low, path: [[0, 0, 0], [0, 0, 20], [30, 0, 20]]}",
])
def test_revolve_loft_and_sweep(tmp_path, operation):
    roundtrip(tmp_path, PLACEHOLDER + """sketches:
  a: {plane: XZ, shapes: [{type: polygon, points: [[4, 0], [12, 0], [9, 7]]}]}
  low: {plane: XY, shapes: [{type: rectangle, width: 6, height: 4}]}
  high: {plane: XY, origin: [0, 0, 15], shapes: [{type: circle, radius: 3}]}
operations:
""" + f"  r: {operation}\n", "r")


PATTERN = """parts:
  plate: {primitive: box, size: [90, 90, 4]}
  pin: {primitive: cylinder, radius: 2, length: 10, translate: [1, 0, 0]}
operations:
  pins: {type: pattern, input: pin, %s}
  done: {type: boolean, operation: union, inputs: [plate, %s]}
"""


@pytest.mark.parametrize("pattern, used, wants", [
    ("pattern: linear, count: 3, spacing: [0, -12, 0]", "{pattern: pins}", "row(pin, count=3, spacing=12, toward=front)"),
    ("pattern: linear, count: 3, spacing: [12, 0, 0], start_offset: [0, 5, 0]", "pins_0, pins_1, pins_2", "row(move(pin"),
    ("pattern: linear, count: 3, spacing: [12, 0, 0]", "pins_2", "pins_2 = move(pin, toward=right, by=24)"),
    ("pattern: circular, count: 5, axis: Z, center: [3, 0, 0], radius: 20", "{pattern: pins}", "center=[3, 0, 0]"),
    ("pattern: grid, count: [2, 3], spacing: [15, 20, 1]", "{pattern: pins}", "row(row("),
])
def test_patterns(tmp_path, pattern, used, wants):
    assert wants in roundtrip(tmp_path, PATTERN % (pattern, used), "done")


def test_a_pattern_nothing_uses_is_still_written(tmp_path):
    src = roundtrip(tmp_path, "parts:\n  b: {primitive: box, size: [5, 5, 5]}\n"
                              "operations:\n  bs: {type: pattern, pattern: linear, input: b, count: 3, spacing: [9, 0, 0]}\n", "bs")
    assert "bs = row(b, count=3, spacing=9)" in src


@pytest.mark.parametrize("finish", [
    "finish: fillet, radius: 2, edges: {direction: Z}", "finish: fillet, radius: 1, edges: all", "finish: chamfer, length: 1, edges: {selector: '<Y'}",
    "finish: chamfer, length: 1, edges: {parallel_to: X}", "finish: shell, thickness: 2, faces: '>Z'",
])
def test_finishing(tmp_path, finish):
    roundtrip(tmp_path, f"parts:\n  b: {{primitive: box, size: [20, 14, 9]}}\noperations:\n  f: {{type: finishing, input: b, {finish}}}\n", "f")


@pytest.mark.parametrize("face", ["top", "bottom", "left", "right", "front", "back"])
def test_moving_to_a_face(tmp_path, face):
    """The YAML's front is +Y and the language's -Y, so face_front has to become .back."""
    roundtrip(tmp_path, "parts:\n  a: {primitive: box, size: [20, 14, 9], translate: [1, 2, 3]}\n"
                        f"  b: {{primitive: box, size: [3, 4, 5], translate: {{to: a.face_{face}, offset: [0, 1, 0]}}}}\n", "b")


@pytest.mark.parametrize("origin", ["base", "center", "[4, 5, 6]"])
def test_the_polygon_primitive(tmp_path, origin):
    roundtrip(tmp_path, f"parts:\n  n: {{primitive: polygon, sides: 6, diameter: 8, length: '${{t}}', origin: {origin}}}\n", "n")


def test_colour_relations_and_dropped_export_settings():
    src, _ = convert_text(HEAD + """colors: {brand: '#0066CC'}
parts:
  a: {primitive: box, size: [9, 9, 9], color: brand}
  b: {primitive: cylinder, radius: 2, length: 4, translate: {to: a.face_top, offset: [0, 0, 2]}}
operations:
  c: {type: finishing, finish: fillet, input: a, radius: 1, edges: {parallel_to: Z}}
export: {default_part: c, formats: [stl]}
expect:
  final: c
  thickness: {min: 0.8}
  relations: [{flush: [a.face_top, b.face_bottom], gap: 0}, {clearance: [a, b], min: 0, max: 1}]
  no_overlap: [[a, b]]
""")
    for line in ('export(c, color="#0066CC")', "expect(c, thickness_min=0.8)", "expect(touching(a, b))", "expect(clearance(a, b), min=0, max=1)",
                 "expect(no_overlap(a, b))", "nothing read it: formats"):
        assert line in src


def test_comments_and_worked_out_numbers_come_across():
    """The validation models' comments hold the hand derivation of each expected number; losing them loses the evidence."""
    src, _ = convert_text("""# A plate, checked by hand.
# Second line.
schema_version: "3.0"
parameters:
  w: 20        # left to right
  t: 4
parts:
  # explains YAML, left behind
  b: {primitive: box, size: ['${w}', 10, '${t}']}
export: {default_part: b}
# w * 10 * t
expect: {final: b, volume: '${w * 10 * t}', bbox: ['${w}', 10, 4]}
""")
    assert src == """# A plate, checked by hand.
# Second line.

w = 20   # left to right
t = 4

b = box(width=w, depth=10, height=t)

# w * 10 * t
expect(b, volume=800, bbox=[20, 10, 4])
export(b)
"""


@pytest.mark.parametrize("body, construct", [
    ("parts:\n  b:\n    primitive: box\n    size: [1, 1, 1]\nreferences: {}\n", "top-level ['references']"),
    ("parts:\n  b:\n    primitive: wedge\n", "primitive 'wedge'"),
    ("parts:\n  b:\n    primitive: box\n    size: [1, 1, 1]\n    translate: {to: a.face_top}\n", "input 'a' is not defined above"),
    ("parts:\n  b:\n    primitive: box\n    size: [1, 1, 1]\noperations:\n  p:\n    type: hull\n", "operation type 'hull'"),
])
def test_unsupported_constructs_are_named(body, construct):
    with pytest.raises(Unsupported, match=construct.replace("[", r"\[").replace("]", r"\]")):
        convert_text(HEAD + body)
