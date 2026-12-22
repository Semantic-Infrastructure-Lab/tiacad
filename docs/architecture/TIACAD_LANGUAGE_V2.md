---
title: "TiaCAD language version 2: a vocabulary of sides, relations and words (accepted, implemented)"
type: architecture
beth_topics:
  - tiacad
  - tiacad-language
  - language-v2
  - dsl-design
  - placement
  - agent-ergonomics
beth_weight: 2.0
---

# TiaCAD language version 2: the vocabulary

**Status: accepted by Scott and implemented, 2026-12-07.** All seven decisions in section 10 were
taken as recommended. The vocabulary is built into `tiacad_core/language/` (TCAD-40), and
[TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md) sections 5 to 10 and 13 now state it as the
reference. This page stays as the reasoning: why each word is the way it is, the measurements, and
what writing the models showed. It changed the words of the language, not its machinery:
statements, `+ - &`, names defined once, `use()`, marks, `expect(...)` and the loading seam stay. It
is judged against [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md).

**Evidence.** 21 models, most of them now in [examples/language/](../../examples/language/README.md) under fuller names: 14 rewritten from
the version 1 prototypes, 3 written later by a second writer straight from the YAML (sweep, hull,
guitar hanger; section 7), and 4 ported with the implementation (bolt-circle plate, loft, fairing,
shapes). Every `expect(...)` check passes, and every volume checked matches version 1 or a hand
calculation exactly, including the production rim tray (72,730.318 mm³), the sticker drawer fit
check (167,338.608 mm³, 7 relation checks) and the bolt seated in a bracket tilted 30°. Its 21
negative models each fail, with a message that names the fix or a failed `expect`. They were first
run by `proto_v2.py`, a prototype layer over the evaluator (in git history since the port); they are
now the front end's tests:

```bash
env -u PYTHONPATH .venv/bin/python -m pytest tiacad_core/tests/test_language
```

## 1. Why a second vocabulary

Version 1 composes well, but in places it still talks like a geometry kernel: `base.z1`, `+Z`,
`size=[100, 5, 80]`, `rotate(arm, x=10)`, `copies(p, step=[8, 0, 0])`. Each of those asks the
writer to do spatial bookkeeping in their head: which axis a vector slot is, which sign is "back",
which way a positive angle turns. That is the work agents do worst (goals, "Who uses it"), and the
broken shipped examples (TCAD-37) show it:

| Shipped bug | Cause | Version 2 rule that prevents it |
|---|---|---|
| `pcb_standoff_assembly.yaml`: plate and PCB stand upright | `size: [100, 5, 80]`, axis order | R2: every size is labelled `width/depth/height` |
| `lego_brick_2x1.yaml`: brick built on its side | `size: [L, height, width]`, axis order | R2 |
| `lego_brick_3x1.yaml`: the same | the same | R2 |
| `guitar_hanger_named_points.yaml`: beam inside the plate, arms float | absolute coordinates, assembly unchecked | R3 placement by relation; assembly report (section 8) |
| `text_operation_multi_face.yaml`: labels hang off the cube | each label put on the face of the previous result | R7 `cube.front` names the piece it is on |
| `pipe_sweep.yaml`: a zero-volume solid | nothing checks for it | default export checks (section 8) |

Three of the six are the same mistake: the order of a positional `[x, y, z]`.

Two more measurements shaped the design:

- **Rotation signs are easy to get backwards.** `rotate(p, x=10)` tilts the top toward **−Y**,
  the front (measured with CadQuery). A writer who means "lean it back 10°" and writes `x=10` gets
  the opposite, and nothing flags it.
- **Natural words are already taken as names.** Across the 151 YAML models and 23 prototypes:
  `plate` names a piece 23 times, `base` 14, `hole` 9, `top` 6, `shell` 4, `ring` 3. Verbs are free:
  `drill`, `cut`, `notch`, `pocket` name nothing. Attribute words (`plate.top`) can never collide.

## 2. Rules

These add to the spec's design rules (section 1 there); goal numbers are in brackets.

- **R1. Six side words with one meaning.** `top bottom left right front back`. **Front faces the
  viewer: −Y**, fixed once for every piece, plane and command, as on a drawing. The same word names a
  side of a piece (`plate.top`), a direction (`toward=back`) and a set of edges (`edges=top`).
  Version 1's `+Z`/`-Y` are gone. [1, 4]
- **R2. Every number is labelled by its axis word.** No positional `[x, y, z]` for a size or an
  extent: `box(width=100, depth=80, height=5)`. Points (`at=`, marks, `start=`) stay `[x, y, z]`:
  a point is one thing, not three sizes. [2, 4]
- **R3. The same word reads, places and builds.** `p.left` reads a side, `place(p, left=...)` moves
  a piece so that side lands there, `box(left=...)` builds one with that side there. [1, 6]
- **R4. Rotation is said by what moves, never by a signed angle.** `tilt(p, toward=back, by=10)`
  leans the top toward the back; `turn(p, toward=right, by=90)` spins the front toward the right.
  The words fix the axis and the sign. [1, 4]
- **R5. Features return pieces; `+ - &` stay the only joins.** `plate - drill(plate.top, d=3)`. [5, 6]
- **R6. A side used as a surface must be a real flat face.** `drill(bracket.top, ...)` on a tilted
  bracket is an error, not a hole in the wrong place, because a tilted piece's `top` is only its
  bounding box. [2]
- **R7. Positions are world coordinates everywhere.** A side used as a plane (`text(cube.front,
  ...)`, `circle(plate.top, ...)`) supplies the plane, the direction a positive extrude grows (out
  of the face) and, for text, the reading direction; it never introduces a local coordinate system
  that mirrors on the back or bottom face. A point placed *on* a side must lie on it: its
  coordinate on the side's axis is checked, not ignored, so the writer states it with the side
  itself (`center=[shelf.cx, y, shelf.top]`). `drill(at=...)` is the one projection, since drilling
  "down through this point" is what it means, and the same `corners` list then places standoffs and
  drills their holes. [2, 4]
- **R8. A model may use a built-in word as its own name.** A piece called `top` or `ring` is fine.
  Calling that name as the built-in (`tilt = 30` then `tilt(...)`), or passing it where a built-in
  value is expected (`edges=top` when `top` is a piece), is an error naming both lines. This is what
  lets the vocabulary grow without breaking models (spec section 4 found that adding `shell` and
  `slot` broke four). Numbers and planes (`pi`, `True`, `XY`) stay fixed. [4, 6]
- **R9. An error names the fix, including in words the writer brought with them.** Agents' habits
  come from version 1, OpenSCAD and CadQuery, so `size=`, `.z1`, `rotate`, `translate`,
  `difference`, `cube`, `linear_extrude` each answer with the version 2 form. [4]
- **R10. Cutters are written flush; nothing overshoots by a millimetre.** OCCT cuts exactly flush
  faces cleanly, float noise included (measured: `50.8` against `50.800000000000004`). A cutter 1 µm
  short, though, leaves a membrane that is still one valid solid with one extra face. So the ±1
  fudges go, and `check` reports membranes (section 8). [2, 5]

## 3. The vocabulary

### 3.1 Reading a piece

| Attribute | Value |
|---|---|
| `.left .right .front .back .bottom .top` | a side: a number (its position) that is also a surface (R6, R7) |
| `.width .depth .height` | extent left to right, front to back, bottom to top |
| `.cx .cy .cz`, `.center` | centre on one axis, centre point |
| `.top.center` (any side) | the centre of that face: the usual place for a mark |
| `.name` | a mark (spec section 7.1) |

These replace `.x0 .x1 .y0 .y1 .z0 .z1 .w .l .h`. Sides are of the bounding box of the piece as
built, as in version 1; R6 stops that from misleading a feature.

### 3.2 Building

| Call | Meaning |
|---|---|
| `box(width=, depth=, height=, left=, right=, front=, back=, bottom=, top=, cx=, cy=, cz=)` | each axis by two of its four words (low side, high side, size, centre); a size alone is centred on 0 |
| `inset(p, wall=, floor=, roof=, open=[side, ...])` | the space inside `p`'s bounding box: `wall` thick on every side, `floor` at the bottom and `roof` at the top (both default to `wall`), nothing on the `open` sides. Every argument is a thickness: `inset(outer, wall=1, floor=2, open=[top])` is a tray's cavity |
| `cylinder(d= or r=, length=, along=top, start= or center=)` | grows from `start` toward `along`; marked `start` and `end` |
| `cone(d1=, d2=, length=, along=top, start= or center=)` | the same marks |
| `sphere`, `torus` | as version 1 |

`inset()` is new because four real models hollow a box this way: the rim tray's cavity and rim
opening (`inset(rim_band, wall=rim_lip, floor=rim_lip, open=[top])`), the bin's cavity and the
LEGO brick's (`inset(body, wall=wall, roof=top_t, open=[bottom])`). Its arguments are
thicknesses, not positions: a first draft took side words as positions (`bottom=floor`), which is
right only when the piece starts at z = 0 and silently wrong anywhere else. `inset(outer, 1,
bottom=2)` now fails with a hint. The marks
`base`/`top` of version 1 cylinders become `start`/`end`, since `top` is now a side word (R1).

### 3.3 Placing

| Call | Meaning |
|---|---|
| `place(p, left= or right= or cx=, front= or back= or cy=, bottom= or top= or cz=)` | move so those sides land there; one word per axis; axes not named stay |
| `place(p, on=base)` | bottom on `base.top`, centred on `base` left to right and front to back (unless that axis is given) |
| `place(p, foot=bin.slot1)` | move so `p`'s mark `foot` lands on the point: a mark fixes all three axes, so it is given alone |
| `move(p, toward=side, by=)` | slide along one side word |
| `tilt(p, toward=front/back/left/right, by=, about=)` | lean the top toward that side; `about` defaults to the piece's centre |
| `turn(p, toward=left/right, by=, about=)` | spin about the vertical; the front turns toward that side |
| `mirror(p, x= or y= or z=)` | as version 1 (see section 11) |

`place(p, foot=...)` answers spec decision 19.6: version 1's `place(p, p.foot, to=...)` named the
piece twice and needed an intermediate name; now
`place(use("divider.tiacad").divider, foot=bin_a.slot1)` is one line. The keyword is checked against
the piece's sides and marks, with a did-you-mean.

### 3.4 Patterns

| Call | Meaning |
|---|---|
| `row(p, count=, spacing=, toward=right)` | a straight row |
| `ring(p, count=, center=)` | evenly around a vertical axis |
| `copies(p, offsets=[point, ...])` | one copy moved by each offset (named `offsets`, not `at`, because they are not absolute) |

### 3.5 Features

| Call | Meaning |
|---|---|
| `drill(side, d=, at=point or [points], depth=through)` | round cutters going into `side` (`plate.top`). The side sets the coordinate on its own axis, so `at=corners` takes the same 3D points used to place standoffs; `through` is the whole piece; no `at` is the face centre |

Pockets, bosses and notches need no word of their own: a notch is a `box()` by its sides, and a
pocket is `extrude(rect(plate.top, ...), -depth)`.

### 3.6 Profiles on sides and planes

| Call | Meaning |
|---|---|
| `rect(plane, ...side words...)` | the same keywords as `box()`, for the two axes in the plane, in world values; `rect(XY, left=, right=, front=, back=, at=)` |
| `circle(side, d=, center=point)` | on a side, `center` is a world point on that side (default the face centre) |
| `text(side, "49", size=, center=point)` | the same; reads left to right seen from outside the face |
| `extrude(profile, length)` | positive grows out of a side (or toward +axis of a named plane); negative goes in |

A rectangle that names an axis across its plane (`height=` on a top face) is an error.

### 3.7 Edges

`edges=top` (any side word), `vertical`, `circles`, `all`, `parallel(X)`, combined with `&`.

### 3.8 Checks

`expect(...)` as in version 1, plus `touching(a, b)` (0 when the solids touch), which reads
better than `clearance(a, b), max=0`.

**Side words check positions** (R3: the same word reads, places, builds, and checks):
`expect(arm_up, top=54.58, front=-89.8)`, with `cx cy cz` as well. Every other contract key is a
size or a relation, and neither notices a part turned the wrong way: an arm tilted down instead of
up has the same bounding-box size, the same volume, still touches the beam, and is hidden inside the
hanger's overall box by the plate (measured, section 7; negative model `n21`). **An `expect` key
the checker does not know is an error** (`expect(plate, z1=5)` answers "did you mean 'top'?"), as it
already is in `tiacad_core/language/`; the prototype had ignored such keys, so a misspelt check
passed by checking nothing.

### 3.9 Components

`use(path, name=value)` as in version 1. Two additions:

- **Names starting `_` are private** to their file; `use()` refuses them (prototyped). A component's
  interface is its public names and its marks.
- **Pass a component's own numbers into another**, instead of a comment saying they must match. The
  fit check passes the bin's wall into the clip: `use("clip.tiacad", wall=bins.wall)`; version 1
  had `wall = 1.6  # must match the bin`.

## 4. What the production tray looks like

[sticker_tray_numbered.tiacad](../../examples/sticker_drawer/sticker_tray_numbered.tiacad) (the
prototype `v2/rim_tray.tiacad`, now in production), which builds to version 1's volume exactly:

```python
outer  = box(width=W, depth=L, height=H, left=0, front=0, bottom=0)
cavity = inset(outer, wall=wall, floor=floor, open=[top])

# The finger notches come first: the ribs and the shelf are placed beside them.
notch_f = box(cx=outer.cx, width=tab_w, front=outer.front, back=cavity.front + rim_lip + 1,
              bottom=tab_floor, top=outer.top)

rim_band  = place(box(width=cavity.width, depth=cavity.depth, height=rim_flat + rim_lip),
                  cx=cavity.cx, cy=cavity.cy, top=outer.top)        # the top of the cavity
rim_top   = inset(rim_band, wall=rim_lip, floor=rim_lip, open=[top])   # the opening, a lip in
rib_f = box(right=notch_f.left, width=rib_w, front=cavity.front, depth=rim_lip, bottom=floor, top=H)
number_inlay = extrude(text(shelf.top, number, size=num_size, style="bold",
                            center=[shelf.cx, (wall + shelf_d) / 2, shelf.top]), -inlay)   # into the shelf

tray = outer - cavity + ramp + shelf + rim + ribs - notch_f - notch_b - number_inlay
```

Against version 1's `notch_f = box(min=[cut_x0, -1, tab_floor], max=[cut_x0 + tab_w, cavity.y0 +
rim_lip + 1, H + 1])`, every number now says which side it is, the notch is centred instead of
computed from `cut_x0 = (W - tab_w) / 2`, the rib sits "right against the notch's left side"
instead of at `cut_x0 - rib_w`, and the `-1`/`H + 1` overshoots are gone.

Other lines worth comparing (now in [examples/language/](../../examples/language/README.md)):

```python
pcb       = place(box(width=pcb_w, depth=pcb_l, height=pcb_t), on=standoffs)      # pcb.tiacad
drilled   = plate - drill(plate.top, d=screw_clear_d, at=corners)
divider   = place(use("divider.tiacad").divider, foot=bin_a.slot1)               # fit_check.tiacad
bracket   = tilt(parts.bracket, toward=front, by=lean, about=[0, 0, 0])          # bolted.tiacad
shaft     = cylinder(d=shaft_d, length=shaft_len, start=head.start, along=bottom)
bolt_in   = place(bolt, start=bracket.hole_top)
stud      = post + cone(d1=stud_d, d2=stud_d - 0.4, length=chamfer_h, start=post.end)   # lego.tiacad
lipped    = fillet(outside, r=lip_fillet_radius, edges=top)                      # duck.tiacad
```

## 5. Measurements

The 12 models with a version 1 prototype to compare against. The vector count is sizes, corners
and steps written as `[x, y, z]`; "signed" is `+X`/`-Y`, `x=` rotations and `.x0`-style bounds.

| Model | Tokens v1 → v2 | `[x,y,z]` | Signed | Contracts |
|---|---|---|---|---|
| rim tray | 575 → 602 | 19 → 1 | 3 → 1 | volume, bbox, solids, inlay volume |
| bin | 263 → 280 | 9 → 0 | 3 → 0 | exact |
| divider, clip | 261 → 261 | 8 → 0 | 4 → 0 | exact; `touching(tab, body)` |
| fit check | 222 → 226 | 2 → 1 | 6 → 0 | exact; 4 no-overlap, 3 clearances |
| bracket, bolted | 270 → 285 | 3 → 1 | 5 → 0 | exact; coaxial, touching, no-overlap on the tilted bolt |
| PCB | 208 → 275 | 2 → 0 | 3 → 0 | standoffs exact; now drills the plate and checks 0.2 mm screw clearance, touching and no-overlap |
| LEGO brick | 290 → 250 | 10 → 2 | 0 → 0 | exact |
| labels | 116 → 132 | 0 → 0 | 4 → 0 | bbox 31³: each label 1 mm proud of its own face |
| constraints | 128 → 146 | 3 → 0 | 4 → 0 | as version 1 |
| duck call | 322 → 318 | 3 → 0 | 2 → 0 | exact |
| **all** | **2,655 → 2,775 (+4.5%)** | **59 → 5** | **34 → 1** | **50 of 50** |

Version 2 is not shorter. It replaces positional and signed numbers with labelled ones: almost
every vector whose slot order must be remembered, and every sign. The five vectors left are points
(mark positions and the like). The one signed form left is `mirror(p, x=...)` (section 11). The
PCB grows because it now drills its plate and checks four more relations.

**Errors.** The 21 negative models in [v2/negative/](language_prototype/v2/negative/), for
example:

```
n01_mark_typo.tiacad:2: place(): 'fot' is not a side, centre or mark of this piece; did you mean 'foot'? (its marks: foot)
n02_shadowed_function.tiacad:2: 'tilt' is your name (line 1), so the built-in tilt() can't be used in this file; rename yours
n05_v1_size.tiacad:1: box() has no 'size'; write width=, depth=, height= (left to right, front to back, bottom to top)
n09_v1_bounds.tiacad:2: a piece has no '.z1'; write .top
n14_old_rotate.tiacad:1: unknown function 'rotate'; write tilt(p, toward=back, by=10) leans the top; turn(p, toward=right, by=90) spins about the vertical
n16_feature_on_tilted_side.tiacad:3: drill(): this piece has no flat face on its top side (is it tilted or rounded there?); make the feature before tilting, or place it with a mark
n17_inset_positions.tiacad:2: inset() has no 'bottom'; write thicknesses: wall=, floor= (bottom), roof= (top), open=[top] for a side with none
n19_point_off_the_side.tiacad:2: the point [0.0, 0.0, 0.0] is not on this top side (z = 15); use the side itself as the z coordinate (piece.top)
n20_expect_unknown_key.tiacad:2: expect() has no ['z1']; did you mean 'top'?; it takes [...]
n21_tilt_reversed.tiacad:3: expect arm_up top failed (got 9.924)
```

## 6. How each goal is served

| Goal | What does it |
|---|---|
| 1. Modeling terms | side words (R1); `on=`, `foot=`; `tilt`/`turn` (R4); `drill`; `inset` |
| 2. Correct by construction, checkable | labelled sizes (R2); placement relative to sides and marks (R3); real-face rule (R6); flush cutters plus a membrane check (R10); `touching()` |
| 3. Composable | `place(use(...).part, mark=...)` in one line; private `_` names; numbers passed between components |
| 4. Easy for an agent | no axis order, no signs, no mirrored local frames (R2, R4, R7); shadowing instead of reserved words (R8); errors in the writer's own words (R9); the tools in section 8 |
| 5. Quick to review | each number says which side it is; relations instead of arithmetic (`right=notch_f.left`) |
| 6. Small and closed | one word set for sides, directions and edges; `rotate`, `copies(step/around)`, `x0..z1`, `size=`, `min/max`, `axis=`, `face()` and `+X` all removed |

## 7. What writing the models showed (the writer's view)

Agents write TiaCAD models, so the author of these 14 rewrites is the language's main user. What
the work itself showed:

- **Labelled sides removed the most work.** The rim tray matched version 1's volume on its first
  build. Version 1's `min=[cut_x0, -1, tab_floor]` makes the writer track which slot is which axis;
  `front=outer.front, bottom=tab_floor` cannot go in the wrong slot. Length costs a writer little;
  a slot that can silently hold the wrong axis costs a lot.
- **Named steps are used, not just tolerated.** The tray's ribs and shelf read `notch_f.left`. A
  chained form would have hidden the notch inside an expression. This is the concrete reason for
  decision 2.
- **Words beat signs even for the person implementing them.** Getting `tilt`'s axis and sign right
  took a worked cross product; writing `toward=front` in a model took none.
- **The one model mistake was sugar combined with explicit placement** (`place(p, on=base,
  bottom=...)`), and the checker caught it with a clear message. Sugar is only safe with errors
  like that, so `on=` stays exactly as narrow as it is.
- **Two first drafts of the design were wrong, and writing models exposed them.** `inset()` first
  took positions, which is right only for a piece starting at z = 0 (section 3.2). A point on a
  side first had its third coordinate ignored, so the tray's label carried a meaningless `0`; that
  coordinate is now checked (R7). Both were silent-misreading traps of the kind version 2 exists to
  remove, so the prototype was changed, not just documented.

**A second writer (2026-12-07, session spectral-fate-1207).** The 14 models above were written by
the vocabulary's designer. A fresh session, which had read only sections 1 to 3 of this page and the
spec's unchanged sections (6.1, 8, 13), then wrote three models version 2 had not covered, straight
from their YAML: [bent_pipe.tiacad](../../examples/language/bent_pipe.tiacad) (`pipe_sweep_simple.yaml`),
[hull.tiacad](language_prototype/v2/hull.tiacad) (`hull_simple.yaml`) and
[guitar_hanger.tiacad](../../examples/language/guitar_hanger.tiacad), the guitar hanger whose shipped layout floats
(TCAD-37). What that showed:

- **All three were right on the first build**, with no error met: the plate and pipe match the YAML
  contracts exactly (74,681.914 and 3,141.593 mm³), the beam sits on the plate's face, and the arms
  join the beam into one solid. The hanger is the shipped model's intent with the layout bug gone,
  in 38 lines.
- **Sweep, hull and sphere needed nothing new**: version 2 leaves them as version 1, and the path's
  points are points (R2).
- **The one step of spatial reasoning was the arm's tilt.** `tilt` is described for an upright part
  ("lean the top toward"); for a horizontal arm whose front end must rise, the writer had to work
  out that leaning the top toward the back lifts the front. Easier than a signed angle, but not
  free. The reference should carry that case as an example.
- **The contracts could not catch the opposite choice.** The same model with `toward=front` (arms
  drooping by 10°) passed every check it had. That led to side words as contract keys (section 3.8);
  the hanger now states `expect(arm_up, top=54.58, front=-89.8)` and the drooping version fails.
- **Checking the arms needed a throwaway script** printing bounding boxes, as it did for the first
  writer. `describe` (section 8, TCAD-41) is still the missing tool.

This is one more writer, from the same model family, on three small models: evidence that the
vocabulary transfers from its designer's head to its page, not the error-rate measurement section 10
asks for.

## 8. Tools an agent needs (not syntax)

An agent cannot judge a render, so it needs spatial answers as text. These belong in the tools
around the language and are part of version 2's scope, in order of value to a writer:

1. **`tiacad describe FILE -p NAME`**: a piece in words. Its sides and sizes, its marks, what it
   touches or overlaps, and for a cut, where the cutter met the part ("notch_f removes 40 x 2 x
   36.8 from tray's front wall at z 14 to 50.8"). Writing these 14 models needed throwaway scripts
   to print bounding boxes; this is the missing tool. *Implemented 2026-12-07 (TCAD-41).*
2. **Default checks on every exported piece**, with no `expect` needed: a valid solid, volume above
   zero (would have caught `pipe_sweep.yaml`), one solid unless `solids=` says otherwise, and no
   membrane or sliver thinner than 0.05 mm (R10). *Implemented 2026-12-07 (TCAD-42): slits too, and
   `solids=[lo, hi]` for a count that follows a parameter.*
3. **The assembly report in `check`** (spec section 12, prototyped in version 1): pieces that touch
   nothing, and pairs that overlap. It found the guitar hanger's layout bug with no extra code.
4. **Relations before numbers in contracts.** `expect(touching(pcb, standoffs))` states what was
   meant; `volume=9600` is a number copied from a build. The reference should teach relations first.
5. **`tiacad check --json`**, so results are read without parsing prose.
6. **A warning for an exported piece with no `expect`**, and `--suggest-expect`, which prints
   `expect` lines with today's literal numbers for a person to review (regression guards only).
7. **A reference generated from the function table**, including the hint table (R9), so the docs
   cannot drift from what the checker accepts.

## 9. Designed, but waiting for a real model

By the goals' feature test (question 2), these wait until a model needs them:

- **Conditional composition:** `nothing`, `a if flag else nothing`, true/false parameters and
  `expect(..., when=flag)`, with both branches name-checked. First candidate: a blank tray with no
  number.
- **Declared parameters and piece inputs:** `wall = param(1.0, min=0.8, doc="...")`, and
  `contents = param(box(...))` so `use("enclosure.tiacad", contents=pcb)` can pass geometry in. Piece
  inputs need the explicit `param()`; without it any intermediate name could be overridden. First
  candidate: an enclosure around a board.
- **`grid()`**: no current model has a 2D array. It would take labelled counts (`across=`,
  `deep=`), not a vector.
- **`std/` hardware cutters** (counterbore, countersink, heat-set insert), exported with a `top` mark,
  as spec section 9 already says. Note: `top` is a side word, so the mark would be `entry`.
- **Orienting to a face of a rotated part** (`attach`), as in spec section 15.

## 10. Decisions (Scott: all seven accepted as recommended, 2026-12-07)

Each has the recommendation and how firmly it was held. Decisions 1, 3, 4 and 6 shape the tray model
(phase 3); 2 and 5 matter less there.

1. **Front means −Y**, the side facing you, everywhere (R1). *Recommend yes. Firm:* what matters
   is one fixed answer, and −Y is the drawing convention the trays already follow; the YAML's
   `face_front` = +Y is a foot-gun noted on the project card.
2. **Functions and named steps, not chaining.** *Recommend functions. Firm, though partly taste:*
   `plate.top` (a side) and `plate.fillet(...)` (a method) would share the dot; the tray's ribs read
   `notch_f.left`, which a chain would hide (section 7); one call style is smaller (goal 6). The
   case for chaining is that it reads like steps; the language works either way.
3. **World points on sides (R7) reverses spec decision 19.1**, which put text `center=` relative to
   the face centre. *Recommend the reversal. Firm on the problem; tested on three models:* one
   coordinate system everywhere, marks and corner lists work unchanged on faces, nothing mirrors on
   the back or bottom face, and the coordinate on the side's axis is checked, not ignored. The
   cost: a label is written `center=[shelf.cx, y, shelf.top]` instead of `center=[-30, 0]`.
4. **`tilt`/`turn` replace `rotate` entirely (R4).** *Recommend yes. Firm, measured:* `rotate(x=+10)`
   leans the top toward the front, opposite to what "lean it back" suggests; every rotation in the
   current models is about a world axis, which these two cover. Arbitrary axes wait for a model.
5. **Built-in words may be reused as names (R8)**, instead of being reserved. *Recommend yes. Firm:*
   reserving them broke four models when `shell` and `slot` were added.
6. **`inset(p, wall=, floor=, roof=, open=[...])`** joins the built-ins, taking thicknesses only.
   *Recommend yes. Firm after the redesign:* four real models use it, all exact; the first draft,
   which took positions, was rejected (section 3.2).
7. **Side words as `expect` keys** (`top=`, `front=`, `cx=` ...) check where a piece is, and unknown
   keys are errors (section 3.8). *Recommend yes. Firm:* a reversed tilt passed every other check
   (measured on the guitar hanger); it adds no new word, only lets the side words check as well.
   Implemented in `PIECE_CHECKS` (`tiacad_core/language/__init__.py`) and
   `testing/contracts.py`.
8. **Then:** rewrite spec sections 6 to 10 from this page, change `tiacad_core/language/` to match
   (with the version 2 models as its goldens, replacing the `.tcad` prototypes), add `describe` and
   the default checks (section 8, items 1 and 2), and do phase 3. *The spec and the front end were
   done on 2026-12-07 (TCAD-40); `describe` (TCAD-41), the default checks (TCAD-42) and phase 3
   remain.*

**What the evidence does not cover.** Scott has not judged readability: the measurements show fewer
positional vectors and signs, not faster reading, so the goals' "write it both ways" test still
needs a side-by-side page. Agent error rates in version 1 against version 2 have not been measured
by having fresh agents write the same models; one fresh session wrote three new models correctly
(section 7), which is encouraging but is not that measurement. Lofts and larger assemblies have not
been written in version 2; a sweep, a hull and the small guitar-hanger assembly have.

## 11. Known gaps

- **`mirror(p, x=...)` still uses an axis letter:** it means the plane x = value. A word form such as
  `mirror(p, across=outer.cx, toward=right)` reads worse. Kept until a better form appears.
- **Named planes keep 2D coordinates:** `polygon(YZ, [y, z], ...)` is in world values, ordered by the
  plane's name. Profiles on a named plane are rare outside side views (the tray's ramp and shelf).
- **`cx`, `cy`, `cz` are the only abbreviations left.** No word reads better for "centre left to
  right".
- **Sides of rotated pieces are bounding-box sides.** R6 stops features from using them, but
  `place(p, bottom=tilted.top)` still means the box's top. Marks are the tool there, as in version 1.
- **Defaults that remain:** a size alone is centred on the origin (one rule for every primitive),
  `along=top`, `toward=right` for `row`, and `about=` the piece's centre for `tilt`/`turn`.
- **`inset()` has one wall thickness for the four sides.** No current model needs different side
  walls; if one does, it is a `box()` by sides.
- **`mirror`, `cx/cy/cz` and named-plane 2D points are kept on purpose.** The errors version 2
  removes are signs and slot order, and none of these has either: `x=` names a plane's position.

Gaps in what the language can say, found after version 2 (edges inside a cut, fillet and slot
checks, curved sweeps, computed outlines), are in
[KNOWN_LIMITATIONS.md](../../KNOWN_LIMITATIONS.md) section 24 and TCAD-53.

## Related

- [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md): what the language is for; how this was judged
- [TIACAD_LANGUAGE_SPEC.md](TIACAD_LANGUAGE_SPEC.md): grammar, semantics and the build plan, in
  version 1 words until section 10 here is decided
- [LANGUAGE_SIMPLIFICATION_2026-12-07.md](LANGUAGE_SIMPLIFICATION_2026-12-07.md): the measurements
  that led to the language
- Tasks: TCAD-38 (the language), TCAD-37 (the broken examples), TCAD-11 (placing cutters on faces),
  TCAD-35 (plane directions)
