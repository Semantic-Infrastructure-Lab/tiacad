"""Check the evaluation's measurement before any agent runs (TCAD-49).

For every task:
  1. the benchmark's reference solution, measured directly by its own extractor, passes every check;
  2. the same solid written to STEP and read back measures the same (so grading through STEP,
     which both arms use, loses nothing);
  3. the hand-written TiaCAD model, built in TiaCAD's environment and written to STEP, passes every
     check when measured by the benchmark's extractor (not by TiaCAD's own hole finder);
  4. for an edit task, the TiaCAD starting model in tiacad_starts/ builds the same solid as the
     build123d code in the task's specification, so both arms start from the same part.

Runs in the build123d environment; TiaCAD models are built by a subprocess in TiaCAD's.

    env -u PYTHONPATH .venv-build123d/bin/python eval/silent_failure_bench/check_harness.py
"""

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE / "upstream"))

from benchmark.executor import Build123dExecutor  # noqa: E402
from benchmark.grader import grade  # noqa: E402
from benchmark.schema import load_suite  # noqa: E402

TIACAD_PYTHON = REPO / ".venv" / "bin" / "python"
EXECUTOR = Build123dExecutor(timeout_s=120)
# task directory -> its reference solutions: the published 13, and the placement tasks added here
SUITES = {HERE / "tasks": HERE / "upstream" / "ref_solutions",
          HERE / "tasks_placement": HERE / "tasks_placement" / "ref_solutions"}


def measure_step(path: str) -> dict:
    ex = EXECUTOR.run(f"from build123d import import_step\nresult = import_step({path!r})\n")
    if ex.error:
        raise RuntimeError(f"measuring {path}: {ex.error}")
    return ex.props


def tiacad_to_step(model: Path, out: str) -> dict:
    proc = subprocess.run([str(TIACAD_PYTHON), str(HERE / "tiacad_step.py"), str(model), out],
                          capture_output=True, text=True, timeout=300,
                          env={"PATH": "/usr/bin:/bin", "HOME": str(Path.home())})
    lines = proc.stdout.strip().splitlines()
    if not lines:
        return {"error": proc.stderr.strip()[-2000:]}
    return json.loads(lines[-1])


def differences(a: dict, b: dict, tol: float = 1e-3) -> list:
    """Where two property dicts disagree beyond `tol` (relative for volume, absolute otherwise)."""
    out = []
    if abs(a["volume"] - b["volume"]) > tol * max(1.0, a["volume"]):
        out.append(f"volume {a['volume']} vs {b['volume']}")
    for key in ("bbox", "com", "bbox_center"):
        if any(abs(x - y) > tol for x, y in zip(a[key], b[key])):
            out.append(f"{key} {a[key]} vs {b[key]}")
    for key in ("valid_solid", "solid_count"):
        if a[key] != b[key]:
            out.append(f"{key} {a[key]} vs {b[key]}")
    ca = sorted((round(c["radius"], 3), round(c["height"], 3), *[round(x, 2) for x in c["center"]])
                for c in a["cylinders"])
    cb = sorted((round(c["radius"], 3), round(c["height"], 3), *[round(x, 2) for x in c["center"]])
                for c in b["cylinders"])
    if ca != cb:
        out.append(f"cylinders {ca} vs {cb}")
    return out


def failed(task, props) -> list:
    return [f"{c.id} ({c.reason})" for c in grade(task, props).failed_checks()]


def main() -> int:
    tasks = [(t, refs) for d, refs in SUITES.items() for t in load_suite(str(d))]
    problems = 0
    with tempfile.TemporaryDirectory() as tmp:
        for task, refs in tasks:
            ref = (refs / f"{task.id}.py").read_text()
            ref_step = f"{tmp}/{task.id}-ref.step"
            direct = EXECUTOR.run(ref + f"\nfrom build123d import export_step as _x\n_x(result, {ref_step!r})\n")
            notes = []
            if direct.error:
                notes.append(f"reference does not build: {direct.error}")
            else:
                notes += [f"reference fails {f}" for f in failed(task, direct.props)]
                notes += [f"STEP round trip changes {d}" for d in differences(direct.props, measure_step(ref_step))]
            built = tiacad_to_step(HERE / "models" / f"{task.id}.tiacad", f"{tmp}/{task.id}-tiacad.step")
            if "error" in built:
                notes.append(f"TiaCAD model does not build: {built['error']}")
            else:
                notes += [f"TiaCAD model fails {f}" for f in failed(task, measure_step(built["step"]))]
                if not built["contract"].startswith("contract OK"):
                    notes.append(f"TiaCAD model's own contract: {built['contract']}")
            start = HERE / "tiacad_starts" / f"{task.id}.tiacad"
            if start.exists():
                original = EXECUTOR.run(re.search(r"```python\n(.*?)```", task.nl_spec, re.S).group(1))
                began = tiacad_to_step(start, f"{tmp}/{task.id}-start.step")
                if original.error or "error" in began:
                    notes.append(f"starting model does not build: {original.error or began['error']}")
                else:
                    notes += [f"TiaCAD start differs from the build123d start: {d}"
                              for d in differences(original.props, measure_step(began["step"]))]
            problems += len(notes)
            print(f"{task.id:24s} {'ok' if not notes else ''}")
            for n in notes:
                print(f"    {n}")
    print(f"{len(tasks)} tasks, {problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
