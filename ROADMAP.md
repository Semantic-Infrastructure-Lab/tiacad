# TiaCAD Roadmap

**Last updated:** 2027-01-01. This file holds the direction and the order of work. Individual tasks
live in [TASKS.md](TASKS.md) (`tt list`, `tt list --actionable`); what shipped is in
[CHANGELOG.md](CHANGELOG.md).

---

## Direction

TiaCAD's format is the **TiaCAD language**: named pieces joined with `+ - &`, placed by their sides,
checked by `expect()` in the same file. It is written for models an agent writes and a person
reviews ([TIACAD_LANGUAGE_GOALS.md](docs/architecture/TIACAD_LANGUAGE_GOALS.md)). The language is
adopted: it builds the production sticker trays and every new model. The YAML format it
replaced is gone.

Decided 2026-12-12 (Scott): no evaluation gate before migrating. A comparison with build123d was
prepared (`eval/silent_failure_bench/`) and will not be run.

The plan in full, with what each phase replaces:
[TIACAD_LANGUAGE_SPEC.md](docs/architecture/TIACAD_LANGUAGE_SPEC.md) section 20.

---

## Order of work

### 1. After 4.0.0

The YAML format was removed on 2027-01-01 (TCAD-38): its models are converted ([LANGUAGE_MIGRATION.md](docs/architecture/LANGUAGE_MIGRATION.md)
has the record), and so are the docs. This breaks anyone with YAML models, so it is
version 4.0.0. `tiacad convert` stays for the 4.0 releases and is deleted in 4.1.0 (TCAD-83), with its tests and the `simpleeval` dependency.

### Alongside

- Language gaps from the stress test, each added when a real model needs it (TCAD-53).
- Incremental build on the language's name graph: `watch`, `debug`, a build cache (TCAD-51, future).
- Printing: the numbered sticker trays (TCAD-17) and the spool holder (TCAD-55).

---

## Shipped

| When | What |
|---|---|
| Jan 2027 | 4.0.0: the language is the only format; the YAML engine is removed |
| Dec 2026 | The TiaCAD language: front end, one loading seam for both formats, production sticker tray, `where()` edge selection, feature checks (`holes_in`, `cylinders_in`), `describe`, `convert` (spec phases 0-3) |
| Jul 2026 | YAML constraint solver (flush, offset, coaxial, tangent). Removed in 4.0.0; the language uses `place()` |
| Q2-Q3 2026 | Validation confidence ladder (Tiers 0-5): contracts, determinism goldens, differential and visual tests ([VALIDATION_STRENGTHENING.md](docs/developer/VALIDATION_STRENGTHENING.md)) |
| Q1 2026 | Component imports (local, `std/`, GitHub), hardware stdlib, dependency graph with incremental rebuild and `watch`, `polygon` |
| Nov 2025 | v3: unified spatial references and auto-references in the YAML format |

Details: [CHANGELOG.md](CHANGELOG.md).

---

## Not planned

- **Several CAD kernels** (FreeCAD, build123d, ...): triples the testing; CadQuery/OpenCascade works.
- **Animation or motion**: a different problem.
- **Loops, functions and a constraint solver in the language**: left out on purpose (spec section 15);
  `row()`, `ring()`, `copies()`, `use()` and `place()` cover today's models.

## Long-term ideas

Kept for reference, pursued only with a clear need: a browser preview/editor, manufacturing outputs
(DXF, CAM), and an exact-geometry kernel based on conformal geometric algebra
([CGA_V5_FUTURE_VISION.md](docs/architecture/CGA_V5_FUTURE_VISION.md)).
