# TiaCAD Roadmap

**Last updated:** 2026-12-21. This file holds the direction and the order of work. Individual tasks
live in [TASKS.md](TASKS.md) (`tt list`, `tt list --actionable`); what shipped is in
[CHANGELOG.md](CHANGELOG.md).

---

## Direction

TiaCAD's format is the **TiaCAD language**: named pieces joined with `+ - &`, placed by their sides,
checked by `expect()` in the same file. It is written for models an agent writes and a person
reviews ([TIACAD_LANGUAGE_GOALS.md](docs/architecture/TIACAD_LANGUAGE_GOALS.md)). The language is
adopted: it builds the production sticker trays and every new model. The YAML format is in
maintenance and will be removed once its models are converted.

Decided 2026-12-12 (Scott): no evaluation gate before migrating. A comparison with build123d was
prepared (`eval/silent_failure_bench/`) and will not be run.

The plan in full, with what each phase replaces:
[TIACAD_LANGUAGE_SPEC.md](docs/architecture/TIACAD_LANGUAGE_SPEC.md) section 20.

---

## Order of work

### 1. Convert the YAML models (spec phase 5)

[LANGUAGE_MIGRATION.md](docs/architecture/LANGUAGE_MIGRATION.md) holds the census, converter mapping,
acceptance rule and order. In short:

- **Converter** for the mechanical majority (TCAD-44), each file accepted by
  `scripts/compare_models.py` at zero symmetric-difference volume. Early targets: `std/` and
  `examples/components/` (so imports can follow), and `examples/validation/`, whose `.tiacad` files
  are still YAML.
- **Retire, don't convert, the YAML feature demos** (constraints, auto-references, anchors,
  `align_to_face`; TCAD-45, Scott's call).
- **Fix the two examples that are wrong but pass** (TCAD-37) by hand, not by conversion.
- **Decide `volume_tol=`** for the models with tight volume tolerances (TCAD-54, Scott's call).

### 2. Remove YAML (phase 6)

Delete `tiacad_core/parser/`, the YAML branch of `load_model`, the schema and the YAML-only parts of
`dag/`. Keep `tiacad convert` for one release.

### 3. Language documentation (phase 7)

Done 2026-12-21 (TCAD-52): [LANGUAGE_REFERENCE.md](docs/user/LANGUAGE_REFERENCE.md) is generated from the
code and is also `tiacad help`; the tutorial, glossary and examples index are written for the language.
YAML_REFERENCE goes when YAML does.

### Alongside

- Language tooling still open from phase 2: debug bundles and the differential tester for language
  files (TCAD-50).
- Language gaps from the stress test, each added when a real model needs it (TCAD-53).
- Incremental build on the language's name graph: `watch`, `debug`, a build cache (TCAD-51, future).
- Printing: the numbered sticker trays (TCAD-17) and the spool holder (TCAD-55).

---

## Shipped

| When | What |
|---|---|
| Dec 2026 | The TiaCAD language: front end, one loading seam for both formats, production sticker tray, `where()` edge selection, feature checks (`holes_in`, `cylinders_in`), `describe`, `convert` (spec phases 0-3) |
| Jul 2026 | YAML constraint solver (flush, offset, coaxial, tangent). The language replaces it with `place()`; its demos are slated for retirement |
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
