"""`tiacad convert` on one small piece for each thing a YAML model could build. Volumes are worked out by hand."""

from math import pi
from pathlib import Path

import pytest

from tiacad_core.language.convert import convert_file
from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract, count_solids
from tiacad_core.utils.geometry import exact_bounding_box
from tiacad_core.validation.assembly_validator import AssemblyValidator

MODEL = Path(__file__).resolve().parents[1] / "fixtures/every_yaml_feature.yaml"

# volume, then left, right, front, back, bottom, top
PIECES = {
    "extruded": (50 * 20 * 10 - pi * 5**2 * 10, (-25, 25, -10, 10, 0, 10)),
    "spun_arc": (pi * 10**2 * 5 + 2 / 3 * pi * 10**3, (-10, 10, -10, 10, 0, 15)),        # a cylinder with half a ball on it
    "spun_polygon": (pi * 12 / 3 * (9**2 + 9 * 3 + 3**2), (-9, 9, -9, 9, 0, 12)),
    "swept": (pi * 5**2 * 40, (-5, 20, -5, 5, 0, 25)),
    "lofted": (12 / 3 * (400 + 100 + 200), (-10, 10, -10, 10, 0, 12)),
    "drilled": (40 * 40 * 4 - 4 * pi * 2**2 * 4, (-20, 20, -20, 20, -2, 2)),
    "joined": (30 * 20 * 10, (0, 30, 0, 20, 0, 10)),
    "shared": (10 * 20 * 10, (10, 20, 0, 20, 0, 10)),
    "rounded": (20 * 20 * 10 - (4 - pi) * 2**2 * 10, (0, 20, 0, 20, 0, 10)),
    "bevelled": (20 * 20 * 10 - 4 * 0.5 * 10, (0, 20, 0, 20, 0, 10)),
    "turned": (pi * 3**2 * 20, (-3, 3, -10, 10, 27, 33)),
    "ball": (4 / 3 * pi * 6**3, (-6, 6, -6, 6, -6, 6)),
}


@pytest.fixture(scope="module")
def doc(tmp_path_factory):
    path = tmp_path_factory.mktemp("convert") / "converted.tiacad"
    path.write_text(convert_file(MODEL)[0])
    return load_model(path)


@pytest.mark.parametrize("piece", PIECES)
def test_each_piece_has_the_size_and_place_worked_out_by_hand(doc, piece):
    part, (volume, sides) = doc.parts.get(piece), PIECES[piece]
    shape = part.geometry.val()
    b = exact_bounding_box(shape)
    assert sum(s.Volume() for s in shape.Solids()) == pytest.approx(volume, rel=1e-6)
    assert (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax) == pytest.approx(sides, abs=1e-4)
    assert count_solids(part) == 1


def test_its_checks_come_across_and_hold(doc):
    result = check_contract(doc)
    assert result.ok, result.summary()
    assert AssemblyValidator().validate_document(doc).error_count == 0
