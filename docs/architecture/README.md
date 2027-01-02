---
title: "How TiaCAD is built"
type: architecture
beth_topics:
  - tiacad
  - architecture
  - tiacad-language
---

# How TiaCAD is built

A model file goes in; a document of built, named solids comes out; every command reads that document.

```
model.tiacad
   │  loader.load_model()          the one way in; says what to do with an old YAML file
   ▼
language/evaluator.run()           walks the file's syntax tree (Python's ast; nothing is executed),
   │                               checks each word and argument, builds each piece with CadQuery
   ▼
language.build_document()          a Part for every named piece, an entry for every expect(),
   │                               plus the checks every export gets without asking
   ▼
TiaCADDocument (document.py)       parts, parameters, exports, checks, dependencies, sources
   │
   ├── testing/contracts.py        verify: measure the finished solids
   ├── language/describe.py        describe: a piece's sides and what each cutter removed, as text
   ├── validation/                 validate-geometry, section, render: warnings and printability
   ├── exporters/, document.py     3MF, STL, STEP
   └── visual/                     pictures
```

What holds the design together:

- **One way in.** Every command and script loads through `load_model()`.
- **Every named piece is a part.** So `-p NAME` works on any step of a model, not only on what it exports.
- **Mistakes are errors with a line number.** The evaluator checks names, arguments and their kinds against tables, and says what to write instead.
- **CadQuery is used directly.** There was a layer for swapping it out. Nothing but a mock for tests ever stood behind it, and the language never built
  through it, so it is gone (TCAD-85). A new kernel would mean a second version of every word, which is what `differential_language.py` is.
- **Measured on the exact shape.** Bounds come from `utils/geometry.exact_bounding_box`, never from a mesh.
- **A second kernel checks the first.** `testing/differential_language.py` builds every word again with manifold3d. It is a test, not a choice of engine.

## The language

| Document | Read it |
|---|---|
| [TIACAD_LANGUAGE_GOALS](TIACAD_LANGUAGE_GOALS.md) | Before changing the language: who it is for, the ranked goals, how a feature is judged |
| [TIACAD_LANGUAGE_SPEC](TIACAD_LANGUAGE_SPEC.md) | For the exact rules (sections 1-15) and the plan it was built by (20) |
| [TIACAD_LANGUAGE_V2](TIACAD_LANGUAGE_V2.md) | For why the words are as they are |

How it came about:

| Document | Holds |
|---|---|
| [LANGUAGE_SIMPLIFICATION_2026-12-07](LANGUAGE_SIMPLIFICATION_2026-12-07.md) | The review of the YAML format that led to the language, with measurements |
| [LANGUAGE_STRENGTH_RESEARCH_2026-12-10](LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md) | Outside evidence on CAD written by agents, and a stress test on eight parts |
| [LANGUAGE_MIGRATION](LANGUAGE_MIGRATION.md) | How each YAML model was moved over |
| `language_prototype/` | The prototypes the language was ported from; its tests still use `v2/negative/` |

## Beyond the language

- [CGA_V5_FUTURE_VISION](CGA_V5_FUTURE_VISION.md): an idea for an exact-geometry kernel. Research, not planned work.
- The YAML engine's design (spatial references, resolver, backends) is in the [archive](../archive/ARCHIVE_SUMMARY.md).
- Open work: [ROADMAP](../../ROADMAP.md) and `tt list`. Working on the code: [developer/README](../developer/README.md).
