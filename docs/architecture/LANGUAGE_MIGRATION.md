---
title: "TiaCAD language migration: census of the YAML models, converter design, acceptance and order (phase 5)"
type: architecture
beth_topics:
  - tiacad
  - tiacad-language
  - migration
  - converter
  - phase-5
beth_weight: 2.0
---

# Migrating the YAML models to the TiaCAD language (phase 5)

Phase 5 of [TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md) section 20.2: convert every YAML model,
then (phase 6) delete the YAML parser. Scott gave the go on 2026-12-08, after phase 3 put the sticker
tray into production ([sticker_tray_numbered.tiacad](../../examples/sticker_drawer/sticker_tray_numbered.tiacad)).
Task: TCAD-38 (`tt show TCAD-38`).

## Acceptance

A converted file is accepted when [scripts/compare_models.py](../../scripts/compare_models.py) passes:
every compared piece has zero symmetric-difference volume with the YAML build (1e-3 mm³) and the same
bounding box, and the file's contracts pass, including the default checks on exported pieces.
Volume and bbox alone are not enough: a feature moved 0.5 mm keeps both.

```bash
env -u PYTHONPATH .venv/bin/python scripts/compare_models.py old.yaml new.tiacad [--part NAME] [--set K=V]
```

Exceptions are the TCAD-37 models, which are geometrically wrong today and are fixed, not carried
over, and any model `tiacad describe` shows to be wrong (the pcb golden's screws were, TCAD-43).

## Census (2026-12-08)

149 YAML models: 59 in `examples/`, 36 `examples/validation/`, 24 `examples/trust/`, 11
`tiacad_core/stdlib/`, 7 `examples/components/`, 7 `examples/sticker_drawer/`, 5
`examples/thingiverse_rebuilds/`. (`examples/validation/*.tiacad` files are YAML too.)

| Bucket | Files | What it takes |
|---|---|---|
| Mechanical | 114 | parameters, primitives, booleans, translate/rotate, patterns, sketches, extrude/revolve/loft/sweep, fillet/chamfer, `expect:` |
| Imports | 5 | `imports:` becomes `use("file.tiacad", ...)` once the imported component is converted |
| Face references | 5 | `face_top`-style references become sides and `place(on=)`; review each |
| Hand | 25 | constraints, anchors, auto-references, `align_to_face`, named points |

Use counts: primitives box 189, cylinder 113, sphere 12, text 7, cone 5, polygon 5, torus 1.
Operations transform 156, boolean 89 (difference 50, union 36, intersection 3), pattern 25 (linear
17, circular 5, grid 3), revolve 15, finishing 11, extrude 10, text 6, hull 3, sweep 3, loft 2.
Sketch shapes polygon 13, text 8, rectangle 7, circle 7, path 2. 100 files use `${...}` expressions.

**Transforms.** On parts, 27 translates are the reference form (`translate: {to: ...}`) and 2 move
one axis. On operations, 26 are the reference form and 117 are vectors: 25 move one axis, 19 two, 73
three. Every rotate is about one axis (X 26, Y 2, Z 1, and 7 with no axis given).

### The hand bucket

20 of the 25 existed to show a YAML feature that the language replaces on purpose (constraints, anchors,
auto-references, `align_to_face`). **They are deleted** (Scott, 2026-12-22, TCAD-45); git history has them. The YAML engine
keeps its own tests for those features until phase 6. What replaced them: marks, `on=`, `touching` and `coaxial`, shown in
[examples/language/](../../examples/language/README.md). Real parts are rewritten by hand:
`simple_guitar_hanger`, `awesome_guitar_hanger`, `guitar_hanger_named_points` (TCAD-37),
`chamfered_bracket`, `v3_bracket_mount`, `v3_simple_box`.

## Converter design

`tiacad convert FILE.yaml` reads the YAML as data (not through the parser) and writes language
source that keeps every part and operation name, so `-p NAME`, contracts and `compare_models.py`
line up. Output must read like a hand-written model, because humans review it (goal 5); a literal
transliteration that passes the comparison is the floor, not the target.

| YAML | Language |
|---|---|
| `parameters:` `${expr}` | `name = expr` (same arithmetic; trig is degrees in both) |
| box `size: [x, y, z]`, `origin: center` | `box(width=x, depth=y, height=z)` (centred is the default) |
| box `origin: corner` | `box(..., left=0, front=0, bottom=0)` |
| box `origin: [a, b, c]` | `box(..., left=a, front=b, bottom=c)` (the corner) |
| cylinder `radius`, `length`, `axis` | `cylinder(length, r=, along=top/right/back)` |
| transform translate of a single primitive | folded into the primitive's position (`cx=`, `left=`, `start=`) |
| translate `{to: part.face_top}` | `place(p, on=part)` or `place(p, bottom=part.top)` |
| rotate X +a / Y +a / Z +a | `tilt(p, toward=front, by=a)` / `tilt(p, toward=right, by=a)` / `turn(p, toward=right, by=a)` (negative angle: the opposite word); `about=` from `origin` |
| boolean difference / union / intersection | `a - b - c` / `a + b` / `a & b` |
| pattern linear / circular / grid | `row` / `ring` / `copies(offsets=)` |
| finishing fillet / chamfer | `fillet` / `chamfer` with edge words |
| sketch + extrude / revolve / loft / sweep | profile on a plane or side, then the same word |
| `expect:` | `expect(final, volume=, bbox=, solids=, watertight=)`; `components` becomes `solids`; relations and `no_overlap` map one to one |
| `export: default_part`, colours, materials | `export(piece, color=, material=)` |

Mapping the face-word names: YAML `face_front` is +Y but the language's `front` is −Y, so a
converted `face_front` becomes `back`. The converter must map it, never copy the word.

### Status: version 0 (2026-12-08)

`tiacad_core/language/convert.py`, `tiacad convert FILE.yaml [-o OUT]`, and the batch report
`scripts/convert_corpus.py` (converts every model into `test_out/convert/`, accepts each with
`compare_models.py`, and counts what is not handled yet). Version 0 handles parameters, box /
cylinder / cone / sphere / torus with every origin mode and part translates folded in, vector
translates and X/Y/Z rotations on transform operations, booleans, `export` and the basic `expect`
keys; YAML names that are built-in words get `_piece` (listed in the file header). Anything else
raises `Unsupported` naming the construct. Tests: `tests/test_language/test_convert.py` builds both
sides of every mapping, including both rotation signs on an asymmetric part.

First report: **31 of the 140 buildable models accepted** (zero symmetric difference), none
mismatched, 9 negative models where the YAML itself fails. First blocker in the rest, by count
(a file stops at its first): `sketches` 24, operation types 23 (pattern 6, finishing 5, text 3,
hull 2, ...), `expect.tol` with a volume 14, `constraints` 8, `imports` 7, `references` 6,
reference-form translates about 11, text and polygon primitives, `colors`/`materials`.
Next, in order of files unblocked: sketches with extrude/revolve/loft/sweep, patterns and finishing,
reference translates (with the `face_front` = `back` mapping), imports, appearance.

**2026-12-22: 45 of 122 buildable models accepted, none mismatched** (`scripts/convert_corpus.py` for the current count). The
next blockers are the same: sketches, patterns, finishing, text and hull operations, then `constraints` and `imports`. The
comparison also caught the YAML engine's pointed cone being 0.005% too large, fixed there.

**2026-12-23: 91 of 122 accepted, none mismatched.** The converter now handles sketches with extrude, revolve, sweep and loft;
linear, circular and grid patterns; fillet, chamfer and shell; moves to a face; the polygon primitive; colours; and the relation
checks. Acceptance now includes the converted file's contracts, not only its solids. What is left, by hand or later:

| Left | Files | Why |
|---|---|---|
| `imports:` | 8 | Convert the components first, then `use()` |
| Text operations and primitives, text not centred | 9 | The language centres text; place each label by hand |
| `hull` | 3 | The two formats mesh round inputs at different tolerances, so solids cannot match exactly: compare by eye and volume |
| `references:` (named points), moves relative to a face's own frame | 4 | Hand bucket |
| `materials:`, an elliptical arc in a path | 2 | One file each |
| Same solids, but a default check fails: `text_simple`, `trust/linear_pattern` | 2 | Several solids: add `expect(p, solids=5)` |
| Wrong in the YAML: `lego_brick_2x1`, `lego_brick_3x1`, `validation/T3_lego_2x1` (sealed voids), `pipe_sweep` (no volume) | 4 | TCAD-37: replace, do not convert |

**2026-12-26: 73 of the 104 YAML models left that build are accepted, none mismatched.** The standard library is written in the language (11 files; `examples/components/` held copies of 7 and is deleted).
`use("std/hardware/m3_screw.tiacad")` reads it, and so do YAML models that import `tiacad://std/...`: the YAML importer accepts
language files, so a component can move before the models that use it. Every finished piece keeps its name and shape except the nuts,
whose bore stopped halfway through; the screws, the bolt and the bracket also gained one whole piece (`screw`, `bolt`, `bracket`).

**2026-12-27: 75 buildable YAML models are left, 48 of them accepted.** `examples/validation/` and `examples/sticker_drawer/` are in the language (21 and 2 files, every one the same solid as
before). The converter now carries across the comments that open a file, sit on a parameter or explain the expected numbers, and
writes a checked formula as the number it gives. `T3_lego_2x1` (sealed voids) is replaced by `examples/language/toy_brick.tiacad`;
the YAML sticker bin, divider, clip and fit checks were older copies of the models in `examples/language/` and are deleted.
`validation/negative*/` stays YAML: it tests the YAML engine and goes with it.

**2026-12-31: `examples/trust/` is in the language**, all 24 written by hand: the same solids (zero symmetric difference), except
`pcb_standoff_assembly`, whose screws went through solid plate and the very edge of the board. `examples/language/pcb_assembly`
had the same wrong corner positions; both are fixed. What the assembly tests used to check in Python is now `expect()` in the models.
Left: the 46 models at the top of `examples/` (20 convert as they are) and the 5 in `thingiverse_rebuilds/` (all convert).

**Same day: five real parts designed again**, because the YAML ones would not have worked as what they were called:
`awesome_guitar_hanger` is `guitar_hanger_braced`, `v3_bracket_mount` is `bolted_shelf_mount`, `multi_material_enclosure` is
`window_box`, `ellipsoid_egg` is `egg_cup`, and `hull_enclosure` is a hollow `hull_fairing`. `compare_models.py` does not apply to them.

**2027-01-01: 20 more deleted** (Scott): demos of YAML features, and the models that were built wrong (TCAD-37), with
`guitar_hanger_with_holes`, whose holes missed the plate. Git history has them. 21 are left at the top of `examples/`: 19 convert
as they are, and `error_demo` and `dag_test_cycle` are broken on purpose and go with the YAML engine.

**2027-01-01, later: `thingiverse_rebuilds/` is in the language.** Its five files are one, `duck_call_38359.tiacad`, the same solids, now with
checks worked out by hand. `curved_vase` was a solid block and is designed again as `examples/language/bud_vase.tiacad`. The other YAML
models at the top of `examples/` are deleted (Scott): each was a copy or near-copy of a language model, a demo with no part in it, or wrong
(`chamfered_bracket`: two holes stopped inside the plate and two missed it; `simple_guitar_hanger`: the plate lay flat). **Phase 5 is
done:** no YAML model is left but the ones broken on purpose. The engine and the converter are now tested on
[every_yaml_feature.yaml](../../tiacad_core/tests/fixtures/every_yaml_feature.yaml), one piece for each thing YAML builds.

### Decided: `volume_tol=` (Scott, 2026-12-22)

14 models set `tol: {volume: 0.01}`-style tolerances, tighter than the default 1%. `expect(p, volume=, volume_tol=)`
now says it, in mm³ as the YAML did and as `tol=` is in mm. The converter maps it (TCAD-54).

### Decision needed: multi-axis moves of a compound piece

Folding handles a translate of a single primitive. A translate of a compound piece along two or
three axes (some of the 92) has no short form today: `move()` takes one side word. Options:

1. **Chain `move()`** for the remainder: no new vocabulary, verbose where it occurs.
2. **`move(p, right=a, back=b, up=c)`**: side words with signed amounts, one call.
3. **Rewrite those placements relationally by hand** (`place(p, bottom=base.top)`): the most readable,
   and the most work.

Recommendation: build the converter with folding plus option 1, count what is left after folding,
and decide on option 2 with that number. A word added before a real count fails the feature test
in [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md).

## Code that reads YAML directly

These glob `*.yaml` or call the parser instead of `load_model` and move as files convert:
`scripts/generate_golden_steps.py`,
`scripts/validate_examples.py`, `tiacad_core/visual/trust_renderer.py`,
and the test gates `test_assembly_contracts`,
`test_geometry_validation`, `test_golden_step`, `test_negative_contracts`,
`test_negative_trust_scenarios`, `test_visual_regression`, `test_parser/test_known_keys`,
`test_parser/test_schema_validation` (the last two retire with the parser). Golden hashes and STEP
goldens are rekeyed to the new paths, not regenerated, unless TCAD-37 changes the geometry.


## Order

**Resumed Scott, 2026-12-12.** Migration was paused on 2026-12-10 behind an evaluation against build123d
([LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md](LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md) step D). Scott
dropped that gate: the language is adopted, and the evaluation (TCAD-48) will not run.

1. Converter for the mechanical bucket, accepted file by file with `compare_models.py`; start with
   `tiacad_core/stdlib/` and `examples/components/` so the imports bucket can follow, and convert
   the YAML files named `.tiacad` (mostly `examples/validation/`, 36 files) early: they are what a
   reader browsing for language examples finds first.
2. The imports and face-reference buckets.
3. The hand bucket: the feature demos are retired (TCAD-45); rewrite the real parts.
4. The YAML-reading code above, then the 35 test files with inline YAML.
5. Phase 6: delete `parser/`, the YAML branch of `load_model`, the schema; keep `tiacad convert` one release.
