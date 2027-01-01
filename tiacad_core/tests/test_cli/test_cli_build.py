"""Tests for `tiacad build` (cmd_build) — TCAD-VAL-9.

The primary user-facing entrypoint (parse -> export -> stats) had no direct
test; only its helpers (`_common.py`) and other commands were covered.
"""

from pathlib import Path
from types import SimpleNamespace

import pytest

from tiacad_core.cli import cmd_build

_SIMPLE_MODEL = "cube = box(width=10, depth=10, height=10)\nexport(cube)\n"


def _args(input_path, output=None, part=None, stats=False, verbose=False):
    return SimpleNamespace(
        input=str(input_path), output=output, part=part, stats=stats,
        verbose=verbose,
    )


@pytest.fixture
def simple_model(tmp_path):
    model = tmp_path / "box.tiacad"
    model.write_text(_SIMPLE_MODEL)
    return model


def test_build_default_output_succeeds(simple_model, capsys):
    exit_code = cmd_build(_args(simple_model))
    assert exit_code == 0
    output = simple_model.with_suffix(".3mf")
    assert output.exists()
    assert output.stat().st_size > 0
    assert "Exporting" in capsys.readouterr().out


def test_build_explicit_output_and_format(simple_model, tmp_path):
    output = tmp_path / "out.stl"
    exit_code = cmd_build(_args(simple_model, output=str(output)))
    assert exit_code == 0
    assert output.exists()
    assert output.stat().st_size > 0


def test_build_with_stats_prints_statistics(simple_model, tmp_path, capsys):
    output = tmp_path / "out.stl"
    exit_code = cmd_build(_args(simple_model, output=str(output), stats=True))
    assert exit_code == 0
    assert "Statistics" in capsys.readouterr().out or "Parts" in capsys.readouterr().out


def test_build_missing_file_fails(capsys):
    exit_code = cmd_build(_args("does_not_exist.tiacad"))
    assert exit_code == 1
    captured = capsys.readouterr()
    assert "File not found" in captured.out + captured.err


def test_build_parse_error_fails(tmp_path, capsys):
    model = tmp_path / "bad.tiacad"
    model.write_text("cube = boxx(width=10)\n")
    exit_code = cmd_build(_args(model))
    assert exit_code == 1


def test_build_stl_watertight_mesh_prints_no_warning(simple_model, tmp_path, capsys):
    """TCAD-BUG-3: a clean STL export should not trigger the watertightness warning."""
    output = tmp_path / "out.stl"
    exit_code = cmd_build(_args(simple_model, output=str(output)))
    assert exit_code == 0
    assert "not watertight" not in capsys.readouterr().out


def test_build_stl_pole_touching_revolve_auto_repairs_to_watertight(tmp_path, capsys):
    """TCAD-BUG-3 / KNOWN_LIMITATIONS.md #19: a revolve profile whose tips
    touch the axis at exactly r=0 makes OCCT's mesher leave a degenerate,
    zero-volume shard at each pole (the bug found while modeling
    an egg — see docs/developer/CASE_STUDY_MODELING_AN_EGG.md).
    The underlying B-Rep solid is valid; `tiacad build` now strips the
    tessellation shard(s) and re-exports a genuinely watertight STL instead
    of just warning about a broken one."""
    model = tmp_path / "bicone.tiacad"
    model.write_text("bicone = revolve(polygon(XZ, [0, 0], [5, 5], [0, 10]))\nexport(bicone)\n")
    output = tmp_path / "bicone.stl"
    exit_code = cmd_build(_args(model, output=str(output)))
    assert exit_code == 0
    out = capsys.readouterr().out
    assert "not watertight" not in out
    assert "Removed degenerate pole-tessellation shard" in out

    import trimesh
    assert trimesh.load(str(output)).is_watertight


def test_check_stl_watertight_still_warns_when_unrepairable(tmp_path, capsys):
    """A single-component mesh that's genuinely open (a missing face, not a
    pole-tessellation artifact) has nothing for shard-stripping to remove --
    `_check_stl_watertight` must still warn rather than silently accept it."""
    import trimesh
    from tiacad_core.cli.build import _check_stl_watertight

    box = trimesh.creation.box(extents=[10, 10, 10])
    open_box = trimesh.Trimesh(vertices=box.vertices, faces=box.faces[:-2])
    assert not open_box.is_watertight
    output = tmp_path / "open_box.stl"
    open_box.export(str(output))

    _check_stl_watertight(output)
    assert "not watertight" in capsys.readouterr().out
