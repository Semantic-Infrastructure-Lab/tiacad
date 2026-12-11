---
title: "Silent-failure CAD benchmark tasks written in TiaCAD (baseline for an agent evaluation)"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - benchmark
  - silent-failure
  - evaluation
---

# Silent-failure CAD benchmark, in TiaCAD

The 13 tasks of *Done Is Not Correct* (silent failures of LLM agents writing CAD), each written as a
TiaCAD model with its own checks, and graded with the benchmark's 122 checks. This is the baseline
for step D of [LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md](../../docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md):
fresh agents writing these parts in TiaCAD and in build123d, graded the same way.

## Contents

| Path | What |
|---|---|
| `tasks/*.json` | The benchmark's task specifications and checks, unchanged (CC BY 4.0, see below) |
| `models/*.tiacad` | One TiaCAD model per task, written from the task's `nl_spec` |
| [scripts/grade_silent_failure_bench.py](../../scripts/grade_silent_failure_bench.py) | The benchmark's check kinds re-implemented (its code is not run) |

```bash
env -u PYTHONPATH .venv/bin/python scripts/grade_silent_failure_bench.py \
    eval/silent_failure_bench/tasks eval/silent_failure_bench/models
```

## Result (2026-12-10)

All 13 build and meet their own `expect` checks; 122 of 122 benchmark checks pass. Each model is 4
to 10 lines of geometry. **What this is not:** these were written by the session that designed the
language's hole and cylinder checks, with the benchmark's checks in view, so it shows the tasks can
be expressed and checked, not that an agent writes them correctly. The L-bracket's wall side was
chosen after seeing the grader (the spec allows either long edge; first written on the back edge, it
failed `com_y`). The fresh-agent comparison is the measurement. Its grader reads `.tiacad` files only; what the comparison needs first is in the research doc, "Before D runs" (TCAD-49).

What the models' own checks could not say: the benchmark's ±8% volume ranges (the language's `tol=`
is a length; the models state exact volumes worked out by hand instead) and its mass-centre offsets
(the models use side words and `holes_in(open=)` for the same orientation questions).

## Attribution

Task specifications from: Rodrigues, C., Rodrigues, C., and Reddy G, A. (2026). *Done Is Not
Correct: Measuring Silent Failures and Self-Verification Calibration When LLM Agents Take CAD
Actions.* Benchmark v1.0. https://github.com/rodriguescarson/cad-silent-failure-bench,
https://doi.org/10.5281/zenodo.22286324. Licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/); the files in `tasks/` are unmodified.
