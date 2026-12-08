"""The TiaCAD language front end: goldens against today's YAML builds, errors, exports, overrides.

The models live in docs/architecture/language_prototype/ until migration (spec section 20.2,
phase 5) moves them into examples/. Every golden volume below was checked against the YAML build
of the same model, or by hand (spec section 18)."""

from pathlib import Path

import pytest

from tiacad_core.loader import load_model
from tiacad_core.utils.exceptions import TiaCADParserError

MODELS = Path(__file__).resolve().parents[3] / "docs/architecture/language_prototype"


def volume(doc, name):
    return doc.get_part(name).geometry.val().Volume()


@pytest.mark.parametrize("model, part, expected", [
    ("rim_C.tcad", "tray", 72730.318),            # sticker_tray_rim.yaml
    ("bin_C.tcad", "bin", 80107.904),             # sticker_bin.yaml
    ("plate_C.tcad", "final", 168354.116),        # mounting_plate_with_bolt_circle.yaml
    ("duck_C.tcad", "insert", 7471.65),           # duck_call_insert.yaml (revolve, fillet, chamfer)
    ("loft_C.tcad", "transition", 5371.429),
    ("hull_C.tcad", "enclosure", 40768.794),
    ("fit_check_C.tcad", "assembly", 167338.608),  # fit_check.yaml: 3 marked components
    ("bolted_C.tcad", "bracket", 6973.805),        # T4_bolted_bracket.tiacad's bracket, tilted
])
def test_matches_yaml_build(model, part, expected):
    doc = load_model(MODELS / model)
    assert volume(doc, part) == pytest.approx(expected, rel=1e-6)


def write(tmp_path, text, name="m.tiacad"):
    p = tmp_path / name
    p.write_text(text)
    return p


@pytest.mark.parametrize("text, message", [
    ("cavity = box(size=10)\nb = cavty - cavity\n", r"m.tiacad:2: unknown name 'cavty'; did you mean 'cavity'"),
    ("a = box(size=10, centre=[0, 0, 0])\n", r"m.tiacad:1: box\(\) has no 'centre'; did you mean 'center'"),
    ("a = 1\na = 2\n", r"m.tiacad:2: 'a' is already defined \(line 1\)"),
    ("for i in [1]:\n    a = i\n", r"m.tiacad:1: For is not part of the language"),
    ("a = box(size=10) + 3\n", r"cannot mix a piece and a number"),
    ("box = 3\n", r"'box' is a built-in name"),
    ("p = [1, 2, 3]\nx = p[0]\n", r"indexing is not part of the language"),
    ("a = box(min=[5, 0, 0], max=[2, 1, 1])\n", r"must be below max"),
])
def test_errors_name_the_line_and_suggest(tmp_path, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load_model(write(tmp_path, text))


def test_parameter_override_and_unknown_override(tmp_path):
    p = write(tmp_path, "w = 10\nplate = box(min=[0, 0, 0], max=[w, 5, 2])\nexport(plate)\n")
    doc = load_model(p, param_overrides={"w": 30})
    assert doc.parameters["w"] == 30
    assert doc.get_part("plate").geometry.val().BoundingBox().xlen == pytest.approx(30)
    with pytest.raises(TiaCADParserError, match="no parameter named"):
        load_model(p, param_overrides={"width": 30})


def test_number_override_used_as_text(tmp_path):
    """The YAML format fails here (TCAD-19); text() takes the number as its digits."""
    p = write(tmp_path, 'number = "49"\nlabel = extrude(text(XY, number, size=5), 1)\nexport(label)\n')
    assert volume(load_model(p, param_overrides={"number": 50}), "label") > 0


def test_exports_set_default_part_and_colour(tmp_path):
    p = write(tmp_path, 'a = box(size=10)\nb = box(size=5)\nexport(b, color="blue")\nexport(a, color="#FF0000")\n')
    doc = load_model(p)
    assert doc.default_part_name() == "b"
    assert doc.export_config["exports"] == ["b", "a"]
    assert doc.get_part("b").metadata["color"] == pytest.approx((0, 0, 1, 1))
    assert doc.get_part("a").metadata["color"] == pytest.approx((1, 0, 0, 1))


@pytest.mark.parametrize("text, message", [
    ("a = box(size=10)\nexport(a, colour='blue')\n", r"has no option \['colour'\]"),
    ("export(box(size=10))\n", r"export\(\) takes piece names"),
])
def test_export_errors(tmp_path, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load_model(write(tmp_path, text))


def test_every_named_piece_is_a_part_and_references_are_not_inputs(tmp_path):
    p = write(tmp_path, "base = box(size=10)\npin = place(cylinder(d=2, length=5), z0=base.z1)\n"
                        "both = base + pin\nexport(both)\n")
    doc = load_model(p)
    assert doc.parts.list_parts() == ["base", "pin", "both"]
    assert doc.dependencies == {"base": [], "pin": [], "both": ["base", "pin"]}   # pin only reads base.z1
    assert doc.consumed_part_names() == {"base", "pin"}
    assert doc.get_part("pin").metadata["source_line"] == 2
