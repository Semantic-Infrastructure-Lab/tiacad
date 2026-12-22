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

# Silent-failure CAD benchmark: TiaCAD against build123d

The 13 tasks of *Done Is Not Correct* (silent failures of LLM agents writing CAD), 3 placement tasks
added for TiaCAD, the benchmark's own harness, and a TiaCAD arm for it. This is step D of
[LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md](../../docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md):
fresh agents writing these parts in TiaCAD and in build123d, graded the same way. **How the run is
done and judged, fixed before any run: [PROTOCOL.md](PROTOCOL.md).**

> **Not run.** Scott, 2026-12-12: Scott decided not to run the evaluation (TCAD-48 rejected); the language is
> adopted without it. Everything here is kept as built and checked (TCAD-49), in case a measurement is
> wanted later. `.venv-build123d` is no longer needed and can be deleted.

## Contents

| Path | What |
|---|---|
| `tasks/*.json` | The benchmark's 13 task specifications and checks, unchanged (CC BY 4.0) |
| `tasks_placement/` | 3 tasks added here (enclosure with standoffs, bracket with one filleted edge, pipe tee), in the benchmark's format and check kinds, with build123d reference solutions |
| `upstream/` | The benchmark's code (MIT) at commit `c95d9eb`, unchanged: runner, agents and claim contract, grader, extractor; and its reference solutions |
| [run_eval.py](run_eval.py) | Runs either arm through the upstream harness; the TiaCAD arm changes only the prompt, the executor and the edit tasks' starting code |
| [tiacad_step.py](tiacad_step.py) | Builds a TiaCAD model and writes its exported piece to STEP (TiaCAD's environment) |
| `tiacad_starts/` | TiaCAD versions of the two edit tasks' starting code |
| [check_harness.py](check_harness.py) | Before any run: references pass, the STEP round trip is lossless, the TiaCAD models pass when measured by the benchmark's extractor, the TiaCAD starts build the same solids as the build123d ones |
| `models/*.tiacad` | One hand-written TiaCAD model per task |
| [scripts/grade_silent_failure_bench.py](../../scripts/grade_silent_failure_bench.py) | Quick gate for the test suite (no build123d): the benchmark's grader over properties measured the extractor's way |

Two environments: TiaCAD's `.venv`, and `.venv-build123d` (build123d 0.11.1, the same OCP 7.9.3.1.1;
build123d 0.14 brings OCP 8, where the benchmark's extractor fails on `Bnd_Box.Get`).

```bash
VIRTUAL_ENV=.venv-build123d uv pip install "build123d==0.11.1"
env -u PYTHONPATH .venv-build123d/bin/python eval/silent_failure_bench/check_harness.py    # 16 tasks, 0 problems
env -u PYTHONPATH .venv-build123d/bin/python eval/silent_failure_bench/run_eval.py --arm tiacad --mock --seeds 1
```

## Hand-written baseline (2026-12-10)

All 16 TiaCAD models build, meet their own `expect` checks, and pass all 154 benchmark checks as
measured by the benchmark's extractor. Each is 4 to 12 lines of geometry. **What this is not:**
these were written by the session that designed the language, with the checks in view, so they show
the tasks can be expressed and checked, not that an agent writes them correctly. The L-bracket's wall
side was chosen after seeing the grader (the spec allows either long edge; first written on the back
edge, it failed `com_y`). The fresh-agent comparison is the measurement.

What the models' own checks could not say: the benchmark's ±8% volume ranges (`volume_tol=`
can say them since 2026-12-22; the models state exact volumes worked out by hand instead), its mass-centre
offsets (the models use side words and `holes_in(open=)` for the same orientation questions), and a
fillet (T3-bracket-fillet: an inside round is neither a hole nor an outward cylinder, so only the
volume checks it, TCAD-53). TiaCAD's own feature finder also missed that fillet, which is why the
gate now measures cylinders the extractor's way.

## Attribution

Task specifications from: Rodrigues, C., Rodrigues, C., and Reddy G, A. (2026). *Done Is Not
Correct: Measuring Silent Failures and Self-Verification Calibration When LLM Agents Take CAD
Actions.* Benchmark v1.0. https://github.com/rodriguescarson/cad-silent-failure-bench,
https://doi.org/10.5281/zenodo.22286324. Licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/); the files in `tasks/` and `upstream/ref_solutions/`
are unmodified. The code in `upstream/benchmark/` is the same repository's, under the MIT licence in
`upstream/LICENSE`, unmodified.
