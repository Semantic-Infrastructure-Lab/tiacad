---
title: "TiaCAD language goals: what the language is for, who uses it, and how features are judged"
type: architecture
beth_topics:
  - tiacad
  - tiacad-language
  - language-goals
  - dsl-design
  - composability
beth_weight: 2.0
---

# TiaCAD language goals

Read this before proposing or reviewing any change to the language. The syntax and the build plan
are in [TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md); this page says what they are for, and
changes far less often.

## What TiaCAD is for

Describing physical parts and assemblies, mostly for 3D printing, in files that read like a
description of the part, compose into larger designs, and check themselves.

## Who uses it

**Agents write models; humans direct and review them.** The language serves both, but the two
fail differently:

- **Agents** write Python-shaped code well and are patient with explicit detail. They fail at
  spatial reasoning done in their heads: coordinate arithmetic, which way "front" points, rotation
  directions, comments that drift from the code. Every broken shipped example found so far
  (TCAD-37) had that cause. Agents cannot see a render well, so they need answers as text.
- **Humans** need to look at a model and tell whether it is right, without doing arithmetic.

## Goals, ranked

When two goals conflict, the higher one wins.

1. **Says what you mean in modeling terms.** Sides, relationships and features ("on the base",
   "a hole in the top", "round the top edges"), not coordinates and axis signs.
2. **Correct by construction, and checkable.** Parts are placed relative to each other, so a change
   to one dimension cannot leave another part floating. Contracts in the file state what must stay
   true, and an agent writes them as it builds.
3. **Composable at every scale.** A step, a part, a component, a library. Any named piece can be
   built, viewed and checked on its own. A component has a declared interface (parameters, pieces,
   marks) and can take geometry as well as numbers.
4. **Easy for an agent to write correctly and to verify without looking.** No silent defaults,
   errors that say how to fix them, and text answers to spatial questions (what does this touch,
   what overlaps, how far apart).
5. **Quick for a human to review.** Short, named steps in build order; relations instead of numbers.
6. **Small and closed.** Few concepts, one way to say each thing, every name checked, nothing in a
   model file executed.

## Non-goals

- **Compatibility with the YAML format.** Models are rewritten, not carried over.
- **General-purpose programming.** No loops, user-defined functions or imports of code. Reuse comes
  from components, patterns and parameters.
- **Constraint solving.** Relations are stated directly (`on=`, marks); nothing is solved for.
- **Every CAD operation.** A feature is added when a real model needs it.

## Judging a proposed feature

A feature goes in only when all of these have an answer:

1. **Which goal does it serve,** and does it cost a higher one?
2. **Which real model needs it?** Name the file. A hypothetical need waits.
3. **How does it read?** Write the model with and without it; the version a reviewer understands
   faster wins.
4. **What can go wrong, and is it checked?** Every name in it is resolved before building,
   including branches that are not built.
5. **What does it replace?** Prefer one general form over several special ones.

Examples: conditional composition (`part if flag else nothing`) serves goals 3 and 5 for families of
parts, and waits for a real model such as a blank tray with no number. Passing pieces into
components (`use("enclosure.tiacad", contents=pcb)`) serves goal 3, and is how a library avoids
needing user-defined functions.

## Related

- [TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md): syntax, semantics, the build plan
- [TIACAD_LANGUAGE_V2.md](TIACAD_LANGUAGE_V2.md): why the vocabulary is as it is, judged against these goals
- [LANGUAGE_SIMPLIFICATION_2026-12-07.md](LANGUAGE_SIMPLIFICATION_2026-12-07.md): the measurements
  and experiments that led to the language
