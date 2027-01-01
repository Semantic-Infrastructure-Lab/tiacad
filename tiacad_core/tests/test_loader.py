"""load_model(): the one entry point that picks a front end by file content."""

from pathlib import Path

import pytest

from tiacad_core.document import TiaCADDocument
from tiacad_core.loader import LANGUAGE, YAML, detect_format, load_model, validate_model
from tiacad_core.utils.exceptions import TiaCADParserError

REPO = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("text", [
    "parts:\n  a:\n    primitive: box\n    size: [1, 2, 3]\n",
    "schema_version: '3.0'\nparameters:\n  w: 10\n",
    "{parts: {a: {primitive: box}}}\n",          # flow mapping: valid Python, but no assignment
    "parts: {}\n",                                # flat key: value is a Python annotation
    "schema_version: 3\nparts: {}\n",
    "# only a comment\n",
    "",
])
def test_yaml_is_detected_as_yaml(text):
    assert detect_format(text) == YAML


@pytest.mark.parametrize("text", [
    "w = 10\nplate = box(width=w, depth=5, height=2)\nexport(plate)\n",
    '"""A description."""\nx = 9.5in\n',          # unit suffixes are not a syntax error
    "export(box(width=1, depth=1, height=1))\n",
    "expect(p, volume=1)\n",
])
def test_language_is_detected_as_language(text):
    assert detect_format(text) == LANGUAGE


@pytest.mark.parametrize("text", [
    "plate = box(width=10, depth=10, height=2\nexport(plate)\n",         # missing parenthesis
    '"""A model."""\nW = 10\nplate = box(width=W, depth=10 height=2)\n',  # missing comma
    "w = 10\nb = box(width=${w}, depth=2, height=3)\n",                     # YAML template habit
    "export(box(width=1, depth=1, height=1)\n",
])
def test_language_with_a_syntax_error_is_still_language(text):
    """TCAD-56: these went to the YAML parser and failed with no line number."""
    assert detect_format(text) == LANGUAGE


@pytest.mark.parametrize("text", [
    "parts:\n  a:\n    primitive: box\n   size: [1, 2, 3]\n",   # bad indentation
    "parts:\n  a:\n    size: ['${w}', 2, 3]\n    origin: [0, 0\n",  # unclosed bracket
    "parameters:\n  w: 10\nparts:\n  a: {primitive: box, size: [${w}, 1, 1]}\n",
])
def test_broken_yaml_is_still_yaml(text):
    assert detect_format(text) == YAML


@pytest.mark.parametrize("source, message", [
    ("plate = box(width=10, depth=10, height=2\nexport(plate)\n", r"m\.tiacad:1: not valid TiaCAD syntax"),
    ("W = 10\nplate = box(width=W, depth=10 height=2)\n", r"m\.tiacad:2: not valid TiaCAD syntax"),
    ("w = 10\nb = box(width=${w}, depth=2, height=3)\n", r"m\.tiacad:2: .*write the expression plainly"),
])
def test_syntax_error_in_a_language_file_names_the_line(tmp_path, source, message):
    model = tmp_path / "m.tiacad"
    model.write_text(source)
    with pytest.raises(TiaCADParserError, match=message):
        load_model(model)


def test_format_comes_from_content_not_extension():
    """The deliberately broken files keep .tiacad names and YAML content, for the YAML engine's tests; .yaml files are YAML."""
    def detected(pattern):
        return {p: detect_format(p.read_text()) for p in REPO.glob(pattern)}
    broken = detected("examples/validation/negative*/*.tiacad")
    assert broken and set(broken.values()) == {YAML}
    assert set(detected("examples/validation/*.tiacad").values()) == {LANGUAGE}
    yaml_files = {**detected("examples/**/*.yaml"), **detected("tiacad_core/tests/fixtures/*.yaml")}
    assert yaml_files and set(yaml_files.values()) == {YAML}
    assert detected("examples/sticker_drawer/*.tiacad")[
        REPO / "examples/sticker_drawer/sticker_tray_numbered.tiacad"] == LANGUAGE


def test_load_model_builds_yaml_like_the_parser():
    from tiacad_core.parser.tiacad_parser import TiaCADParser
    path = REPO / "tiacad_core/tests/fixtures/every_yaml_feature.yaml"
    doc = load_model(path)
    assert isinstance(doc, TiaCADDocument)
    assert doc.parts.list_parts() == TiaCADParser.parse_file(str(path)).parts.list_parts()


def test_load_model_passes_parameter_overrides(tmp_path):
    model = tmp_path / "plate.yaml"
    model.write_text("parameters:\n  w: 10\nparts:\n  plate:\n    primitive: box\n    size: ['${w}', 5, 2]\n")
    doc = load_model(model, param_overrides={"w": 30})
    assert doc.parameters["w"] == 30
    assert doc.get_part("plate").geometry.val().BoundingBox().xlen == pytest.approx(30)


def test_language_file_loads_through_the_language_front_end(tmp_path):
    model = tmp_path / "plate.tiacad"
    model.write_text("plate = box(width=10, depth=10, height=2)\nexport(plate)\n")
    doc = load_model(model)
    assert isinstance(doc, TiaCADDocument)
    assert doc.metadata["format"] == "tiacad"
    assert doc.default_part_name() == "plate"


def test_a_loop_is_routed_to_the_language_so_it_gets_the_language_error(tmp_path):
    model = tmp_path / "loop.tiacad"
    model.write_text("for i in [1]:\n    a = i\n")
    with pytest.raises(TiaCADParserError, match="'for' is not part of the language"):
        load_model(model)


def test_missing_file(tmp_path):
    with pytest.raises(TiaCADParserError, match="File not found"):
        load_model(tmp_path / "nope.yaml")


def test_validate_model_reports_instead_of_raising(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("parts:\n  a:\n    primitive: nosuchthing\n")
    ok, errors = validate_model(bad)
    assert not ok and errors
    assert validate_model(REPO / "tiacad_core/tests/fixtures/every_yaml_feature.yaml") == (True, [])
