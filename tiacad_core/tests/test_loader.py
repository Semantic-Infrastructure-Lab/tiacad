"""load_model(): the one way to read a model."""

import pytest

from tiacad_core.document import TiaCADDocument
from tiacad_core.loader import LANGUAGE, YAML, detect_format, load_model, validate_model
from tiacad_core.utils.exceptions import TiaCADParserError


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
    """TCAD-56: taken for YAML, these failed with no line number."""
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


def test_format_comes_from_content_not_extension(tmp_path):
    path = tmp_path / "m.yaml"
    path.write_text("plate = box(width=10, depth=10, height=2)\nexport(plate)\n")
    assert load_model(path).default_part_name() == "plate"


@pytest.mark.parametrize("name", ["old.yaml", "old.tiacad"])
def test_a_yaml_model_says_how_to_rewrite_it(tmp_path, name):
    path = tmp_path / name
    path.write_text("parts:\n  a:\n    primitive: box\n    size: [1, 2, 3]\n")
    with pytest.raises(TiaCADParserError, match=r"no longer reads those; rewrite it with: tiacad convert .*old\.\w+ -o old\.tiacad"):
        load_model(path)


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
    bad = tmp_path / "bad.tiacad"
    bad.write_text("a = boxx(width=1)\n")
    ok, errors = validate_model(bad)
    assert not ok and errors
    bad.write_text("a = box(width=1, depth=1, height=1)\nexport(a)\n")
    assert validate_model(bad) == (True, [])
