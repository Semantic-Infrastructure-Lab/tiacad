"""The tests themselves: none is out of pytest's reach, and none passes by not running.

A test indented into another function is never collected, and looks no different in a green run. A skip hides the thing it
was meant to report: thirty tests skipped on any error that mentioned lib3mf, which is most errors of a 3MF exporter.
See docs/developer/VALIDATION_STRENGTHENING.md section 4.5.
"""

import ast
from pathlib import Path

import pytest

FILES = sorted(Path(__file__).parent.rglob("*.py"))
FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)


def _out_of_reach(tree):
    return [inner.name for outer in ast.walk(tree) if isinstance(outer, FUNCTION)
            for inner in ast.walk(outer) if inner is not outer and isinstance(inner, FUNCTION) and inner.name.startswith("test_")]


def _skips(tree):
    return [node.lineno for node in ast.walk(tree)
            if isinstance(node, ast.Attribute) and node.attr in ("skip", "skipif", "importorskip", "xfail")]


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_every_test_is_collected_and_none_is_skipped(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    assert not _out_of_reach(tree), "inside another function, so pytest never runs them"
    assert not _skips(tree), "lines that skip a test; every package is required, so let it fail"


def test_these_checks_can_fail():
    bad = ast.parse("def test_a():\n    def test_b(): pass\n    pytest.skip('x')\n")
    assert _out_of_reach(bad) == ["test_b"] and _skips(bad) == [3]
