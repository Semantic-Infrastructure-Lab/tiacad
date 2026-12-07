"""mirror operation and shell finishing (TCAD-24)."""

import pytest

from tiacad_core.parser.tiacad_parser import TiaCADParser


def _parts(operations, parts=None):
    doc = {
        'parts': parts or {
            'block': {'primitive': 'box', 'size': [20, 10, 8], 'origin': 'corner'},
            'peg': {'primitive': 'box', 'size': [2, 2, 2], 'origin': [2, 0, 8]},
        },
        'operations': operations,
    }
    return TiaCADParser.parse_dict(doc).parts


def _box(part):
    bb = part.geometry.val().BoundingBox()
    return tuple(round(v, 3) for v in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))


@pytest.mark.parametrize("plane, expected", [
    ('YZ', (16, 18, 0, 2, 8, 10)),     # flips X about x = 10
    ('XZ', (2, 4, 18, 20, 8, 10)),     # flips Y about y = 10
    ('XY', (2, 4, 0, 2, 10, 12)),      # flips Z about z = 10
])
def test_mirror_reflects_through_the_plane_at_origin(plane, expected):
    parts = _parts({'m': {'type': 'mirror', 'input': 'peg', 'plane': plane, 'origin': [10, 10, 10]}})
    assert _box(parts.get('m')) == pytest.approx(expected)
    assert parts.get('m').geometry.val().Volume() == pytest.approx(8)


def test_mirror_merge_keeps_the_input():
    parts = _parts({'m': {'type': 'mirror', 'input': 'peg', 'plane': 'YZ', 'origin': [10, 0, 0], 'merge': True}})
    assert _box(parts.get('m')) == pytest.approx((2, 18, 0, 2, 8, 10))
    assert parts.get('m').geometry.val().Volume() == pytest.approx(16)


def test_mirror_rejects_an_unknown_plane():
    with pytest.raises(Exception, match="needs plane: YZ"):
        _parts({'m': {'type': 'mirror', 'input': 'peg', 'plane': 'X'}})


def test_shell_with_open_top():
    parts = _parts({'cup': {'type': 'finishing', 'finish': 'shell', 'input': 'block',
                            'thickness': 1, 'faces': '>Z'}})
    assert parts.get('cup').geometry.val().Volume() == pytest.approx(20 * 10 * 8 - 18 * 8 * 7)
    assert _box(parts.get('cup')) == pytest.approx((0, 20, 0, 10, 0, 8))


def test_shell_closed():
    parts = _parts({'hollow': {'type': 'finishing', 'finish': 'shell', 'input': 'block', 'thickness': 1}})
    assert parts.get('hollow').geometry.val().Volume() == pytest.approx(20 * 10 * 8 - 18 * 8 * 6)


def test_shell_needs_a_positive_thickness():
    with pytest.raises(Exception, match="positive thickness"):
        _parts({'cup': {'type': 'finishing', 'finish': 'shell', 'input': 'block', 'thickness': 0}})
