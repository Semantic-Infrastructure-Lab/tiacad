"""Tests for `tiacad verify` (cmd_verify).

Every model named is checked against its own expect(), with a console summary and, with --json, a
machine-readable result.
"""

import json
from pathlib import Path
from types import SimpleNamespace


from tiacad_core.cli import cmd_verify

EXAMPLES_DIR = Path(__file__).parent.parent.parent.parent / "examples"


def _args(*paths, json_out=False, verbose=False):
    return SimpleNamespace(files=[str(p) for p in paths], json=json_out, verbose=verbose)


def test_verify_passing_contract_returns_zero(capsys):
    exit_code = cmd_verify(_args(EXAMPLES_DIR / "validation" / "T0_sphere.tiacad"))
    assert exit_code == 0
    assert "contract OK" in capsys.readouterr().out


def test_verify_passing_contract_json_output(capsys):
    exit_code = cmd_verify(_args(EXAMPLES_DIR / "validation" / "T0_sphere.tiacad", json_out=True))
    assert exit_code == 0

    out = capsys.readouterr().out
    payload = json.loads(out[out.index("{"):])
    assert payload["ok"] is True
    assert payload["part_name"] == "ball"
    assert payload["violations"] == []


def test_verify_no_contract_block_fails(tmp_path, capsys):
    (tmp_path / "plain.yaml").write_text("parts:\n  b: {primitive: box, size: [1, 1, 1]}\n")
    exit_code = cmd_verify(_args(tmp_path / "plain.yaml"))
    assert exit_code == 1
    assert "no expect: block" in capsys.readouterr().err


def test_verify_missing_file_fails(capsys):
    exit_code = cmd_verify(_args("does_not_exist.tiacad"))
    assert exit_code == 1
    assert "File not found" in capsys.readouterr().err


def test_verify_violated_contract_reports_failure_json(tmp_path, capsys):
    model = tmp_path / "bad_contract.tiacad"
    model.write_text(
        """
schema_version: "3.0"
metadata:
  name: Bad Contract Test
parts:
  block:
    primitive: box
    size: [10, 10, 10]
export:
  default_part: block
expect:
  final: block
  volume: 9999
  tol: { volume: 0.01 }
"""
    )

    exit_code = cmd_verify(_args(model, json_out=True))
    assert exit_code == 1

    captured = capsys.readouterr()
    assert "contract FAILED" in captured.err
    payload = json.loads(captured.out[captured.out.index("{"):])
    assert payload["ok"] is False
    assert payload["violations"] == [
        {"check": "volume", "message": "actual=1000.0000 expected=9999 (tol 0.0100)"}
    ]


GOOD = "part = box(width=10, depth=10, height=10)\nexpect(part, volume=1000)\nexport(part)\n"


def test_several_files_are_all_checked_and_one_failure_fails_the_run(tmp_path, capsys):
    (tmp_path / "a.tiacad").write_text(GOOD.replace("volume=1000", "volume=2000"))
    (tmp_path / "b.tiacad").write_text("part = nonsense(1)\n")
    (tmp_path / "c.tiacad").write_text(GOOD)
    assert cmd_verify(_args(tmp_path / "*.tiacad", json_out=True)) == 1
    out, err = capsys.readouterr()
    assert f"{tmp_path / 'c.tiacad'}: contract OK" in out and "1 of 3 models pass" in err
    records = json.loads(out[out.index("\n[") :])
    assert [r.get("ok") for r in records] == [False, None, True] and "nonsense" in records[1]["error"]


def test_a_missing_file_fails_the_run_but_the_others_are_checked(tmp_path, capsys):
    (tmp_path / "c.tiacad").write_text(GOOD)
    assert cmd_verify(_args(tmp_path / "c.tiacad", tmp_path / "typo.tiacad")) == 1
    out, err = capsys.readouterr()
    assert "contract OK" in out and "File not found" in err


def test_a_file_of_shared_numbers_has_nothing_to_fail(tmp_path, capsys):
    (tmp_path / "dims.tiacad").write_text("wall = 2\n")
    (tmp_path / "part.tiacad").write_text(GOOD)
    assert cmd_verify(_args(tmp_path / "*.tiacad")) == 0
    out = capsys.readouterr().out
    assert "only numbers" in out and "2 of 2 models pass" in out
