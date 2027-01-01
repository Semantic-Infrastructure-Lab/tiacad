---
title: "How to show a TiaCAD model is right"
type: guide
beth_topics:
  - tiacad
  - tiacad-language
  - model-validation
  - correctness
---

# How to show a model is right

A model that builds can still be wrong: a hole that misses, a part turned the wrong way, a board screwed through its edge. This
page is how to find that out before printing. For TiaCAD's own tests, see [TESTING_GUIDE.md](TESTING_GUIDE.md).

## The steps

1. **Write down what has to be true** as `expect()` statements, while building the part. See below for which ones.
2. **`./tiacad verify FILE`.** Read the warnings as well: each names a step that builds but is probably a mistake.
3. **`./tiacad describe FILE -p NAME`** and compare it with what you meant: sides, holes, and what each step added or removed.
4. **`./tiacad render FILE`** and look at it, for what nobody thought to check. `--section x=40` shows the inside.
5. **`./tiacad validate-geometry FILE`** before printing, then the report from `scripts/print_part.py` ([PRINTERS.md](PRINTERS.md)).

Then ask what would still pass if the part were wrong. A display that could slide, a thin edge and unreadable text all
passed `verify` on a real part, because nobody had written down that they mattered.

## Checks worth writing

| To be sure that | Write |
|---|---|
| Holes are the right size, in the right place, and go as deep as they should | `expect(holes_in(part, d=4.5, through=True, at=[...]))` |
| Something fits | Model the thing that has to fit as a piece, then `expect(no_overlap(part, display))` and `expect(clearance(part, display), min=0.2)` |
| Something rests on something | `expect(touching(lid, box_rim))` |
| A part is the right way round | A side's position: `expect(arm, top=54.58)`. Size and volume stay the same when a part is turned the wrong way |
| A wall is thick enough | `expect(part, thickness_min=1.2)`; for one exact place, intersect the part with a thin column and check the sides of that |
| Nothing else changed | `expect(part, volume=31616.23, bbox=[80, 60, 16])` |

Every exported piece is also checked, without asking, for being one valid solid with no sealed hollow and no paper-thin skin. Two
exports may touch but not overlap. `./tiacad help expect` lists everything.

## Numbers: written out, and worked out

- **Write the number, not a formula over the model's own parameters.** `expect(plate, bbox=[W, D, T])` passes whatever `W` is, including
  after someone changes it by mistake. `verify` warns about it.
- **Work it out from the design, not from the build.** Say how in a comment: `# 60*60*20 - pi * 12^2 * 20`. A number copied from
  `describe` proves only that the part has not changed since. If there is no formula, say that it was measured.
- **Prefer a check that says what the part is for** over a volume. `holes_in` explains its own failure; a volume only says something
  is different.

## What a picture can and cannot do

Look at the render for what has no check: a wrong side, an odd overlap, a part floating free. But a picture is weak at showing
what is *missing*. A plate without its holes looks like a plate. It is also weak at small errors, and a picture that matches last month's
only shows that nothing changed. Anything you can state as a number, state as a number.

[A real case](VALIDATION_CASE_STUDY_MOUNTING_HOLES.md): mounting holes that cut nothing, in an example everyone had looked at.

## When an agent reviews a model

Give it facts first and pictures second: the file, `verify --json`, `describe` of each exported piece, and for a change the
comparison from `./tiacad debug FILE --bundle after/ --compare before/` ([AI_DEBUG_WORKFLOW.md](AI_DEBUG_WORKFLOW.md)). Ask it which check is missing,
and which step first looks wrong. Do not ask it to approve a part from a picture.

## YAML models

The same steps work on a model in the older format, with its `expect:` block in place of `expect()`
([YAML_REFERENCE.md](../user/YAML_REFERENCE.md)). `describe` reads only language files; use `check` and `measure`.
