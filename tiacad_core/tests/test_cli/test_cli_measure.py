"""`tiacad measure`: the distance between two pieces, sides or points, printed or as JSON."""

import json
from types import SimpleNamespace

import pytest

from tiacad_core.cli import cmd_measure


@pytest.fixture
def stack(tmp_path):
    path = tmp_path / "stack.tiacad"
    path.write_text("base = box(width=100, depth=50, height=20, bottom=0)\n"
                    "lid = box(width=80, depth=40, height=15, bottom=27.5)\nexport(lid)\n")
    return path


def _args(input_path, ref1, ref2, json_out=False):
    return SimpleNamespace(input=str(input_path), ref1=ref1, ref2=ref2, json=json_out, verbose=False)


@pytest.mark.parametrize("a, b, distance", [
    ("base.top", "lid.bottom", 7.5), ("base", "lid", 7.5), ("base.top.center", "lid.bottom.center", 7.5), ("base.left", "lid.left", 10)])
def test_distance(stack, capsys, a, b, distance):
    assert cmd_measure(_args(stack, a, b, json_out=True)) == 0
    assert json.loads(capsys.readouterr().out)["distance"] == pytest.approx(distance)


def test_printed(stack, capsys):
    assert cmd_measure(_args(stack, "base.top.center", "lid.bottom.center")) == 0
    out = capsys.readouterr().out
    assert "distance:  7.5000" in out and "offset:" in out


def test_missing_file_and_unknown_name_fail(stack, capsys):
    assert cmd_measure(_args("does_not_exist.tiacad", "a", "b")) == 1
    assert "File not found" in capsys.readouterr().err
    assert cmd_measure(_args(stack, "nope", "lid")) == 1
    assert "Could not measure" in capsys.readouterr().err
