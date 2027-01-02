---
title: "TiaCAD language review: what makes models hard to write and read, and how to simplify"
type: analysis
beth_topics:
  - tiacad
  - tiacad-language
  - dsl-design
  - build-list
  - placement
  - simplification
---

# TiaCAD language review: problems and simplification ideas

Written 2026-12-07 (session immortal-gargoyle-1207). Proposals only; nothing here is built.
Evidence comes from three sources: [YAML_REFERENCE.md](../archive/YAML_REFERENCE.md) read in full, the
key tables in `tiacad_core/parser/known_keys.py` (what the builders actually accept), and a scan of
all 104 parseable `examples/**/*.yaml` files. The worked case is
`examples/sticker_drawer/sticker_tray_rim.yaml` (207 lines). This builds on
[MENTAL_MODELS_AND_LANGUAGE.md](../archive/MENTAL_MODELS_AND_LANGUAGE.md), which covers naming. This note covers
structure and placement, where the measured cost is.

> **Update, same day: back-compatibility is not required** (Scott). That changes the
> recommendation. The non-breaking YAML additions in "Proposals" below (S1-S5) are superseded by
> [a new language](#recommendation-a-small-text-language-of-named-pieces), measured and prototyped in
> the last sections. The problem analysis (P1-P5) still stands and is the reason for it.

## Summary

Three problems account for most of the length and most of the mistakes:

1. **Every intermediate result needs a name.** About half of all operation results in the examples
   (140 of 275) are referenced exactly once. They exist only to feed the next step (`hollow`,
   `with_ramp`, `cut_tray`, `with_rim`). Order is spread across many blocks, which is how the
   rim-tray rewrite nearly subtracted the cavity after adding the rim (TCAD-30).
2. **Placement is coordinate arithmetic.** A box is `size` plus a min-corner `origin`, so every
   cutter restates the wall maths twice (`size: [tray_w - 2*wall, ...]`, `origin: [wall, ...]`).
   82 of the 126 transform operations are a whole named block that does nothing but one literal
   `translate`. Anchors are used in only 11 files.
3. **Expressions are noisy.** There are 736 quoted `'${...}'` templates in the examples. Quotes are
   required inside `[ ]`, so nearly every coordinate carries 5 characters of syntax.

There is also a long tail of duplicated forms (two dimension layouts, two names for one section,
three ways to position a part, two 2D pattern forms, three kinds of text). Each is small, but
together they mean a reader must learn several spellings for one idea.

## Measured usage (examples/, 2026-12-07)

| Measure | Count |
|---|---|
| Example files parsed | 104 (8,668 lines) |
| Quoted `'${` templates | 736 |
| Transform operations | 126 (the most common operation type) |
| ...of which a single literal `translate` | 82 |
| Boolean operations (difference / union / intersection) | 41 / 32 / 2 |
| Operation results referenced exactly once | 140 of 275 (approximate, by name count) |
| Files that use anchors (`to:`/`from:` a face, or `around:`) | 11 |
| Cylinders with dimensions in `parameters:` / at top level | 38 / 38 |
| Spheres, the same | 5 / 6 |
| `references:` / `anchors:` sections | 6 / 1 |

## Problems in detail

### P1. Chains of single-use names (structure)

A part that a person thinks of as one recipe ("box, hollow it, add a ramp, cut two notches, add a
shelf and rim, cut the number") becomes 8 named operations, each 4-6 lines. The reader rebuilds the
order by following `base:`/`inputs:` names upward. Nothing shows that a later subtract removes an
earlier add. Data points: sticker_bin, sticker_tray and the rim tray (TCAD-DSL-3 notes 1-4), and
TCAD-30.

Union and difference also use different keys (`inputs` vs `base` + `subtract`), so changing one to
the other means restructuring the block.

### P2. Placement by arithmetic (geometry)

- A box is described by size and min corner. The natural description of a cutter or a wall-hugging
  part is its two corners: "from the inside of the left wall to the inside of the right wall".
  Today that is written as a width (`tray_w - 2 * wall`) plus a start (`wall`), and the two must agree.
- `origin: [x, y, z]` means a different point per primitive: min corner for a box, bottom centre for
  a cylinder, cone or polygon, centre for a sphere or torus. The default is `center`, except polygon
  (`base`).
- There are three ways to move a part: `origin:`, part-level `translate:`/`rotate:`/`transforms:`,
  and a `type: transform` operation. 82 operations use the heaviest form for the simplest job.
- Anchors reach only the outside faces of a primitive's bounding box. They can't name an inner face
  of a built part (the cavity wall) or a cutout edge, which is where small features attach (TCAD-11).
- Directions have four vocabularies: `X/Y/Z`, CadQuery selectors (`>Y`), face names (`face_front`
  = +Y, the opposite of most CAD tools and of the sticker trays' own front), and plane names whose
  extrude side differs (`XZ` goes -Y; TCAD-35).
- Unions need a 0.2 mm overlap fudge (`wall - 0.2`, `rim_lip + 0.2`) that clutters coordinates
  (TCAD-32).

### P3. Expression syntax

`${...}` must be quoted inside flow lists, and the YAML error never mentions templates. Quoting is
needed on almost every coordinate. The reference's own bottle example
(`- [${bottle_radius}, 0]`) breaks this rule; that line fails to parse (checked with PyYAML).

### P4. Duplicated or inconsistent forms

| Area | Forms today | Suggested single form |
|---|---|---|
| Primitive dimensions | top level (box) or `parameters:` (round primitives, which then ignore top-level keys) | top level only; `parameters:` accepted with a deprecation warning (TCAD-34) |
| Anchor section | `references:` and `anchors:` | `anchors:` |
| Operation kind | `type: boolean` + `operation: union`; `type: finishing` + `finish: fillet`; `type: pattern` + `pattern: linear`; but `type: mirror`, `type: extrude` | one level: `type: union`, `type: fillet`, `type: linear_pattern` (old form kept as an alias) |
| 2D arrays | `pattern: linear` with `count: [3, 4]` or `pattern: grid` with `count_x`/`count_y` | one of them |
| Edge choice | `direction: Z` and `parallel_to: Z` (same meaning) | one |
| Text | a `text` primitive, a `text` sketch shape and a `type: text` operation | sketch shape + extrude (the path the number inlay uses) |
| Rotation centre | `origin:` "REQUIRED", but `around:` replaces it, and `current`/`initial` exist | say "origin or around" |
| Sketch-only model | `parts:` still required, so a `_placeholder` part | make `parts:` optional when operations exist |
| Sketch rectangle vs box | `width`/`height`/`center` vs `size`/`origin` | allow `size` and corners on rectangles too |
| Contracts | the reference example computes `volume: '${w * d * h}'` from the model's own formulas | literal numbers, as the project rule says (TCAD-12 note 3) |
| Metadata | `phase`, `composition: reference-based` (documentation only) | drop from the reference |

### P5. Reference document problems

Found while reading YAML_REFERENCE.md; each is a documentation fix, not a language change:

- The bottle example uses unquoted `${}` in flow lists and does not parse.
- Section numbers run 1, 3, 4, 2, and the table of contents has two items numbered 4. Mirror is
  filed under Booleans.
- Examples 2 and 3 put cylinder `radius`/`length` at top level, while the Cylinder section uses
  `parameters:`. Both work, which is P4's first row.
- `hull`, `sweep`, `loft`, `text` and `gusset` operations exist (`known_keys.py`) but the reference
  only mentions them and points at builder source code.
- The contracts example teaches computing the contract from parameters.

## Proposals, ranked by value for cost

All of S1-S4 are additions that desugar to what exists now, so they are not breaking. Existing
models keep working.

### S1. Ordered build list on a part (TCAD-DSL-3, removes TCAD-30's trap by making order visible)

```yaml
parts:
  tray:
    build:
      - add: {box: {from: [0, 0, 0], to: [tray_w, tray_l, tray_h]}}
      - cut: {box: {from: [wall, wall, floor], to: [tray_w - wall, tray_l - wall, tray_h]}}
      - add: {extrude: ramp_profile, distance: tray_w}
      - cut: finger_cut          # a named part or step, or an inline shape
```

Each step is `add`, `cut` or `keep` (intersection), taking an inline primitive, an inline extrude
or revolve, a name, or a list. The parser turns it into the same boolean chain as now, with
generated intermediate names (`tray#2`) for error messages and `--part tray#2` debugging. Steps may
carry `as: name` so a cutter can be reused, and `mirror:`/`pattern:` modifiers so a pair of ribs is
one line. Order is the list order, so "add the rim, then cut the notches through it" is read top to
bottom. The TCAD-30 warning is still worth adding, because it is cheap once steps are in one list.

Cost: parser-level desugaring plus error-message mapping. Estimated 1-2 days with tests.

### S2. Boxes by corners: `from:` / `to:` (TCAD-11, the cheap half)

`box: {from: [x0, y0, z0], to: [x1, y1, z1]}` beside `size` + `origin`. Most cutters and inner
features in the sticker models are described by their faces, not their size. This removes most of
the double arithmetic without a new anchor system. Rectangles in sketches get the same form.
Cost: small; one branch in the box builder and the rectangle shape.

The larger half of TCAD-11 (anchors on built parts, "inset from", "centre on") is still open. S2
should come first; then check whether what remains justifies new anchor syntax.

### S3. Bare expressions in numeric fields (replaces TCAD-33's preprocessor idea)

In a field that takes a number, evaluate a string as an expression over parameters:
`size: [tray_w, tray_l - 2 * wall, 10]` with no `${}` and no quotes. Plain YAML parses
`tray_l - 2 * wall` inside `[ ]` as a string already, so no text preprocessing is needed. Only
numeric slots evaluate; `text:`, `font:` and names keep needing `${}` for substitution. An unknown
name is an error naming the field and the closest parameter. `${...}` keeps working.
Edge cases to test: a value starting with `-` (`-wall`), names that look like units (`in`),
and `{` inside a value.

### S4. Lint: fold a lone translate into the part

A transform operation that holds one literal `translate`, whose input is a primitive used nowhere
else, can be written as the part's `origin:` or `translate:`. A `tiacad check` hint, plus a
migration script, removes most of the 82 cases. No language change.

### S5. Consolidate the duplicates (P4)

Choose one form per row of the P4 table. Keep the old form as an alias that warns, document only the
new form, and provide `scripts/migrations/` tools as was done for `size:`. Do these one at a time,
lowest risk first: dimensions layout (TCAD-34), `anchors:`, flat operation types, edge selector
names, patterns, text.

### S6. One direction vocabulary (longer term, TCAD-35)

Use signed axes everywhere a direction is named: `face: +Y`, `toward: -Y`, `open: [+Z]`. Keep
`face_top`/`face_front` working, but document `+Y` as the meaning. This removes the "front means
+Y" warning and the XZ surprise in one rule.

### S7. Container idiom (TCAD-31)

With S1 and S2, a tray is two lines (`add` the box, `cut` the inside by corners), so a dedicated
container primitive may not be needed. Re-check after S1 and S2.

## The rim tray in the proposed syntax

Written by hand to test S1-S3; it does not run today. Parameters and the four sketches are
unchanged except that templates lose their `${}` and quotes. It assumes TCAD-32 finds that touching
solids fuse, so the 0.2 mm overlaps are gone.

```yaml
parts:
  rim:                             # the stiffening ring, built on its own
    build:
      - add: {box: {from: [wall, wall, rim_z], to: [tray_w - wall, tray_l - wall, tray_h]}}
      - cut: {box: {from: [wall + rim_lip, wall + rim_lip, tray_h - rim_flat],
                    to:   [tray_w - wall - rim_lip, tray_l - wall - rim_lip, tray_h]}}
      - cut: {extrude: rim_opening, distance: rim_lip, taper: 45}

  number_inlay:                    # second colour, exported with -p number_inlay
    extrude: number_profile
    distance: inlay

  sticker_tray:
    build:
      - add: {box: {from: [0, 0, 0], to: [tray_w, tray_l, tray_h]}}
      - cut: {box: {from: [wall, wall, floor], to: [tray_w - wall, tray_l - wall, tray_h]}}
      - add: {extrude: ramp_profile, distance: tray_w}
      - add: {extrude: shelf_profile, distance: shelf_w}
      - add: rim
      - add: {box: {from: [cut_x0 - rib_w, wall, floor], to: [cut_x0, wall + rim_lip, tray_h]},
              mirror: {plane: YZ, at: tray_w / 2}}          # front ribs, both sides
      - add: {box: {from: [cut_x0 - rib_w, tray_l - wall - rim_lip, back_sill - 1],
                    to:   [cut_x0, tray_l - wall, tray_h]},
              mirror: {plane: YZ, at: tray_w / 2}}          # back ribs
      # Cut the finger notches last, so they go through the wall, rim and ribs at once.
      - cut: {box: {from: [cut_x0, -1, tab_floor], to: [cut_x0 + tab_w, wall + rim_lip + 1, tray_h + 1]}}
      - cut: {box: {from: [cut_x0, tray_l - wall - rim_lip - 1, back_sill], to: [cut_x0 + tab_w, tray_l + 1, tray_h + 1]}}
      - cut: number_inlay
```

What changed, compared with the 207-line file:

- 8 parts and 12 operations become 3 parts. The intermediate names `hollow`, `with_ramp`, `cut_tray`,
  `rim_band`, `rim_top_opening`, `rim_slope_opening`, `rim_ring`, `rib_front_left`, `rib_front`,
  `rib_back_left`, `rib_back` and `with_rim` disappear.
- Moving the notch cuts after the rim removes the need to cut `finger_cut` and `back_cut` out of the
  rim separately. In today's syntax that reordering is possible too, but it means rewiring four
  named operations; here it is moving two lines.
- Each box is read as "from this face to that face". `slot_l` is used only in the sketches.
- The geometry section (parts plus operations) shrinks from about 115 lines to about 35. With the
  parameters and sketches the whole file would be roughly 125 lines, about 40% shorter, and most
  remaining lines lose their quotes. This is an estimate from the draft, not a measured build.

Things the draft exposed that need a decision before building:

- Inline extrude inside a step needs the extrude keys (`distance`, `taper`, `reverse`) beside
  `extrude:`. Nest them instead, or allow them flat as written?
- A part with only `extrude:` (number_inlay) is a new shorthand for "a part made from a sketch". It
  also removes the `_placeholder` workaround.
- Shelf versus finger notch: the shelf ends exactly at `cut_x0`, where the notch starts, so moving the
  cut later does not trim it. A build of the real file must confirm the volume is unchanged
  (69,566.70 mm³ at `tray_l=45.3` is the known reference).

## Suggested order of work

1. Fix the reference document problems (P5). An hour; no code.
2. S3 bare expressions and S2 corner boxes. Small, independent, and they shorten every model.
3. S1 build list, starting by re-expressing the rim tray, sticker_tray and sticker_bin and comparing
   volumes with the current files. Add the TCAD-30 warning in the same change.
4. S4 lint and migration for lone translates.
5. S5 consolidation, one row at a time, each with a migration script and a CHANGELOG entry.
6. Re-evaluate TCAD-11 (anchors on built parts) and TCAD-31 (container) with S1 and S2 in hand.

## Related

- Tasks: TCAD-DSL-3 (build list), TCAD-11 (placement), TCAD-30 (order trap), TCAD-31 (container),
  TCAD-32 (fuse overlap), TCAD-33 (unquoted templates), TCAD-34 (dimension layout), TCAD-35 (XZ
  direction), TCAD-12 (surface contracts). `tt show <ID>` in the repo.
- [MENTAL_MODELS_AND_LANGUAGE.md](../archive/MENTAL_MODELS_AND_LANGUAGE.md): naming and metaphor (part vs shape,
  anchors).
- [KNOWN_LIMITATIONS.md](../../KNOWN_LIMITATIONS.md) #23: the silent-ignore fixes that prompted this
  review.
- [MODEL_VALIDATION.md](../developer/MODEL_VALIDATION.md): how to check a re-expressed model.

## What makes a modeling language clear: criteria

Taken from TiaCAD's own failures (KNOWN_LIMITATIONS #23, TCAD-30, TCAD-12, the problems above) and
from how other code-CAD tools evolved:

1. **One name, one thing.** A piece is named once and never changes meaning. You can point at any
   name and build or view it alone.
2. **Joins read like the description.** "Shell minus cavity plus ramp" is written
   `shell - cavity + ramp`, left to right, so order is visible on one line.
3. **Place things by what they touch, not by restated arithmetic.** A cutter goes "from the inside
   of the wall to just past the outside"; geometry already built can be asked where it is.
4. **One way to say each thing.**
5. **Nothing is silently misread.** Every name, function and keyword is checked, and an error gives
   the line and the closest valid spelling. TiaCAD spent a session removing silent ignores; the
   new syntax must not bring back a new kind.
6. **Easy for both people and agents to write.** Most TiaCAD models are written by Claude sessions,
   so a familiar surface matters.

Prior art points the same way:
- **build123d** offers a stateless "algebra mode" beside its builder mode: geometry is values,
  combined with `+`/`-`/`&`, placed with `Pos(...) * shape` ([algebra mode](https://build123d.readthedocs.io/en/latest/key_concepts_algebra.html)).
- **OpenSCAD** builds a CSG tree but cannot query geometry: expressions run before geometry exists,
  so you can't ask a built object for its bounding box. Users have asked for years, and a metrics PR
  is still unmerged ([mailing list](https://lists.openscad.org/empathy/thread/JHXM4N2Q5IYRK647SPMU3MTVEE5VSBEN)).
  That is exactly TiaCAD's placement problem (P2).
- **Zoo's KCL** chose a dedicated, deliberately non-general language over Python or a data format,
  for mechanical engineers ([introducing KCL](https://docs.zoo.dev/research/introducing-kcl)). One cost
  its authors note is that a new language has little training data for AI. A Python-shaped subset
  avoids that cost.

## Experiment: the same models in both syntaxes

Three real models were written in (A) YAML with join strings and (C) a small text language: the rim
tray (box-heavy CSG with profiles, mirror and text), the sticker bin (pattern) and the bolt-circle
plate (cylinders, circular copies). Files: [language_prototype/](language_prototype/). Sizes have
comments removed; the current files have metadata and contracts removed.

| Model | Form | Tokens | Quote / `${}` characters | Parses |
|---|---|---|---|---|
| Rim tray | current | 963 | 251 | yes |
| | A, YAML | 621 | 0 | **no**: an inline `mirror` inside a join is a YAML error |
| | C, text | 581 | 0 | yes |
| Sticker bin | current | 298 | 75 | yes |
| | A | 235 | 0 | yes |
| | C | 221 | 0 | yes |
| Bolt plate | current | 214 | 27 | yes |
| | A | 138 | 0 | yes |
| | C | 125 | 0 | yes |

**C compiles to the same geometry.** `proto_c.py` (about 200 lines) parses C with Python's `ast`
module (nothing is executed) and builds CadQuery solids. All three models match today's files
exactly, each as one valid solid:

| Model | Current volume (mm³) | C prototype |
|---|---|---|
| Rim tray | 72,730.318 | 72,730.318, bbox [78.5, 46.5, 50.8] |
| Sticker bin | 80,107.904 | 80,107.904 |
| Bolt plate | 168,354.116 | 168,354.116 |

The C rim tray has no 0.2 mm overlap fudges, and its touching pieces fused into one solid. That is
one data point for TCAD-32.

**Errors.** The prototype already reports, with line numbers:
`unknown name 'cavty'; did you mean 'cavity'?`, `copies() has no 'stepp'; did you mean 'step'?`,
`cannot mix a piece and a number`, `'a' is already defined (line 1)`,
`For is not part of the language`.

**YAML silently changes meaning in form A** (PyYAML, checked):

| Written | YAML reads |
|---|---|
| `t: &a b` (intersection first) | `{'t': 'b'}`: `&a` became an anchor and vanished |
| `on: shell - x` (a piece named `on`) | key `True` |
| `no: 3` (a parameter) | key `False` |
| `ribs: rib + {mirror: rib, x: 3}` | parse error |
| `t: a - b: c` | parse error |

Form A is two languages in one file: YAML structure, with an expression language inside strings.
Joins can only hold names, so every inline call needs its own piece, and YAML's own syntax rules
apply around and inside the expressions.

**Traps in form C**, all fixable in the front end:
- Python keywords can't be names or keywords: `from=` is a syntax error, so boxes use `min=`/`max=`
  (arguably clearer). Reserved names such as `in`, `for` and `lambda` need a friendly error.
- Unit suffixes (`2.91in`) are not Python tokens. Rewrite `<number><unit>` before parsing, keeping
  columns, or write `2.91 * inch`.
- Raw `SyntaxError` text must be wrapped in TiaCAD's own message.
- It looks like Python, so people will try loops and functions. Reject them with a clear message
  (the prototype does), and add constructs only when a model needs them.

## Recommendation: a small text language of named pieces

The full draft is [TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md); this section is the summary that led to it.

Choose **C**. It meets every criterion above. It was shorter in every test, needed no quoting, and
already gives better errors than the current parser. It also has none of YAML's silent misreads.
Python's parser gives line and column for free, and the shape is one agents already write well.
Form A would only be better if TiaCAD files had to stay YAML data for another tool to generate or
read; nothing in the repo needs that today.

TiaCAD's distinct value over just using build123d in Python is that a model is a **restricted,
checkable, deterministic file with its contracts inside**. C keeps that: nothing is executed, every
call is from a fixed table, and the table is also the documentation source.

### The core of the language

```python
W = 78.5                     # top-level numbers are parameters (--set W=80)
cavity = box(min=[wall, wall, floor], max=[W - wall, L - wall, H])
ribs   = rib + mirror(rib, x=W / 2)            # mirror returns the reflection only
notch  = box(min=[cut_x0, -1, tab_floor], max=[cut_x0 + tab_w, cavity.y0 + rim_lip + 1, H + 1])
tray   = shell - cavity + ramp + rim + ribs - notch
expect(tray, bbox=[78.5, 46.5, 50.8], solids=1)
export(tray, color="blue")
```

- A piece is an immutable value: a primitive, `extrude`/`revolve`/`sweep`/`loft` of a profile,
  `copies`, `mirror`, `move`/`rotate`, an imported piece, or a join. `+` union, `-` subtract,
  `&` intersect.
- Names are defined before use and only once, so file order is build order.
- Any piece answers `.x0 .x1 .y0 .y1 .z0 .z1 .w .l .h` (and centres). This replaces most anchors.
- Directions are signed axes (`+Y`); one rule for faces, extrude sides and selectors.
- `expect(...)` sits beside the piece it checks, with literal numbers.
- Reuse: `body = use("tray_body.tcad", wall=1.0)` returns that file's pieces (`body.tray`).

### Plan

*Superseded by the phased plan in [TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md) section 20,
which adds a loading seam so both formats coexist, converts the production tray model first, and
covers the incremental build. Open questions 1 and 3 below are answered there by points, marks and
`may_overlap`. Kept as the original reasoning.*

1. Write the language reference first, from the function table; test it by writing six or more
   varied examples by hand: the three above, an assembly, a revolve and a sweep.
2. Build the front end into the existing `Part`/registry, exporters, contracts and CLI. These stay;
   the YAML parser and its builders are replaced.
3. Write a converter from YAML, checked by volume and bbox per example, so the goldens hold. Convert
   all 151 model files, then delete the YAML parser.
4. Rewrite the user docs (YAML_REFERENCE becomes the new reference; TUTORIAL, EXAMPLES_GUIDE,
   GLOSSARY) and the 35 test files that hold inline YAML.

Decisions to make during step 1: the file extension (`.tiacad` is already used by
`examples/validation/`), the default rotation centre, and whether to allow a simple `for` for
copies.

## Hard cases: rotation, assemblies, revolve, edge rounding, components

The first three test models were mostly boxes. Three more were picked to stress what they didn't:
`duck_call_insert.yaml` (revolve, a revolved bore, a groove pattern, fillet and chamfer whose order
matters), `guitar_hanger_named_points.yaml` (rotation about a point, named reference points) and
`pcb_standoff_assembly.yaml` (stdlib components, a multi-part assembly). The prototype gained
`revolve`, `fillet`, `chamfer`, `rotate`, `move`, `place`, `copies(at=...)`, `use()` for components,
`expect(...)` and an assembly check.

| Model | Tokens now -> C | Result |
|---|---|---|
| Duck call | 533 -> 322 | volume 7,471.65 exact, bbox [22, 22, 55], `expect` passes |
| Guitar hanger | 459 -> 222 | plate volume 74,681.914 exact; arm bounds match to 0.01 mm |
| PCB assembly | 541 -> 216 (plus 6-line components) | rebuilt correctly (see below) |

### Two shipped examples are geometrically wrong, and their contracts pass

Found while translating; confirmed by building the current YAML:

- **pcb_standoff_assembly.yaml:** the header says the plate is flat with Z as thickness, but
  `size: [100, 5, 80]` stands it upright (y -2.5..2.5, z -40..40), and the PCB too. The standoffs
  float beside it. The contract checks one standoff only.
- **guitar_hanger_named_points.yaml:** the beam is centred at the origin inside the plate, and the
  arms are placed off the beam but float. Only the plate is exported and checked.

Both have the same cause: absolute coordinates, restated in comments that drifted from the code,
and assemblies whose parts are never checked against each other. In C the PCB is written by
relation, so it is right by construction:

```python
standoff = use("m3_standoff.tcad", height=10).standoff
plate = box(size=[plate_w, plate_l, plate_t])
standoffs = copies(place(standoff, cx=0, cy=0, z0=plate.z1), at=corners)   # on the plate
pcb = place(box(size=[pcb_w, pcb_l, pcb_t]), cx=0, cy=0, z0=standoffs.z1)  # on the standoffs
export(plate, standoffs, pcb)
```

It builds as plate z -2.5..2.5, standoffs 2.5..12.5, PCB 12.5..14.5. With several pieces,
`export` checks that every piece touches another and that none overlap. On the faithful guitar
translation it reports, with no extra code: `'plate_with_holes' and 'beam' overlap by 7500.0 mm3`
(the whole beam) and `'plate_with_holes' and 'arms' overlap by 1181.6 mm3`.

### What the hard cases validated

- **`place()` uses the same names to write bounds that `.x0`/`.cz` use to read them**:
  `place(pcb, cx=0, z0=standoffs.z1)` reads "centre it, bottom on the standoff tops". This
  replaced the PCB's hand-computed Z table and the hanger's six named reference points.
- **Components as values**: one `use()` plus `copies(at=corners)` replaced 8 imports and 8
  transform operations. Parameter overrides are keyword arguments; an unknown one is an error.
- **Signed axes select edges**: `fillet(outside, r=1.5, edges=+Z)` and `chamfer(..., edges=-Z)`
  covered the duck call. The ordering lesson (round the mouth before boring) is now one comment on
  one line instead of a long comment block on a named operation.
- **Rotation about an explicit point** (`rotate(arm, x=10, about=[...])`) expressed the hanger's
  arms; default rotation centre is the piece's own centre.
- **Names that are bound once** kept every model readable as a top-to-bottom build.

### Open questions the hard cases raised

1. **Points.** The hanger wanted `attach[0]`. Either allow indexing, or add a point value with
   `.x/.y/.z` (pieces already give `.center`). A point type is clearer.
2. **Edge selection beyond the extremes.** Signed axes cover "edges at the top/bottom". Holes,
   "edges parallel to Z" and "edges near this point" (TCAD-FIN-1) need a small selector set, such as
   `edges=parallel(Z)` or `edges=near(p, r)`. Design it from the fillet and chamfer examples.
3. **Assembly overlap rules.** A screw through a plate without a hole is a real overlap and should
   be flagged. A press fit or a deliberate overlap needs a way to say so (`allow_overlap=[a, b]`).
4. **Long expressions.** `a - \` needs a backslash or parentheses to continue a line. Parentheses
   are the documented form.
