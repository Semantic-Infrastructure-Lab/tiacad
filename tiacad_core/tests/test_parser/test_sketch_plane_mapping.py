"""
Sketch plane -> world axis mapping for extrude (TCAD-9).

docs/user/YAML_REFERENCE.md ("Sketch Planes and Extrude") states this table;
these tests keep it true. XZ extruding toward -Y is the surprising entry.
"""

import math

import pytest

from tiacad_core.parser.tiacad_parser import TiaCADParser

# rectangle width 2 (sketch x), height 4 (sketch y), centred at (10, 20), distance 5
YAML = """
schema_version: "3.0"
metadata: {{name: plane probe}}
sketches:
  s:
    plane: {plane}
    origin: {origin}
    shapes:
      - {{type: rectangle, width: 2, height: 4, center: [10, 20]}}
parts:
  _placeholder: {{primitive: box, size: [1, 1, 1], origin: center}}
operations:
  e: {{type: extrude, sketch: s, distance: 5{extra}}}
export: {{default_part: e}}
"""


def _bounds(plane, origin="[0, 0, 0]", extra=""):
    doc = TiaCADParser.parse_string(YAML.format(plane=plane, origin=origin, extra=extra))
    bb = doc.parts.get("e").geometry.val().BoundingBox()
    return tuple(round(v, 3) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))


@pytest.mark.parametrize("plane, expected", [
    ("XY", (9, 11, 18, 22, 0, 5)),      # x->X, y->Y, extrude +Z
    ("XZ", (9, 11, -5, 0, 18, 22)),     # x->X, y->Z, extrude -Y
    ("YZ", (0, 5, 9, 11, 18, 22)),      # x->Y, y->Z, extrude +X
])
def test_plane_axes_and_extrude_direction(plane, expected):
    assert _bounds(plane) == pytest.approx(expected)


@pytest.mark.parametrize("plane, expected", [
    ("XY", (109, 111, 218, 222, 300, 305)),   # Z component moves the plane up
    ("XZ", (109, 111, 195, 200, 318, 322)),   # Y component moves it along Y (extrude still -Y)
    ("YZ", (100, 105, 209, 211, 318, 322)),   # X component moves it along X
])
def test_origin_places_the_sketch_in_3d(plane, expected):
    assert _bounds(plane, origin="[100, 200, 300]") == pytest.approx(expected)


def test_direction_restating_the_plane_axis_is_accepted():
    assert _bounds("XY", extra=", direction: Z") == _bounds("XY")
    assert _bounds("XZ", extra=", direction: y") == _bounds("XZ")


@pytest.mark.parametrize("plane, wrong", [("XY", "X"), ("XZ", "Z"), ("YZ", "Y")])
def test_direction_that_contradicts_the_plane_is_an_error(plane, wrong):
    with pytest.raises(Exception, match="does not match sketch plane"):
        _bounds(plane, extra=f", direction: {wrong}")


@pytest.mark.parametrize("plane, expected", [
    ("XY", (9, 11, 18, 22, -5, 0)),     # -Z
    ("XZ", (9, 11, 0, 5, 18, 22)),      # +Y
    ("YZ", (-5, 0, 9, 11, 18, 22)),     # -X
])
def test_reverse_extrudes_the_other_way(plane, expected):
    assert _bounds(plane, extra=", reverse: true") == pytest.approx(expected)


def test_reverse_must_be_boolean():
    with pytest.raises(Exception, match="'reverse' must be true or false"):
        _bounds("XY", extra=", reverse: 'yes'")


def test_reverse_keeps_subtract_shapes_cutting_through():
    src = """
schema_version: "3.0"
metadata: {name: holed plate}
sketches:
  s:
    plane: XY
    shapes:
      - {type: rectangle, width: 20, height: 20, center: [0, 0]}
      - {type: circle, radius: 3, center: [0, 0], operation: subtract}
parts:
  _placeholder: {primitive: box, size: [1, 1, 1], origin: center}
operations:
  e: {type: extrude, sketch: s, distance: 5, reverse: true}
export: {default_part: e}
"""
    solid = TiaCADParser.parse_string(src).parts.get("e").geometry.val()
    bb = solid.BoundingBox()
    assert (bb.zmin, bb.zmax) == pytest.approx((-5, 0))
    assert solid.Volume() == pytest.approx(20 * 20 * 5 - math.pi * 3**2 * 5, rel=1e-6)


def test_text_drawn_at_the_top_face_is_cut_into_it():
    """While a sketch origin's Z was ignored, text meant for the top face was cut as hidden voids inside the plate;
    volume and bbox could not tell the difference, so check the top face directly."""
    src = """
parts:
  plate: {primitive: box, size: [100, 60, 5], origin: center}
sketches:
  letters:
    plane: XY
    origin: [0, 0, 2.5]
    shapes:
      - {type: text, text: "TIA", size: 20, halign: center, valign: center}
operations:
  cutter: {type: extrude, sketch: letters, distance: 1, reverse: true}
  sign: {type: boolean, operation: difference, base: plate, subtract: [cutter]}
export: {default_part: sign}
"""
    solid = TiaCADParser.parse_string(src).parts.get("sign").geometry
    assert sum(f.Area() for f in solid.faces(">Z").vals()) < 100 * 60 - 100      # letters removed from the top surface
    assert len(solid.val().Shells()) == 1                                       # no enclosed voids
