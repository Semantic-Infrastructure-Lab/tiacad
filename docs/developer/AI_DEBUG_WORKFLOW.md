---
title: "Debugging a model from facts: tiacad debug bundles"
type: guide
beth_topics:
  - tiacad
  - debugging
  - agents
---

# Debugging a model from facts

For an agent, or a person, who has a model that came out wrong. An agent is good at comparing numbers between two builds and poor at
working out what went wrong from a picture of the last one. So look at what each step made, and at what changed.

For one piece, `./tiacad describe FILE -p NAME` is quicker. Use a bundle for a whole model, or to compare two versions.

```bash
./tiacad debug FILE --bundle before/
# change the model
./tiacad debug FILE --bundle after/ --compare before/
```

## What is in a bundle

| File | Holds | Read it |
|---|---|---|
| `manifest.json` | The list of files, and counts: parts, steps, validation issues, changes | First |
| `compare_report.json` | With `--compare`: `changed_steps`, the lines that were edited, and `changed_parts`, the pieces that came out different, with both values | Next, when something changed |
| `build_trace.json` | Every name in the order of the file: its line, its expression, what it reads, and the size, volume and place of the piece it makes | To find the step where it goes wrong |
| `contract_report.json` | Whether the model's `expect()` checks hold, and what `verify` would warn about | To see what is already known to be wrong |
| `part_summaries.json` | For each piece: bounds, volume, surface area, and whether its mesh is closed and in how many parts | For numbers on one piece |
| `resolved_model.json` | The same steps, then the parameters as used, what is exported, and the default piece | To check what was built |
| `validation_report.json` | Warnings about the assembly, with positions | After the checks |
| `final_trust.png`, `trust_render_manifest.json` | The 8-view picture, and whether it could be drawn (`--no-trust-render` leaves it out) | Last |

## The order to work in

1. Read `contract_report.json`. A failed check names the piece and both numbers.
2. With an earlier bundle, read `compare_report.json`. A piece in `changed_parts` that should not have moved is the thing to explain. Both lists are in
   alphabetical order; `build_trace.json` says which piece comes first in the file, and the rest usually follow from that one.
3. Without one, walk `build_trace.json` until a piece has the wrong size or place.
4. Fix it. Then add the `expect()` that would have caught it: [MODEL_VALIDATION.md](MODEL_VALIDATION.md).

Look at the picture for what nobody thought to check. It is weak at showing small errors and what is missing.
