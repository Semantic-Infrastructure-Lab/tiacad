"""The silent-failure benchmark tasks written in TiaCAD (eval/silent_failure_bench): every model
meets its own checks and passes the benchmark's checks, so the baseline stays valid as the language
changes."""
import importlib.util
from pathlib import Path

import pytest

from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract

ROOT = Path(__file__).resolve().parents[3]
BENCH = ROOT / "eval/silent_failure_bench"


@pytest.mark.parametrize("model", sorted(p.name for p in (BENCH / "models").glob("*.tiacad")))
def test_benchmark_model_meets_its_own_checks(model):
    result = check_contract(load_model(BENCH / "models" / model))
    assert result.ok, result.summary()


def test_benchmark_models_pass_the_benchmark_checks():
    spec = importlib.util.spec_from_file_location("grade", ROOT / "scripts/grade_silent_failure_bench.py")
    grade = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(grade)
    passed, total = grade.main([str(BENCH / "tasks"), str(BENCH / "tasks_placement")], str(BENCH / "models"))
    assert (passed, total) == (154, 154)
