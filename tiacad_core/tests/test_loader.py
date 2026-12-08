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
    "# only a comment\n",
    "",
])
def test_yaml_is_detected_as_yaml(text):
    assert detect_format(text) == YAML


@pytest.mark.parametrize("text", [
    "w = 10\nplate = box(size=[w, 5, 2])\nexport(plate)\n",
    '"""A description."""\nx = 9.5in\n',          # unit suffixes are not a syntax error
    "export(box(size=1))\n",
    "expect(p, volume=1)\n",
])
def test_language_is_detected_as_language(text):
    assert detect_format(text) == LANGUAGE


def test_every_shipped_model_is_yaml():
    """Today's examples/validation/*.tiacad files are YAML: the extension must not decide."""
    models = [p for pattern in ("examples/**/*.yaml", "examples/**/*.tiacad", "tiacad_core/stdlib/**/*.yaml")
              for p in REPO.glob(pattern)]
    assert len(models) > 100
    assert [str(p) for p in models if detect_format(p.read_text()) != YAML] == []


def test_load_model_builds_yaml_like_the_parser():
    from tiacad_core.parser.tiacad_parser import TiaCADParser
    path = REPO / "examples/trust/box_basic.yaml"
    doc = load_model(path)
    assert isinstance(doc, TiaCADDocument)
    assert doc.parts.list_parts() == TiaCADParser.parse_file(str(path)).parts.list_parts()


def test_load_model_passes_parameter_overrides(tmp_path):
    model = tmp_path / "plate.yaml"
    model.write_text("parameters:\n  w: 10\nparts:\n  plate:\n    primitive: box\n    size: ['${w}', 5, 2]\n")
    doc = load_model(model, param_overrides={"w": 30})
    assert doc.parameters["w"] == 30
    assert doc.get_part("plate").geometry.val().BoundingBox().xlen == pytest.approx(30)


def test_language_file_reports_front_end_not_built(tmp_path):
    model = tmp_path / "plate.tiacad"
    model.write_text("plate = box(size=[10, 10, 2])\nexport(plate)\n")
    with pytest.raises(TiaCADParserError, match="front end is not built yet"):
        load_model(model)


def test_missing_file(tmp_path):
    with pytest.raises(TiaCADParserError, match="File not found"):
        load_model(tmp_path / "nope.yaml")


def test_validate_model_reports_instead_of_raising(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("parts:\n  a:\n    primitive: nosuchthing\n")
    ok, errors = validate_model(bad)
    assert not ok and errors
    assert validate_model(REPO / "examples/trust/box_basic.yaml") == (True, [])
