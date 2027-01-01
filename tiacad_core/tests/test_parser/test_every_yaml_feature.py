"""The YAML engine and `tiacad convert`, on one piece for each thing YAML can build.

The YAML examples that used to exercise both are gone; the engine stays until phase 6 of the migration, and the converter one release
longer. Volumes are worked out by hand, so a piece built wrong fails even if it was always built wrong.
"""

import importlib.util
from math import pi
from pathlib import Path

import pytest
import trimesh

from tiacad_core.language.convert import convert_file
from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract, count_solids
from tiacad_core.utils.geometry import exact_bounding_box
from tiacad_core.validation.assembly_validator import AssemblyValidator

REPO = Path(__file__).resolve().parents[3]
MODEL = REPO / "tiacad_core/tests/fixtures/every_yaml_feature.yaml"

VOLUMES = {
    "extruded": 50 * 20 * 10 - pi * 5**2 * 10,
    "spun_arc": pi * 10**2 * 5 + 2 / 3 * pi * 10**3,            # a cylinder with half a ball on it
    "spun_polygon": pi * 12 / 3 * (9**2 + 9 * 3 + 3**2),
    "swept": pi * 5**2 * 40,
    "lofted": 12 / 3 * (400 + 100 + 200),
    "drilled": 40 * 40 * 4 - 4 * pi * 2**2 * 4,
    "joined": 30 * 20 * 10,
    "shared": 10 * 20 * 10,
    "rounded": 20 * 20 * 10 - (4 - pi) * 2**2 * 10,
    "bevelled": 20 * 20 * 10 - 4 * 0.5 * 10,
    "turned": pi * 3**2 * 20,
    "ball": 4 / 3 * pi * 6**3,
}


@pytest.fixture(scope="module")
def doc():
    return load_model(MODEL)


@pytest.fixture(scope="module")
def compare():
    spec = importlib.util.spec_from_file_location("compare_models", REPO / "scripts/compare_models.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.compare


@pytest.mark.parametrize("piece", VOLUMES)
def test_each_piece_has_the_volume_worked_out_by_hand(doc, piece):
    part = doc.parts.get(piece)
    assert sum(s.Volume() for s in part.geometry.val().Solids()) == pytest.approx(VOLUMES[piece], rel=1e-6)
    assert count_solids(part) == 1


def test_a_turned_and_moved_piece_ends_up_where_it_should(doc):
    b = exact_bounding_box(doc.parts.get("turned").geometry.val())
    assert (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax) == pytest.approx((-3, 3, -10, 10, 27, 33), abs=1e-4)


@pytest.mark.parametrize("piece", ["extruded", "swept", "lofted", "drilled", "joined", "rounded", "bevelled"])
def test_the_mesh_that_would_be_printed_is_closed(doc, piece, tmp_path):
    path = tmp_path / "piece.stl"
    doc.parts.get(piece).geometry.val().exportStl(str(path))
    assert trimesh.load(str(path)).is_watertight


def test_contract_and_validator_have_nothing_to_report(doc):
    result = check_contract(doc)
    assert result.ok, result.summary()
    assert AssemblyValidator().validate_document(doc).error_count == 0


def test_every_piece_is_the_same_solid_after_convert(compare, tmp_path):
    converted = tmp_path / "converted.tiacad"
    converted.write_text(convert_file(MODEL)[0])
    results = compare(str(MODEL), str(converted), list(VOLUMES))
    assert [(name, message) for name, ok, message in results if not ok] == [] and len(results) == len(VOLUMES)
