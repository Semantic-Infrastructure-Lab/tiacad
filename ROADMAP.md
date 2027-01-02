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

### Next release: 4.1.0

Delete `tiacad convert`, with its tests and the `simpleeval` dependency (TCAD-83). It is the last of the YAML format, which 4.0.0
removed; it stays through the 4.0 releases so that people can rewrite their models. How ours were moved over:
[LANGUAGE_MIGRATION.md](docs/architecture/LANGUAGE_MIGRATION.md).

### Alongside

Nothing here has a date. Most of it waits for a real model or a print.

- Language gaps from the stress test, each added when a real model needs it (TCAD-53).
- Incremental build on the language's name graph: `watch`, `debug`, a build cache (TCAD-51, future).
- Printing: the numbered sticker trays (TCAD-17), the drawer spacers (TCAD-58) and the spool holder (TCAD-55).
- Reading dimensions off someone else's STL (TCAD-63).

---

## Shipped

| When | What |
|---|---|
| Jan 2027 | 4.0.1: 3MF files are closed solids; the unused geometry backend and second renderer are gone |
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
