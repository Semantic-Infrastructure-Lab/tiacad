"""Unknown keys are errors, not silently ignored (TCAD-20)."""

import glob
from pathlib import Path

import pytest
import yaml

from tiacad_core.parser.known_keys import find_unknown_keys
from tiacad_core.parser.parse_pipeline import normalize_yaml_aliases
from tiacad_core.parser.tiacad_parser import TiaCADParser

REPO = Path(__file__).resolve().parents[3]


def _doc(**sections):
    base = {'parts': {'b': {'primitive': 'box', 'size': [10, 10, 10]}}}
    base.update(sections)
    return base


def test_misspelled_operation_key_is_an_error_with_a_suggestion():
    doc = _doc(
        sketches={'s': {'plane': 'XY', 'shapes': [{'type': 'circle', 'radius': 2}]}},
        operations={'e': {'type': 'extrude', 'sketch': 's', 'distance': 3, 'tapper': 10}},
    )
    with pytest.raises(Exception, match=r"operation 'e' \(extrude\): unknown key 'tapper'; did you mean `taper`"):
        TiaCADParser.parse_dict(doc)


def test_center_on_a_part_points_to_origin():
    doc = {'parts': {'b': {'primitive': 'box', 'size': [1, 1, 1], 'center': False}}}
    assert find_unknown_keys(doc) == [
        "part 'b' (box): unknown key 'center'; use `origin: center` (or corner, base, [x, y, z])"]


def test_dimension_beside_parameters_is_reported_as_ignored():
    doc = {'parts': {'c': {'primitive': 'cylinder', 'parameters': {'radius': 2}, 'length': 5}}}
    problems = find_unknown_keys(doc)
    assert problems == ["part 'c' (cylinder): 'length' is ignored because the part has `parameters:`; move it there"]


def test_transform_step_and_sketch_shape_keys_are_checked():
    doc = _doc(
        sketches={'s': {'plane': 'XY', 'shapes': [{'type': 'rectangle', 'width': 1, 'heigth': 2}]}},
        operations={'t': {'type': 'transform', 'input': 'b',
                          'transforms': [{'rotate': {'axis': 'Z', 'angel': 5, 'origin': [0, 0, 0]}}]}},
    )
    problems = find_unknown_keys(doc)
    assert any("unknown key 'heigth'; did you mean `height`" in p for p in problems)
    assert any("unknown key 'angel'; did you mean `angle`" in p for p in problems)


def test_underscore_keys_are_free_for_notes():
    doc = {'parts': {'b': {'primitive': 'box', 'size': [1, 1, 1], '_note': 'anything'}}}
    assert find_unknown_keys(doc) == []


def test_every_shipped_model_uses_only_known_keys():
    files = sorted(glob.glob(str(REPO / 'examples/**/*.yaml'), recursive=True)
                   + glob.glob(str(REPO / 'tiacad_core/**/*.yaml'), recursive=True))
    bad = []
    for f in files:
        try:
            data = yaml.safe_load(open(f))
        except yaml.YAMLError:
            continue
        if isinstance(data, dict):
            bad += [f"{f}: {p}" for p in find_unknown_keys(normalize_yaml_aliases(data))]
    assert bad == []


def test_operation_color_overrides_the_inherited_one():
    doc = {
        'parts': {'b': {'primitive': 'box', 'size': [1, 1, 1], 'color': 'red'}},
        'operations': {'moved': {'type': 'transform', 'input': 'b', 'color': 'blue',
                                 'transforms': [{'translate': [5, 0, 0]}]}},
    }
    parts = TiaCADParser.parse_dict(doc).parts
    assert parts.get('b').metadata['color'][:3] == pytest.approx((1, 0, 0), abs=0.01)
    assert parts.get('moved').metadata['color'][:3] == pytest.approx((0, 0, 1), abs=0.01)
