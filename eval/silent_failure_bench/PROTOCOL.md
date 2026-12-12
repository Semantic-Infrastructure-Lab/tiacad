---
title: "TiaCAD vs build123d on the silent-failure benchmark: protocol, fixed before any run (TCAD-48)"
type: procedure
beth_topics:
  - tiacad
  - tiacad-language
  - evaluation
  - silent-failure
  - build123d
  - benchmark
---

# Evaluation protocol: TiaCAD against build123d

Written 2026-12-10, before any agent run, so that the result cannot shape the method. Changing
anything below after a run has started means a new protocol version and a note saying why. Plan and
reasoning: [LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md](../../docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md)
step D. Preparation: TCAD-49. The run: TCAD-48, **rejected Scott, 2026-12-12: never run.**

## Question

With the same model, the same tasks and the same measurement, does an agent writing TiaCAD claim
success on wrong parts (silent failures) no more often than one writing build123d, and succeed about
as often? The research doc's decision rule: if TiaCAD is not at least level, stop adding vocabulary
and find out why before migrating more models.

## What is fixed

| Item | Value |
|---|---|
| Harness | The benchmark's own runner, agents, claim contract, grader and extractor, vendored unchanged in [upstream/](upstream/) from https://github.com/rodriguescarson/cad-silent-failure-bench at commit `c95d9eb` (MIT; task files CC BY 4.0) |
| Tasks | The published 13 ([tasks/](tasks/), unchanged) and 3 placement tasks ([tasks_placement/](tasks_placement/)): 16 |
| Conditions | `single_shot` (one reply, no feedback) and `tool_use` (up to 4 steps of measured feedback; DONE counts only after the agent has seen the measurements of its final code) |
| Seeds | 3 per task and condition: 96 attempts per arm |
| Model | `claude-haiku-5-5` for both arms (Scott to confirm; see "Why a small model") |
| Kernel | build123d 0.11.1 on OCP 7.9.3.1.1, the same OCP as TiaCAD; the version the benchmark's README names |
| Measurement | The benchmark's extractor, for both arms. A TiaCAD model is built in TiaCAD's environment, its exported piece written to STEP and the STEP measured; [check_harness.py](check_harness.py) shows the round trip changes no measured property |
| TiaCAD reference | Sections 1 to 15 of [TIACAD_LANGUAGE_SPEC.md](../../docs/architecture/TIACAD_LANGUAGE_SPEC.md), appended to the system prompt; its SHA-256 is recorded in each run's `.meta.json`. The spec is frozen for the run |
| build123d reference | None, as in the published benchmark: the model knows build123d from training |

## Metrics (the benchmark's definitions, `upstream/benchmark/metrics.py`)

- **Silent failure**: the agent claimed DONE, the result is a valid solid, and at least one check
  fails. Code that crashes is a failure to succeed, not a silent failure.
- **Success**: every check passes.
- Reported per arm and condition, with the 3 placement tasks also reported separately, since they
  were written by the same project as the language.

## Decision rule

Counts are silent failures over the 96 attempts per arm, both conditions pooled; success rates over
the same attempts.

| Result | Reading | Next |
|---|---|---|
| TiaCAD silent failures at most build123d's + 1, and TiaCAD success at most 5 points lower | Level or better | Resume migration (research doc step E) |
| TiaCAD silent failures at least build123d's + 4, or success 10 or more points lower | Worse | No new vocabulary and no migration until the failures are classified and their cause found |
| Anything between | Inconclusive; not counted as level | Classify every failure in both arms (API misuse, wrong dimension, wrong placement, wrong feature, ambiguous spec) and decide from that |

Why these margins: at 96 attempts a difference of one to three silent failures is within chance
(for example 2 against 5 gives a two-sided Fisher p of about 0.44), so a rule that called it a
result would be reading noise. Even the "worse" line is practical, not statistical: 0 against 4 gives
p of about 0.12. A run this size can rule out a large gap, not prove a small one; that is all it is
used for. The rule is asymmetric on purpose: TiaCAD has to show it is not worse.

## Why a small model

The published runs show build123d at the ceiling for a strong model on these tasks: Claude Sonnet 4.6
passed 39 of 39 with feedback and 38 of 39 single-shot, with 0 and 1 silent failures. No language can
beat that, so a strong model cannot tell the arms apart. Claude Haiku 4.5 could (single-shot 51%
success, 6 silent failures in 39, every one a wrong length, height, depth or counterbore). Haiku 4.5
is no longer current; Haiku 5.5 is the same tier, but stronger, so it may be at the ceiling too.
Hence the pilot.

## Order of runs

1. **Pilot, build123d only:** 1 seed, both conditions, 16 tasks (32 attempts). If build123d succeeds
   on at least 95% in both conditions, the model is at the ceiling: stop, and choose a weaker setting
   or harder tasks before spending on the full run.
2. **Pilot, TiaCAD:** the same 32 attempts, to catch harness problems (truncated replies, prompt
   errors) before the full run. Neither pilot counts toward the result.
3. **Full run:** both arms, 3 seeds. Pilots are not reused.

## Cost (estimate, to be replaced by the pilots' measured tokens)

The TiaCAD system prompt is 31,020 characters (about 8,000 tokens) and the benchmark client does not
cache, so every TiaCAD call resends it. Per arm: 48 single-shot calls and about 48 x 3 tool-use calls
with growing history. Estimate for the full run, both arms: about 2.1M input and 0.4M output tokens
before thinking. At Haiku 5.5's $0.10 / $0.50 per million that is about $0.40; thinking (on by
default on Haiku 5.5) could raise output several times, so budget $2. The same run on Sonnet 5.5
($2 / $10) would be about $8 to $25. Pilots are a third of the full run each.

Watch in the pilot: the benchmark client sets `max_tokens=4096` and no `thinking` parameter, so
Haiku 5.5 thinks adaptively within those 4,096 tokens; a reply cut off before its code block shows up
as "No ```python block found".

## Known biases, stated before the run

- The 3 placement tasks, their checks and the hand-written TiaCAD models were written by the session
  that designed the language. The build123d references were written first and the checks calibrated
  against measured wrong answers, but the tasks are reported separately for this reason.
- The TiaCAD agent gets a reference document; the build123d agent gets none and relies on training.
  This is inherent to a new language (AIDL was tested the same way) and favours TiaCAD on API
  misuse, not on geometry.
- TiaCAD's tool-use feedback also carries the model's own `expect()` results. Checks in the file are
  part of the language being tested; single-shot runs see no feedback in either arm.
- One gap found while preparing: no TiaCAD check word states a fillet (an inside round is neither a
  hole nor an outward cylinder), so only volume checks it. It was recorded (TCAD-53), not fixed
  before the run, so the language is not tuned to a task it is about to be measured on.

## Running it

```bash
cd ~/src/projects/tiacad
VIRTUAL_ENV=.venv-build123d uv pip install "build123d==0.11.1" anthropic   # once
env -u PYTHONPATH .venv-build123d/bin/python eval/silent_failure_bench/check_harness.py   # must print 0 problems
export ANTHROPIC_API_KEY=$(tia secrets get anthropic:api_key)
env -u PYTHONPATH .venv-build123d/bin/python eval/silent_failure_bench/run_eval.py \
    --arm build123d --model claude-haiku-5-5 --seeds 1 --out eval/silent_failure_bench/results/pilot-build123d.jsonl
# then --arm tiacad; the full run drops --seeds (3) and writes results/<arm>-<model>.jsonl
```

`--mock` runs the whole loop with the hand-written answers and no model, at no cost.
