---
title: "What would make the TiaCAD language strongest: outside evidence, stress test, recommended path"
type: analysis
beth_topics:
  - tiacad
  - tiacad-language
  - edge-selection
  - agent-ergonomics
  - text-to-cad
  - benchmark
---

# What would make the TiaCAD language strongest

Research of 2026-12-10, judged against [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md).
**Status: steps A to C are done (see "Path"); D was prepared and then dropped (Scott, 2026-12-12).** The order
adopted on 2026-12-10 put D, an evaluation against build123d, before more migration. The harness was
built (TCAD-49), but Scott decided not to run it: the language is adopted on judgment and production
use, so migration goes on (E) without the gate. TCAD-48 is rejected; the harness stays in
`eval/silent_failure_bench/` if a measurement is ever wanted.

## Recommendation

Keep the language. The next gains are not more vocabulary or finishing the YAML migration. They are,
in order:

1. **Say which edge or face you mean after a join**, using piece names.
2. **Check features, not only boxes and volumes** (a hole of this size, here, going through).
3. **Fix the places it fails quietly or unhelpfully** (section "Stress test").
4. **Measure it against build123d** with fresh agents. Until then "stronger" is a belief.

Converting old demos moves down: it makes no new model possible.

## Outside evidence

| Finding | Source | How far to trust it |
|---|---|---|
| Single-shot agents claimed success on 98% of CAD tasks and were silently wrong on 14.1%. A loop that required measuring before claiming cut that to 3.2%. An ablation credits the *claim contract*, not the extra feedback. | [Done Is Not Correct, arXiv 2611.10063](https://arxiv.org/abs/2611.10063) (Nov 2026) | Preprint, 13 tasks, 4 models. Code and tasks released. |
| A relational DSL the model had never seen (AIDL: named references, hierarchy, a constraint solver) matched or beat OpenSCAD, which it was trained on, few-shot. | [AIDL, arXiv 2502.09819](https://arxiv.org/abs/2502.09819) (2025) | Visual judging, mostly 2D, older models. |
| On CADGenBench the same model scores far higher with measuring tools (36% to 60% on generation), and as of 2026-10-30 every top-10 entry naming its tool used build123d. | [Forgent3D comparison](https://www.forgent3d.com/en/blog/ai-cad-languages), [CADGenBench](https://github.com/huggingface/cadgenbench) | Vendor article built on build123d; leaderboard figures not checked first-hand. |
| About 64% of "successful" CAD edits silently break other features (BenchCAD). | Quoted in the same article | Second-hand; paper not read. |
| Referring to existing faces and edges is where code CAD goes wrong most. KCL uses author-chosen tags; FeatureScript queries by "which step made it". | Same article | Judgement, consistent with our own test below. |

Reading: a small relational language is a defensible bet, because what a model has seen decides
whether the first draft runs, while references and measurement decide whether the part is right.
It is **not** shown that TiaCAD beats build123d with the same tools.

## Stress test

Eight printable parts written straight from the spec (enclosure and lid, L bracket with gussets,
scalloped knob, pipe flange, leaning phone stand, vertical wheel, spur gear, wall hook).

**Held up:** labelled sides, joins, `drill`, `mirror`, `copies`, `describe` (it flagged the wheel's
floating hub), and most error messages.

| Gap | What happened |
|---|---|
| Edges can only be picked by bounding-box side or kind | The flange's hub-to-plate fillet cannot be said: `edges=circles` rounds every circle. The bore's entry chamfer cannot be picked alone. |
| Kernel failures have no line and no fix | `fillet(solid, r=3, edges=parallel(X))` stops with `BRep_API: command not done`. The failing name was not even used by the export. |
| `ring()` only turns about the vertical | A wheel with a horizontal axle built "successfully" with its spokes in the wrong plane. |
| The hint for that loops | `ring(axis=Y)` says "write along=", and `ring(along=back)` says `ring()` has no `along`. |
| No feature checks | `expect` has volume, bbox, sides, solids, thickness and relations. It cannot say "four 6.5 mm holes on a 60 mm circle". |
| `sweep` follows polylines only | The hook's arm is mitred where it should bend. |
| Computed outlines cannot be written | Gear tooth points were typed by hand; there is no way to compute an involute. |
| `describe` speaks only in bounding-box sides | A counterbore open on the base's top reads "inside the part (reaches no side)". |

## Edges where two pieces meet (prototyped)

Every piece already has a name, so the natural words are `fillet(p, r=3, edges=where(hub, plate))`.
No tags are written and no OCCT history is needed: take the result's edges that lie on the surfaces
of both pieces, and drop those that are already an edge of both (a flush outer corner).

```python
def meeting(result, a, b):
    for e in result.Edges():
        on_both = all(on_surface(e.positionAt(t), a) and on_surface(e.positionAt(t), b)
                      for t in (0.13, 0.5, 0.87))
        if on_both and not (on_edge_of(a, e) and on_edge_of(b, e)):
            yield e
```

All six cases picked the intended edges and filleted or chamfered to a valid solid: flange hub to
plate (1 edge), bore entry (2: both ends), L bracket inside corner (1), boss on a plate (1),
horizontal boss into a wall (1), hole rims (2). The first version also took the bracket's outer
flush corner; the "edge of both" rule fixed it.

**What the implementation changed.** "Lies on both surfaces" was wrong on the production tray: the
shelf's top is coplanar with the box's top, so the digit outlines matched. The shipped rule probes
eight points 0.01 mm around the edge: the inside of `a` and of `b` must both change there and must
not coincide. That removes shared faces and flush corners, makes the order irrelevant, and lets
either piece be the joined result. It now handles a pipe tee's saddle seam, a seam split by a slot,
and a sphere sunk into a plate. Speed: 41 digit-rim edges of the tray in 0.43 s once the solid
classifier is built once per piece (5.6 s rebuilding it per point). Not reached: a cut's inner
corners, which lie on the cutter alone.

## Path

| Step | Work | Done when |
|---|---|---|
| A | Line numbers on kernel failures, `ring()` about any side word, honest hints | The three stress-test failures read correctly. *Done 2026-12-10 (TCAD-46, TCAD-47).* |
| B | `where(a, b)` edge selector | The flange and bracket are written as intended; untested cases above have goldens. *Done 2026-12-10: spec section 10, golden `examples/language/pipe_flange.tiacad`, tests in `test_front_end.py`.* |
| C | Feature checks (`expect` holes: size, position, through) and `check --json` | The silent-failure benchmark's requirements can each be written as a check. *Done 2026-12-10: `holes_in(d=, count=, at=, through=, depth=, open=, along=)`, `cylinders_in(d=, length=, count=, at=, along=)`, holes and rounds in `describe`, a closed-void default check; JSON already existed (`tiacad verify --json`). The benchmark's 13 tasks are written in TiaCAD in [eval/silent_failure_bench/](../../eval/silent_failure_bench/README.md): 122/122 of its checks pass. Not expressible in a model's own checks: its ±8% volume ranges and its mass-centre offsets.* |
| D | Evaluation: the benchmark's [13 tasks](https://github.com/rodriguescarson/cad-silent-failure-bench) plus 3 placement tasks, through the benchmark's own harness; fresh agents, TiaCAD and build123d, same model and same measurement | A number for each, on silent failures and success. *Ready: harness, 16 tasks, measurement checks and protocol in `eval/silent_failure_bench/` (TCAD-49). Waits on Scott's approval of the model and the pilot (TCAD-48); [PROTOCOL.md](../../eval/silent_failure_bench/PROTOCOL.md).* |
| E | Resume migration: retire the demos, convert only what a test or a user needs | YAML parser deleted |

**What writing the benchmark showed (2026-12-10).** The counterbore task exposed that `holes_in`
could not tell a counterbore cut from the top from one cut from the bottom (same size, volume and
axis): `open=top` was added. The stepped-shaft task exposed that faces on one axis with one
diameter must be split into stretches, or two bearing seats read as one 120 mm cylinder. The tasks
are simple turned and drilled parts, so they test checking more than modelling; edits and larger
parts (enclosures, brackets with fillets) are where the language's `where()` and placement words
would be tested.

**Decision rule for D (not applied: D was dropped, Scott, 2026-12-12):** if TiaCAD is not at least level with build123d on silent failures, stop
adding vocabulary and find out why before migrating further. D costs model usage, so it needs a
budget first. The benchmark's task files were copied unchanged; its code and reference solutions
were not.

### Before D runs (TCAD-49)

A review on 2026-12-10 found D neither runnable nor fair as set up. Each item below is done before
any agent runs; none of them costs model usage. **All seven were done on 2026-12-10**; the result is
[eval/silent_failure_bench/PROTOCOL.md](../../eval/silent_failure_bench/PROTOCOL.md). The biggest
change: the benchmark ships its whole harness (MIT), so both arms now run through it unchanged, and
the published runs show a strong model at the ceiling with build123d (Sonnet 4.6: 39/39 with
feedback), so the run uses a small model after a pilot that checks for the same ceiling.

1. **One grader for both sides.** `scripts/grade_silent_failure_bench.py` loads `.tiacad` files only.
   Both sides export STEP, and the same code measures both.
2. **A neutral measurement.** Holes and cylinders are found with `tiacad_core.language.features`,
   the code a TiaCAD agent checks itself with, so an error in it would be shared by the agent and
   the grader. Check it against the benchmark's own extractor on its reference solutions, or use
   that extractor.
3. **build123d installed** in its own environment, with the same build, measure and describe tools
   the TiaCAD side gets.
4. **Equal starting points for the edit tasks.** `T4-bushing-bore-edit` and `T4-flange-8bolt-edit`
   start from build123d code; the TiaCAD side gets an equivalent starting model.
5. **The agent's claim is recorded.** A silent failure is a claimed success that the grader fails,
   so the brief asks for an explicit final claim.
6. **Tasks that test placement.** The 13 tasks are turned and drilled parts. Add 3 to 5 (an
   enclosure and lid, a bracket filleted after a join) with checks written before either side runs.
7. **The threshold is fixed in advance.** At 13 tasks x 3 runs, one or two failures either way is
   noise; say what difference counts before seeing results.

Still deliberately out: loops, user functions, a constraint solver. For computed shapes such as
gears, a vetted `std/` component is the better answer than programming in model files, once a real
part needs one.
