"""Tests for `tiacad watch` (cmd_watch) — TCAD-VAL-9.

cmd_watch's loop (FileWatcher.start()) waits for file events until Ctrl+C, so here FileWatcher is mocked to check what
cmd_watch itself does: its arguments, how it sets FileWatcher up, and Ctrl+C. TestFileWatcher and
test_cli_language_models.py run the real one.
"""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from tiacad_core.cli import cmd_watch
from tiacad_core.cli.watch import _resolve_watch_export_path

_SIMPLE_MODEL = "cube = box(width=10, depth=10, height=10)\nexport(cube)\n"


def _args(input_path, export=None):
    return SimpleNamespace(input=str(input_path), export=export)


@pytest.fixture
def simple_model(tmp_path):
    model = tmp_path / "box.tiacad"
    model.write_text(_SIMPLE_MODEL)
    return model


class TestResolveWatchExportPath:
    def test_no_export_arg_returns_none(self):
        assert _resolve_watch_export_path(None) is None

    @pytest.mark.parametrize("ext", [".stl", ".3mf", ".step"])
    def test_supported_extension_returns_path(self, ext):
        result = _resolve_watch_export_path(f"out{ext}")
        assert result == Path(f"out{ext}")

    def test_unsupported_extension_returns_none(self, capsys):
        result = _resolve_watch_export_path("out.obj")
        assert result is None
        assert "Unsupported export format" in capsys.readouterr().err


class TestCmdWatch:
    def test_missing_file_fails(self, capsys):
        exit_code = cmd_watch(_args("does_not_exist.tiacad"))
        assert exit_code == 1
        captured = capsys.readouterr()
        assert "File not found" in captured.out + captured.err

    def test_invalid_export_extension_fails(self, simple_model, capsys):
        exit_code = cmd_watch(_args(simple_model, export="out.obj"))
        assert exit_code == 1
        captured = capsys.readouterr()
        assert "Unsupported export format" in captured.out + captured.err

    def test_constructs_filewatcher_and_starts_it(self, simple_model):
        with patch("tiacad_core.watcher.FileWatcher") as mock_cls:
            mock_instance = MagicMock()
            mock_cls.return_value = mock_instance

            exit_code = cmd_watch(_args(simple_model, export="out.stl"))

            assert exit_code == 0
            mock_cls.assert_called_once()
            call_args = mock_cls.call_args
            assert call_args.args[0] == Path(simple_model)
            assert call_args.kwargs["export_path"] == Path("out.stl")
            assert callable(call_args.kwargs["on_rebuild"])
            mock_instance.start.assert_called_once()

    def test_keyboard_interrupt_stops_cleanly(self, simple_model, capsys):
        with patch("tiacad_core.watcher.FileWatcher") as mock_cls:
            mock_instance = MagicMock()
            mock_instance.start.side_effect = KeyboardInterrupt
            mock_cls.return_value = mock_instance

            exit_code = cmd_watch(_args(simple_model))

            assert exit_code == 0
            assert "Stopped" in capsys.readouterr().out


class TestFileWatcher:
    def watcher(self, model, **kw):
        from tiacad_core.watcher import FileWatcher
        results = []
        return FileWatcher(model, on_rebuild=results.append, **kw), results

    def test_a_rebuild_exports_and_runs_the_checks(self, simple_model, tmp_path):
        watcher, results = self.watcher(simple_model, export_path=tmp_path / "out.stl")
        watcher._rebuild(is_initial=True)
        simple_model.write_text("cube = box(width=10, depth=10, height=10)\nexpect(cube, volume=5)\nexport(cube)\n")
        watcher._rebuild()
        assert (tmp_path / "out.stl").stat().st_size > 0
        assert [r.ok for r in results] == [True, False] and results[0].parts == 1 and "volume" in results[1].error

    def test_the_files_a_model_uses_are_watched_too(self, tmp_path):
        (tmp_path / "pin.tiacad").write_text("pin = cylinder(d=3, length=10)\n")
        (tmp_path / "pair.tiacad").write_text('use_pin = use("pin.tiacad")\npair = use_pin.pin\n')
        main = tmp_path / "main.tiacad"
        main.write_text('a = use("pair.tiacad").pair\nexport(a)\n')
        watcher, _ = self.watcher(main)
        assert {p.name for p in watcher._resolve_watch_paths()} == {"main.tiacad", "pair.tiacad", "pin.tiacad"}
