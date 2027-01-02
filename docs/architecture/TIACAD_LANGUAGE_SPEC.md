---
title: "TiaCAD language specification (draft): named pieces joined by CSG"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - language-spec
  - csg
  - placement
  - dsl-design
beth_weight: 2.0
---

# TiaCAD language specification

**Status: implemented, in production use, and the only format TiaCAD reads.** The code is
`tiacad_core/language/`. Of the phases in section 20, only 4 (incremental build) is open. To look up one word, use `tiacad help WORD` or
[LANGUAGE_REFERENCE.md](../user/LANGUAGE_REFERENCE.md). The YAML format it
replaced is described in [YAML_REFERENCE.md](../archive/YAML_REFERENCE.md). **What the language is for, who it
serves and how features are judged: [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md); read it
first.** The vocabulary in sections 5 to 10 and 13 is version 2 (side words, labelled sizes,
`tilt`/`turn`, `drill`), accepted by Scott on 2026-12-07 and implemented; why each word is the way
it is, and the measurements behind it, are in [TIACAD_LANGUAGE_V2.md](TIACAD_LANGUAGE_V2.md). The
first vocabulary's measurements are in
[LANGUAGE_SIMPLIFICATION_2026-12-07.md](LANGUAGE_SIMPLIFICATION_2026-12-07.md). Features marked
*(implemented)* run in `tiacad_core/language/`; the models in
[examples/language/](../../examples/language/README.md) are its goldens and the files in
[language_prototype/v2/negative/](language_prototype/v2/negative/) its error tests (`tiacad_core/tests/test_language/`).

## 1. Design rules

These rules carry out the goals in [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md) (goal
numbers in brackets). A feature that breaks one needs a strong reason.

1. **One name, one thing.** A piece is named once and never changes meaning. Any name can be built
   and viewed on its own (`tiacad build file.tiacad -p rim`). [3, 5]
2. **Joins read like the description.** `tray = outer - cavity + ramp` is built left to right, so
   order is visible on one line. [1, 5]
3. **Place things by what they touch.** Built geometry can be asked where its sides are
   (`cavity.front`), and `place()` and `box()` take those same words. Absolute coordinates are for
   the first piece, not every piece. [1, 2]
4. **Six side words, one meaning each.** `top bottom left right front back`; **front faces the
   viewer (−Y)**, for every piece, plane and command. The same word names a side (`plate.top`), a
   direction (`toward=back`) and a set of edges (`edges=top`). [1, 4]
5. **Every size is labelled.** `width`, `depth`, `height`; no positional `[x, y, z]` for a size or
   an extent. Points (`at=`, marks, `start=`) stay `[x, y, z]`: a point is one thing. [2, 4]
6. **Rotation is said by what moves**, never by a signed angle: `tilt(p, toward=back, by=10)`. [1, 4]
7. **One way to say each thing.** [6]
8. **Nothing is silently misread.** Every name, function and keyword is checked before anything is
   built, including `expect` keys; an error gives the line and the closest valid spelling, and
   answers words brought from version 1, OpenSCAD or CadQuery with the form to write. [4, 6]
9. **Restricted and checkable.** A model is not a program: no loops, no functions, no imports of
   code. Nothing in the file is executed. Contracts live in the file. [2, 6]

## 2. A complete model

The production sticker tray, [sticker_tray_numbered.tiacad](../../examples/sticker_drawer/sticker_tray_numbered.tiacad), shortened:

```python
"""Sticker tray, numbered, 1.0 mm walls with a stiffening rim."""   # description

W = 78.5            # outside, left to right
L = 46.5            # outside, front to back
H = 50.8
wall = 1.0
floor = 2.0
rim_lip = 1.0
tab_w = 40.0
tab_floor = 14.0
number = "49"

outer  = box(width=W, depth=L, height=H, left=0, front=0, bottom=0)
cavity = inset(outer, wall=wall, floor=floor, open=[top])
notch  = box(cx=outer.cx, width=tab_w, front=outer.front, back=cavity.front + rim_lip + 1,
             bottom=tab_floor, top=outer.top)
ramp   = extrude(polygon(YZ, [cavity.front, 1], [cavity.front, floor], [cavity.back, 32],
                         [cavity.back, 1]), W)
inlay  = extrude(text(outer.front, number, size=9, center=[10, outer.front, 30]), -0.6)   # into the front wall

tray = outer - cavity + ramp - notch - inlay

expect(tray, bbox=[78.5, 46.5, 50.8], solids=1)
export(tray, color="blue")
export(inlay, color="white")
```

## 3. Files and syntax

- **Extension:** `.tiacad` (kept over the version 1 prototype's `.tcad`, Scott 2026-12-12). The
  tool tells the formats apart by content: only the deliberately broken files in
  `examples/validation/negative*/` still hold YAML under this extension.
- **Syntax** is a subset of Python's expression grammar, parsed with Python's `ast` module. Python
  supplies line and column numbers; TiaCAD rejects every construct not listed here, with a message
  naming it (`'for' is not part of the language; repeat a piece with row(), ring() or copies()`).
- **Statements:** an assignment `name = expression`; `export(...)`; `expect(...)`; and an optional
  string on the first line, which becomes the model's description.
- **Booleans** are `True` and `False`.
- **Comments** start with `#`. A long expression continues inside parentheses or brackets.
- **Units:** a number may carry `mm`, `cm`, `in` or `ft` with no space (`9.5in`, `0.016in`, and a
  fraction: `3/8in`). It is converted to millimetres before parsing, except in quoted text and comments. A bare number is
  millimetres. *(implemented)*
- **Round sizes are labelled**: `d=` or `r=` in `cylinder`, `cone`, `sphere` and `circle`. Other tools read `sphere(5)` as a radius.
- **Angles** are degrees everywhere, including `sin`/`cos`/`tan` and their inverses.
- **Reserved:** Python keywords (`from`, `in`, `for`, `lambda`, ...) cannot be names or keyword
  arguments.

## 4. Names

- A name is defined exactly once, before it is used. Redefining it is an error that gives the first
  line. *(implemented)* File order is therefore build order.
- **Parameters** are top-level names bound to a number or string literal. They can be overridden
  with `--set NAME=VALUE` on the command line and as keyword arguments to `use()`. An override of a
  name that isn't defined is an error. *(implemented)*
- **Built-in words may be reused as names.** A piece called `top`, `ring` or `plate` is fine (`plate`
  names a piece in 23 of today's models, `base` in 14, `hole` in 9). Calling that name as the
  built-in in the same file (`tilt = 30`, then `tilt(...)`), or passing it where a built-in value is
  expected (`edges=top` when `top` is a piece), is an error that names both lines. So the vocabulary
  can grow without breaking models: reserving the words broke four models when `shell` and `slot`
  were added. *(implemented)*
- **Fixed names** can never be rebound: `True`, `False`, `pi`, the planes `XY`/`XZ`/`YZ` and the
  world axes `X`/`Y`/`Z`.
- Names starting with `_` are private to their file: they build and can be inspected, but `use()`
  refuses them, so a component's interface is its public names and its marks. *(implemented)*

## 5. Values

| Kind | Written | Notes |
|---|---|---|
| Number | `12`, `0.5`, `9.5in`, `W / 2` | |
| String | `"49"`, `"Liberation Sans"` | |
| Point | `[x, y, z]`, `point(x, y, z)`, `piece.center` | `+`/`-` work element by element; `*` and `/` by a number; `.x .y .z` read a component. Indexing (`p[0]`) is an error that suggests `.x`. *(implemented)* |
| Side | `plate.top`, `outer.front` | a number (where that side is) that is also a surface (section 6.2) |
| Side word | `top bottom left right front back` | a direction (`toward=`, `along=`, `open=`) and an edge selector (section 10) |
| Mark | `bracket.hole_top`, `bolt.start` | a named point carried by a piece; reads as a point (section 7.1) *(implemented)* |
| Axis | `X`, `Y`, `Z` | a world axis, for `revolve(axis=)` and `parallel()` only |
| Plane | `XY`, `XZ`, `YZ`, a side (`plate.top`) | where a profile is drawn (section 8) |
| Profile | `rect(...)`, `circle(...)`, ... | a 2D region; joins with `+` and `-` |
| Piece | `box(...)`, a join, ... | a solid, or several solids treated as one |
| Namespace | `use("file.tiacad")` | the public names of another model |

Mixing a piece and a number in arithmetic is an error. *(implemented)*

## 6. Pieces and joins

### 6.1 Primitives

| Call | Meaning |
|---|---|
| `box(width=, depth=, height=, left=, right=, front=, back=, bottom=, top=, cx=, cy=, cz=)` | each axis by two of its four words (low side, high side, size, centre); a size alone is centred on 0 *(implemented)* |
| `inset(p, wall=, floor=, roof=, open=[side, ...])` | the space inside `p`'s bounding box: `wall` thick on every side, `floor` at the bottom and `roof` at the top (both default to `wall`), nothing on the `open` sides. Every argument is a thickness: `inset(outer, wall=1, floor=2, open=[top])` is a tray's cavity *(implemented)* |
| `cylinder(d= or r=, length=, along=top, start= or center=)` | grows from `start` toward the side word `along`; marked `start` and `end` (the centres of its end faces) *(implemented)* |
| `cone(d1=, d2=, length=, along=top, start= or center=)` | `d2=0` for a point; the same marks *(implemented)* |
| `sphere(d= or r=, center=)` | *(implemented)* |
| `torus(major=, minor=, center=)` | lies flat *(implemented)* |

A box's axis is given by two of its four words, never one and never three: `box(width=10,
depth=10, height=5)` is centred on the origin, `box(width=W, left=0, ...)` starts at x = 0, and
`box(cx=outer.cx, width=tab_w, front=outer.front, back=..., ...)` is centred left to right and runs
between two sides front to back. Too few or too many words is an error that says which axis.

### 6.2 Reading a piece

| Attribute | Value |
|---|---|
| `.left .right .front .back .bottom .top` | a side: a number (its position) that is also a surface (sections 8, 9) |
| `.width .depth .height` | extent left to right, front to back, bottom to top |
| `.cx .cy .cz`, `.center` | centre on one axis, centre point |
| `.top.center` (any side) | the centre of that face: the usual place for a mark |
| `.name` | a mark (section 7.1) |

*(implemented)* Sides are of the bounding box of the piece as built, so `hollow.top` is the top of
the hollowed shape, including anything joined to it. On a tilted piece that is the box's top, not a
face; a feature on such a side is an error (section 9), and marks are the tool for positions there.
Version 1's `.x0 .x1 .y0 .y1 .z0 .z1 .w .l .h` answer with the side word to write.

### 6.3 Joins

| Operator | Meaning |
|---|---|
| `a + b` | union |
| `a - b` | subtract `b` from `a` |
| `a & b` | intersection |

*(implemented)* Joins read left to right: `a - b + c` is `(a - b) + c`. **`&` binds more tightly than
`+` and `-`** (Python's precedence), so write `a - (b & c)` with parentheses whenever `&` is mixed
with other operators. `tiacad describe` reports each join step, including a cutter that removes
nothing and an addition that adds nothing, and `verify` warns about both, and about a subtract that
removes all of a piece an earlier `+` added (section 13).

Joins of pieces that only touch (share a face) fuse into one solid; no overlap allowance is needed.
**Cutters are written flush; nothing overshoots by a millimetre.** OCCT cuts exactly flush faces
cleanly, float noise included, but a cutter 1 µm short leaves a membrane that is still one valid
solid, so the ±1 fudges of the YAML models go and `check` is to report membranes (TCAD-42).

## 7. Placement

| Call | Meaning |
|---|---|
| `place(p, left= or right= or cx=, front= or back= or cy=, bottom= or top= or cz=)` | move so those sides land there; one word per axis; axes not named stay *(implemented)* |
| `place(p, on=base)` | bottom on `base.top`, centred on `base` left to right and front to back unless that axis is given *(implemented)* |
| `place(p, foot=bin.slot1)` | move so `p`'s mark `foot` lands on the point; a mark fixes all three axes, so it is given alone *(implemented)* |
| `move(p, toward=side, by=)` | slide along one side word *(implemented)* |
| `tilt(p, toward=front/back/left/right, by=, about=)` | lean the top toward that side by `by` degrees; `about` defaults to the piece's centre. On a part lying flat, `toward=back` lifts its front end *(implemented)* |
| `turn(p, toward=left/right, by=, about=)` | spin about the vertical; the front turns toward that side *(implemented)* |
| `mirror(p, x= or y= or z=value)` | the reflection only, across the plane x = value (or y, z). Keep both with `p + mirror(p, x=...)` *(implemented)* |
| `row(p, count=, spacing=, toward=right)` | `count` copies in a straight row *(implemented)* |
| `ring(p, count=, center=, along=top)` | `count` copies evenly around an axis through `center` pointing toward a side word: vertical by default, `along=back` for a wheel whose axle runs front to back *(implemented)* |
| `copies(p, offsets=[point, ...])` | one copy moved by each offset *(implemented)* |

`place()` writes sides with the same words that read them. The common relations are one line each:

```python
shelf  = place(box(width=30, depth=30, height=4), bottom=base.top)       # flush: bottom on base top
raised = place(box(width=30, depth=30, height=4), bottom=base.top + 5)   # offset
pin    = place(cylinder(d=6, length=20), cx=base.cx, cy=base.cy)         # coaxial
pcb    = place(board, on=standoffs)                                       # stacked and centred
bin_b  = place(bin_a, left=bin_a.right)                                   # side by side
```

These replace the `constraints:` section (flush, offset, coaxial and tangent, all axis-aligned in
every existing use), named reference points and `align_to_face`. `on=` sets the bottom, so combining
it with `bottom=`, `top=` or `cz=` is an error; to lift a part off its base, write
`move(place(p, on=base), toward=top, by=5)`. Matching orientation to a face of a rotated part is out
of scope for the first version (section 15).

`tilt` and `turn` cover every rotation in today's models, all of which are about a world axis.
Version 1's `rotate(p, x=10)` leaned the top toward the front, the opposite of what "lean it back"
suggests; the side words fix the axis and the sign.

### 7.1 Marks: points that travel with a piece *(implemented)*

Sides answer "where is this piece's box". Reusable parts also need "where is *this hole*", and the
answer has to survive the part being moved, tilted or mirrored by whoever uses it. A mark is a named
point attached to a piece:

```python
# bracket_part.tiacad: the component names its attachment point
body    = box(width=30, depth=30, height=8)
bracket = mark(body - drill(body.top, d=6), hole_top=body.top.center)

# bolted.tiacad: tilt the bracket, then seat a bolt on its hole
parts   = use("bracket_part.tiacad")
bracket = tilt(parts.bracket, toward=front, by=30, about=[0, 0, 0])
bolt    = tilt(head + shaft, toward=front, by=30, about=[0, 0, 0])
bolt_in = place(bolt, start=bracket.hole_top)
expect(coaxial(bolt_in, hole))
```

Rules:

- `mark(p, name=point, ...)` returns `p` with those marks added. A mark name may not be a side,
  size or centre word (`top`, `width`, `cx`, ...), `on`, or repeat one `p` already has.
- `move`, `place`, `tilt`, `turn`, `mirror`, `fillet`, `chamfer` and `shell` carry marks with the
  piece.
- **A join keeps the left operand's marks.** `a - b + c` is a changed `a`, so it answers `a`'s marks;
  `b`'s and `c`'s are dropped. To keep a mark from the right side, mark the result again.
- `row()`, `ring()` and `copies()` keep no marks, because every copy would carry the same names.
- `cylinder` and `cone` are marked `start` and `end`, which also gives them an axis for `coaxial()`.
- Reading a mark gives a point, which a later `move` of the piece does not change: `bolt.start` is
  where the start is *now*.
- `place(p, name=point)` is checked against `p`'s sides and marks, with a did-you-mean.

Marks give position, not orientation. A part tilted to meet an inclined face is still tilted
explicitly; `attach()` (section 15) is the later answer to that.

## 8. Profiles

A profile is a 2D region on a plane.

### 8.1 Planes

| Plane | Positions | A positive extrude grows toward |
|---|---|---|
| `XY` | 2D points `[x, y]` in world X, Y | +Z |
| `YZ` | `[y, z]` in world Y, Z | +X |
| `XZ` | `[x, z]` in world X, Z | +Y |
| a side, `plate.top` | **world points `[x, y, z]` on that side** | out of the face |

Every named plane extrudes toward the positive third axis (this removed the YAML exception where
`XZ` extruded toward −Y, TCAD-35). `at=` places a named plane along its third axis
(`rect(XY, ..., at=5)` sits at z = 5).

**A side as a plane** supplies the plane, the direction a positive extrude grows (out of the face)
and, for text, the reading direction (left to right seen from outside). It never introduces a local
coordinate system that would mirror on the back or bottom face: positions on it are world points,
and a point placed on a side must lie on it. This holds for every position in every shape of section 8.2 (a `polygon`'s points, a
`slot`'s ends, a `path`'s segments); 2D points on a side are an error. Its coordinate on the side's axis is checked, not
ignored, so the writer states it with the side itself: `center=[shelf.cx, y, shelf.top]`. The side
must be a real flat face of the piece (section 9). `at=` is for named planes only. *(implemented; `polygon`, `path`, `slot`, `ngon`
and `ellipse` measured from the face's centre until 2026-12-23)*

### 8.2 Shapes

| Call | Shape |
|---|---|
| `rect(plane, ...side words...)` | the same keywords as `box()`, for the two axes in the plane, in world values: `rect(XY, left=, right=, front=, back=, at=)`; a word for the axis across the plane (`height=` on a top face) is an error *(implemented)* |
| `circle(plane, d= or r=, center=)` | on a side, `center` is a world point on it (default the face centre) *(implemented)* |
| `ellipse(plane, rx=, ry=, center=, rotation=)` | *(implemented)* |
| `ngon(plane, sides=, d=, center=)` | regular polygon, `d` across corners *(implemented)* |
| `slot(plane, start=[x,y], end=[x,y], d=)` | a stadium: two half-circles of diameter `d` joined by straight sides *(implemented)* |
| `polygon(plane, [x,y], [x,y], ...)` | closed automatically; points in the plane's two world axes *(implemented)* |
| `path(plane, start=[x,y], line(to), arc(through, to), ...)` | lines and arcs, closed back to `start` *(implemented)* |
| `text(plane, "string", size=, font=, style=, center=)` | on a side, reads left to right seen from outside; `center` is a world point on it *(implemented)* |

In this table `[x,y]` is a point on a named plane; on a side each is a world point `[x, y, z]`.

Profiles join with `+` and `-` like pieces, when they are on the same plane: a tube profile is `circle(YZ, r=5) - circle(YZ, r=4)`.
*(implemented)* Text cannot be joined; it can only be extruded.

### 8.3 From profile to piece

| Call | Meaning |
|---|---|
| `extrude(profile, length, taper=0)` | positive length grows out of a side (or toward the named plane's positive axis); negative goes in *(implemented)* |
| `revolve(profile, axis=Z, angle=360, about=[0,0,0])` | the axis is a world axis through `about` *(implemented)* |
| `sweep(profile, path=[point, ...])` | along a polyline; corners are mitred *(implemented)* |
| `loft(profile, profile, ..., ruled=False)` | blend between profiles on parallel planes *(implemented)* |

On a side, positive emboss and negative engrave follow from the same rule:

```python
labelled = cube + extrude(text(cube.top, "TOP", size=6), 1)     # raised 1 mm
engraved = cube - extrude(text(cube.top, "TOP", size=6), -1)    # cut 1 mm in
```

## 9. Features

| Call | Meaning |
|---|---|
| `drill(side, d=, at=point or [points], depth=through)` | round cutters going into `side` (`plate.top`). The side sets the coordinate on its own axis, so `at=corners` takes the same 3D points used to place standoffs; `through` is the whole piece; no `at` is the face centre *(implemented)* |
| `fillet(p, r=, edges=all)` | round edges *(implemented)* |
| `chamfer(p, d=, edges=all)` | bevel edges *(implemented)* |
| `shell(p, t=, open=[side, ...])` | hollow to wall `t`, leaving the listed sides open; none listed makes a closed hollow *(implemented)* |
| `offset(p, d)` | grow the piece by `d` on every surface (negative shrinks): clearance envelopes, thickened skins; convex edges round off *(implemented)* |
| `hull(p, q, ...)` | convex hull *(implemented)* |

**A feature returns a piece; `+ - &` stay the only joins:** `plate - drill(plate.top, d=3)`. Its
input is unchanged, so `outside` and `fillet(outside, ...)` both stay available.

**A side used as a surface must be a real flat face.** `drill(bracket.top, ...)` on a tilted bracket
is an error, not a hole in the wrong place, because a tilted piece's `top` is only its bounding box.
Make the feature before tilting, or place it with a mark. *(implemented)*

Pockets, bosses and notches need no word of their own: a notch is a `box()` by its sides, and a
pocket is `extrude(rect(plate.top, ...), -depth)`. Hardware holes (counterbore, countersink, heat-set
insert pocket) are to be `std/` components that export a cutter piece with an `entry` mark, not
primitives (`top` is a side word, so it cannot be the mark's name).

## 10. Edge selectors

| Selector | Edges |
|---|---|
| `all` | every edge |
| `top`, `left`, ... (any side word) | edges at that side of the piece (the topmost, the leftmost, ...) |
| `vertical` | edges parallel to the vertical |
| `parallel(X)` | edges parallel to a world axis |
| `circles` | circular edges |
| `where(a, b)` | edges where two pieces meet: the seam of a join (`where(hub, plate)`) or the rim of a cut (`where(bore, body)`) |
| `a & b` | edges matching both, e.g. `circles & top`, `where(bore, body) & top` |

*(implemented)* A selector that matches no edges is an error, and so is a piece passed where a
selector is expected (a piece named `top` used as `edges=top`).

**`where(a, b)` names an edge by the pieces that make it**, so a fillet says what it rounds instead
of which way the edge faces: `fillet(plate + hub, r=3, edges=where(hub, plate))` blends the hub into
the plate and touches no other edge. An edge qualifies when, just around it, the inside of `a` and
the inside of `b` both change and do not coincide. So the order does not matter, either piece may be
the joined result (`where(bore, bored)` is the same rim as `where(bore, body)`), and edges the two
pieces share are left out: a flush outer corner, or a label cut into a face they have in common.
Tested on straight, circular and saddle seams (a pipe tee), a seam split by a later cut, and a
sphere sunk into a plate. A cut's inner corners (the vertical edges inside a notch) lie on the
cutter alone, so `where()` does not reach them; that waits for a model that needs it.

## 11. Components

```python
standoff = use("std/hardware/m3_standoff.tiacad", height=10).standoff
legs = use("./leg.tiacad", length=120)
table = top + legs.leg
```

`use(path, **parameters)` builds another model with those parameter overrides and returns its public
names. *(implemented)* A component is a value: use it once, then place and copy it like any piece.
This replaces one import per instance. A namespace's names include its own `use()` namespaces, so
`fc.bin_a.sticker_bin` reaches into a component of a component (today's `fit_check_clearance.yaml`
does this).

**A component's interface is its public names and its marks.** Mark the places a user attaches to
(hole tops, mounting faces, shaft ends) so callers write `place(part, mount=...)` instead of
re-deriving the component's internal coordinates. Names starting `_` are private and `use()` refuses
them. **Pass a component's own numbers into another**, instead of a comment saying they must match:
the fit check passes the bin's wall into the clip, `use("clip.tiacad", wall=bins.wall)`. Changing a
component's mark is a breaking change to every model that uses it, so the `std/` library documents
its marks next to its parameters. Paths: `std/...` for the bundled library, `./` or `../` for files
relative to the model, `github:user/repo/path@branch` for remote files (cached, as today).

## 12. Output

```python
export(tray, color="blue")
export(inlay, color="white", material="pla")
```

- `export(piece, ...)` names what `tiacad build` writes. Several exports go into one 3MF as
  separate objects, with their colours and materials. A single export is the default part.
  `-p NAME` builds any name instead.
- `color=` takes a name (`"blue"`), a hex string (`"#0066CC"`) or `[r, g, b]` / `[r, g, b, a]`.
  `material=` takes a name from the materials library (`"aluminum"`, `"abs-black"`, ...). A palette
  is just names: `brand_blue = "#0066CC"`.
- **Assemblies are checked.** Two exported pieces that share volume fail the contract, since both
  would be made in the same place. A deliberate overlap is declared:
  `export(screw, plate, may_overlap=[["screw", "plate"]])`. *(implemented)* Pieces that touch no
  other are not reported: parts are often exported side by side to be printed. State what must meet
  with `expect(touching(a, b))`.

## 13. Contracts

```python
expect(tray, bbox=[78.5, 46.5, 50.8], volume=72730.3, solids=1, watertight=True,
       thickness_min=0.8)
expect(arm_up, top=54.58, front=-89.8)        # where it is, not only how big
```

`expect(piece, ...)` sits beside what it checks, and a file may have several. Keys: `volume`,
`volume_tol`, `bbox`, `solids`, `watertight`, `thickness_min`, `tol`, and the side and centre words `left right
front back bottom top cx cy cz`, which check where that side of the piece is. **Write literal
numbers**, never expressions over the model's own parameters: a contract computed from the formulas
it checks passes whatever those formulas do (TCAD-12). **An unknown key is an error**, with the
version 2 word for version 1 keys (`z1` answers "did you mean 'top'?"), because an unchecked key
would pass by checking nothing. *(implemented)*

**Every exported piece is checked with no `expect` needed:** it is a valid solid with volume above
zero, it has no membrane or slit thinner than 0.05 mm (opposite-facing flat faces that overlap; a
cutter 1 µm short of a face leaves one), it has no closed void sealed inside (a cutter placed
entirely within the part), and it is one solid unless an `expect` gives `solids=`.
`solids=` takes a count or a range, `solids=[1, 3]`, for a piece whose count follows a parameter (a
number's digits). A join whose result is empty (`a & b` with no shared volume, or a cut that removes
everything) is an error at its line. *(implemented, TCAD-42)*

**Some things build but are probably mistakes, and `verify` warns about them** without failing: a cut
that removes nothing, an addition already inside the part, a later cut that removes all of an
earlier addition (`body + rib - cavity` where the cavity covers the rib), and an `expect` whose
numbers come from the model's own parameters. *(implemented)*

**Side words catch what sizes cannot.** A part turned the wrong way keeps its bounding-box size, its
volume and its relations: an arm tilted down instead of up passed every other check, and was hidden
inside the assembly's overall box by the plate. `expect(arm_up, top=54.58)` fails it.

**A surface fact is checked with a probe.** A height at a point (a ramp's angle, a floor's
thickness at one place) is the `top` of the part intersected with a thin column there, so it is
checked independently of the volume formula:

```python
probe = ramp & box(cx=5, width=0.2, cy=25, depth=0.2, bottom=0, top=100)
expect(probe, top=9.099)                 # a 20 degree ramp is 9.099 high at y = 25
```

**Relations between pieces** are written as a check inside `expect`. They carry over the YAML
format's `relations:` and `no_overlap:` contract keys (`testing/contracts.py`):

```python
expect(coaxial(bolt_in, hole))                        # axes on one line (pieces with start/end marks)
expect(touching(pcb, standoffs))                      # the solids touch: 0 apart
expect(clearance(divider, bin), min=0.2, max=0.2)     # true minimum distance between solids
expect(no_overlap(bolt_in, bracket))                  # no shared volume
```

**Holes are checked from the finished geometry**, not from how the model made them:

```python
expect(holes_in(flange, d=6.5, through=True, at=[[30, 0, 0], [0, 30, 0], [-30, 0, 0], [0, -30, 0]]))
expect(holes_in(base, d=8, count=2, through=False, depth=2.5, open=top))      # counterbores, cut from the top
```

`holes_in(piece, d=, count=, at=, through=, depth=, along=, open=, tol=0.1)` finds every hole of diameter
`d`: cylindrical faces whose surface faces their own axis and wraps the full 360°, so a rounded
inside corner is not a hole and a hole made by `drill`, by subtracting a cylinder or by a revolve is
found alike. `at` lists points the axes pass through (the coordinate along the axis is ignored, as
for `drill`); `count` defaults to the number of points, and with neither there must be at least one. `depth` and `open`
describe a blind hole, so a hole that goes through fails them. *Through* means a rod just under `d` along
the whole axis meets no material, so a counterbore is blind and its pilot hole through. `open=top`
says which face a blind hole is cut from: a counterbore on the wrong face has the same size, volume
and axis, and only this catches it. A failure
lists every hole found. On the flange golden it catches a bolt circle's diameter used as its radius
and cutters 1 mm short, neither of which changes the outside box or fails any other check.
*(implemented)*

`cylinders_in(piece, d=, count=, length=, at=, along=, tol=0.1)` is the same for outward cylinders: a
pin's or shaft's sections, a hub, a disc's rim. With neither `count` nor `at` it expects exactly one.
Faces on one axis with one diameter are one cylinder only where they meet along the axis, so a
stepped shaft's two bearing seats are two (`expect(cylinders_in(shaft, d=30, length=20, count=2))`),
and a cross hole through a tube is two holes, one per wall. *(implemented)*

Prefer relations to numbers: `expect(touching(pcb, standoffs))` states what was meant, while
`volume=9600` is a number copied from a build. `tol=` overrides the default tolerance (0.1 mm for
lengths and positions), and `volume_tol=` the one for `volume=`, in mm³ (default 1% of the expected
value, never below 1 mm³). A relation is only
valid inside `expect`; binding one to a name is an error. *(implemented; on the tilted bolted
bracket a 0.5 mm off-axis bolt, a shaft wider than its hole and a bolt shifted 1 mm all fail, and
the correct one passes)*

## 14. Errors

Every error names the file and line. Examples from `language_prototype/v2/negative/`:

```
n01_mark_typo.tiacad:2: place(): 'fot' is not a side, centre or mark of this piece; did you mean 'foot'? (its marks: foot)
n02_shadowed_function.tiacad:2: 'tilt' is your name (line 1), so the built-in tilt() can't be used in this file; rename yours
n05_v1_size.tiacad:1: box() has no 'size'; write width=, depth=, height= (left to right, front to back, bottom to top)
n09_v1_bounds.tiacad:2: a piece has no '.z1'; write .top
n14_old_rotate.tiacad:1: unknown function 'rotate'; write tilt(p, toward=back, by=10) leans the top; turn(p, toward=right, by=90) spins about the vertical
n16_feature_on_tilted_side.tiacad:3: drill(): this piece has no flat face on its top side (is it tilted or rounded there?); make the feature before tilting, or place it with a mark
n19_point_off_the_side.tiacad:2: the point [0.0, 0.0, 0.0] is not on this top side (z = 15); use the side itself as the z coordinate (piece.top)
n20_expect_unknown_key.tiacad:2: expect() has no ['z1']; did you mean 'top'?; it takes [...]
m.tiacad:2: fillet: r=20 is too large for these edges; the largest that works here is about r=4.92. Use that or less, ...
m.tiacad:2: fillet() needs r=; it takes piece, r, edges (tiacad help fillet)
m.tiacad:1: box(): width needs a number above 0, got '20'
```

Every argument is checked for presence and kind before the call (`ARG_KINDS` in `evaluator.py`, the
table `tiacad help` prints from), and a keyword given twice is an error. A failure inside the
geometry kernel names the line and the call, and says what usually causes it
for that call (`fillet`, `chamfer`, `shell`, `offset`, `loft`, `sweep`, `revolve`, the joins).
A keyword hint names a keyword the function takes: `ring(axis=)` answers `along=`, `row(axis=)`
answers `toward=`.

Words an agent brings from version 1, OpenSCAD or CadQuery (`size=`, `.z1`, `rotate`, `translate`,
`difference`, `cube`, `linear_extrude`, `face`, `flush`, ...) each answer with the form to write.
Python's own syntax errors are reported in this form too, not as Python tracebacks.

## 15. Not in the language

| Left out | Instead | Why |
|---|---|---|
| Loops, `if`, functions, `import` | `row()`, `ring()`, `copies()`, parameters, `use()` | rule 9; add only when a real model needs it |
| Indexing `p[0]` | `.x .y .z` | readable, checkable |
| Reassigning a name | a new name | rule 1 |
| Signed axes (`+Z`, `-Y`) and `rotate` | side words, `tilt`, `turn` | rules 4 and 6 |
| Orienting a part to a face of a rotated part | marks for position, `tilt`/`turn` for orientation | no current model needs it; first candidate for a later version (`attach`) |
| Constraint solving | `place()` | every existing constraint is an axis-aligned relation |
| Sketches as a separate section | profiles as values | one kind of thing: a named value |

Designed but waiting for a model that needs them (goals, "Judging a proposed feature"): conditional
composition (`a if flag else nothing`), declared parameters and pieces passed into components, a
`grid()` with labelled counts, `std/` hardware cutters. See
[TIACAD_LANGUAGE_V2.md](TIACAD_LANGUAGE_V2.md) section 9.

## 16. Mapping from the YAML format

| YAML today | New language |
|---|---|
| `parameters:` | top-level names |
| `parts:` with `primitive:` | `box(...)`, `cylinder(...)`, ... |
| `size: [x, y, z]` + `origin:` (four origin modes) | `width`/`depth`/`height` and side words, two per axis |
| `parameters:` vs top-level dimensions | labelled keyword arguments only |
| `type: boolean` + `operation:` + `base`/`subtract`/`inputs` | `+`, `-`, `&` |
| `type: transform`, part `translate:`/`transforms:` | `place`, `move`, `tilt`, `turn` |
| `references:`/`anchors:`, auto anchors (`face_top`) | sides (`.top`), marks (`mark()`) |
| auto axes (`axis_z`) of cylinders | the `start`/`end` marks |
| `face_front` (+Y) | `.front`, which is −Y |
| `constraints:` | `place()` |
| `type: pattern` (linear, circular, grid), `{pattern: name}` | `row()`, `ring()`, `copies()`; the result is one piece |
| `sketches:` + `type: extrude/revolve/sweep/loft` | profile values + `extrude`/`revolve`/`sweep`/`loft` |
| `reverse: true`, `direction:` | negative length |
| `type: finishing` + `finish:` | `fillet`, `chamfer`, `shell` |
| holes as cylinders subtracted | `drill(side, d=, at=)` |
| `type: text` (on a face) | `extrude(text(p.front, ...), ±depth)` |
| `type: gusset` | `extrude(polygon(...), t)` |
| `type: mirror` + `merge:` | `p + mirror(p, ...)` |
| `colors:`, part `color:`/`material:`/`appearance:` | names, and `export(..., color=, material=)` |
| `imports:` (one per instance) | `use()` once, then place and copy |
| `export: default_part` | `export(...)` |
| `expect:` | `expect(...)` statements |
| `expect: relations:` (`flush`, `coaxial`, `clearance`), `no_overlap:` | `expect(touching(...))`, `expect(coaxial(...))`, ... |
| `metadata:` | the first-line string |
| `${...}` and its quoting | plain expressions |

## 17. Command line

The commands stay: `build`, `check`, `verify`, `section`, `render`, `audit`, `watch`, `debug`,
`validate-geometry`. Changes:

- `-p NAME` accepts any name in the file, not only exported ones.
- `--set NAME=VALUE` overrides a parameter (section 4).
- `measure` takes two piece names or points instead of named references.
- `validate` checks syntax and names without building.
- `describe FILE -p NAME [--json]` describes a piece in words: sides, size, centre, volume, solids,
  marks; for a join, what each step removed or added and which sides of the part a cutter reached
  (a cutter that removes nothing, an addition inside the part and one that floats are flagged); and
  whether it touches, overlaps or clears the other exported pieces outside its own lineage. It lists
  the piece's holes (diameter, through or blind and how deep, which way, where the axis runs) and
  flags a cut that seals a void inside the part.
  *(implemented, TCAD-41; on the pcb golden it showed the screws ending 0.5 mm inside a PCB with no
  holes, which none of its six contracts checks)*

## 18. Evidence

Twenty-three models were written in this language and built by the prototype, against today's builds:

| Model | Today -> new (tokens) | Result |
|---|---|---|
| Rim tray | 963 -> 581 | volume 72,730.318 exact |
| Sticker bin | 298 -> 221 | 80,107.904 exact |
| Bolt-circle plate | 214 -> 125 | 168,354.116 exact |
| Duck call (revolve, fillet, chamfer) | 533 -> 322 | 7,471.65 exact |
| Guitar hanger (rotation) | 459 -> 222 | exact; assembly check finds its layout bug |
| PCB assembly (components) | 541 -> 216 | rebuilt correctly; today's file is wrong (TCAD-37) |
| Loft | | 5,371.429 exact |
| Hull | | 40,768.794 exact |
| Text on three faces | | volume exact; labels on their faces (today's hang off the cube, TCAD-37) |
| Bent pipe (sweep) | | valid 565.487 mm³ pipe; today's builds an empty solid |
| Bolted bracket (component, marks, relations), tilted 30° | | bracket 6,973.805 exact; bolt seated by mark; 4 relation checks pass, and the 3 broken variants fail |
| Sticker drawer fit check (`fit_check` + `fit_check_clearance`: 3 marked components, 4 instances) | 136 lines -> 20 | assembly 167,338.608 exact; 4 `no_overlap` and 3 designed clearances (0.2, 0.15, 0.15) pass. The divider is seated with `to=bin_a.slot1` instead of `wall - slot_d + (bin_w - 2*wall + 2*slot_d - div_w) / 2` |
| LEGO 1x2 brick (patterns, cone chamfers, tubes) | 270 lines -> 30 | built upright as its comments describe; today's YAML builds it on its side (TCAD-37) |
| Shapes (cone, torus, ellipse, ngon, slot, path with an arc, shell open and closed, offset out and in) | | all 11 volumes match hand calculations |
| Constraints, units, M3 standoff and screw | | as specified |

## 19. Decisions

**Version 1 (Scott, 2026-12-07): all six accepted as recommended.** Each keeps its reasoning; two
were later changed by version 2, as marked.

1. **Profile `center=` on a face plane.** Version 1 made coordinates relative to the face centre.
   **Reversed by version 2** (decision 3 there): positions on a side are world points, and the
   point's coordinate on the side's axis is checked, so marks and corner lists work unchanged on
   faces and nothing mirrors on the back or bottom face. The cost: a label is written
   `center=[shelf.cx, y, shelf.top]` instead of `center=[-30, 0]`.
2. **`shell(open=...)` with separate wall and floor thickness** (TCAD-31). OCCT supports one
   thickness. *Kept: one thickness for `shell`.* A box hollowed with different floor and wall is
   `inset()` (section 6.1), which version 2 added for the four models that do it.
3. **Sides of rotated pieces** are of axis-aligned boxes, so they grow under rotation. That is
   correct for "what does it touch", but `place()` on a rotated piece can surprise. *Kept and
   documented;* marks (7.1) are the tool for rotated parts, and a feature on a tilted side is an
   error (section 9).
4. **`std/` hardware models keep descriptive names** (`standoff`, `shaft`), plus documented marks
   (section 11). One component may export several useful pieces (a screw and its clearance cutter).
5. **A union keeps only the left operand's marks.** It matches reading `a - b + c` as "a, changed",
   and re-marking is one line.
6. **`place(p, p.foot, to=...)` named the piece twice.** **Replaced by version 2:**
   `place(p, foot=bin.slot1)`, the keyword checked against the piece's sides and marks.

**Version 2 (Scott, 2026-12-07): all seven accepted as recommended**
([TIACAD_LANGUAGE_V2.md](TIACAD_LANGUAGE_V2.md) section 10, with the reasoning and confidence for
each): front means −Y; functions and named steps, not chaining; world points on sides; `tilt` and
`turn` replace `rotate`; built-in words may be reused as names; `inset()` takes thicknesses; side
words as `expect` keys, and unknown `expect` keys are errors.

## 20. Implementation plan

### 20.1 What stays and what is replaced

The YAML parser is one of two layers. About 37 modules outside `tiacad_core/parser/` (the CLI
commands, `watcher.py`, `debug_bundle.py`, `testing/contracts.py`, `testing/differential.py`,
`visual/trust_renderer.py`, `dag/`, and scripts such as `tray_batch.py`, `trust_render.py` and
`validate_examples.py`) read a `TiaCADDocument` or YAML directly. So the new front end produces a
**`TiaCADDocument`**, not just `Part`s:

| Field | From the new language |
|---|---|
| `parts` (registry) | every named piece, so `-p NAME`, `measure` and render work on any name |
| `parameters`, `metadata` | top-level literals; the first-line string |
| `export_config` | the `export(...)` statements, with colours and materials |
| `expect` | the `expect(...)` statements, including relations |
| `references` | marks, as named points, so `measure` and trust renders can show them |
| `graph` | the name dependency graph, read straight from the AST (each name is defined once, so its inputs are the names its expression uses) |
| `line_tracker`, source text | line numbers from `ast`, for errors and trust-render annotations |
| `operations` | the YAML-shaped dict some callers read; those callers move to `parts` and `graph` in phase 1 |

**Stays:** `Part`/`PartRegistry`, the geometry backends (since removed, TCAD-85), exporters and 3MF colour handling, the
contract measurements, printability and section probes, validation rules, renders, the slicing
scripts. **Replaced:** `parser/` (about 10,200 lines of builders, resolvers and YAML line tracking)
and the YAML-only parts of `dag/graph_builder.py`.

### 20.2 Phases

Each phase ends with the full test suite green and the sticker-tray production path working.

0. **Finish the prototype.** *Done 2026-12-07:* `shell`, `path` (line/arc), `offset`, `slot`, `cone`,
   `torus`, `ngon` and `ellipse` match hand-computed volumes; `fit_check.yaml` (nested components,
   4 `no_overlap` pairs, 3 clearances) and `lego_brick_2x1.yaml` are goldens; section 19 is settled.
   It also showed that the built-in set must be fixed before version 1 (section 4).
1. **One loading seam.** Add `load_model(path, overrides) -> TiaCADDocument` that picks the front end
   by file content, and move every caller in 20.1 onto it, plus `parts`/`graph` instead of
   `operations`. No behaviour change; YAML still loads. This is what lets the two formats coexist
   during migration instead of a one-shot switch.
   *Done 2026-12-07:* `tiacad_core/loader.py` (`load_model`, `validate_model`, `detect_format`: the
   language is text that parses as Python with an assignment or an `export`/`expect` call; all 151
   models detect as YAML). `TiaCADDocument` moved to `tiacad_core/document.py` with
   `default_part_name()`, `consumed_part_names()` and a `dependencies` field a front end can fill.
   All CLI commands, `testing/`, `debug_bundle.py` and the scripts load through it; 2468 tests pass.
   **Left for phase 2:** `cli/_common.py`'s default part ignores `export`'s choice; the debug bundle's
   resolved-model snapshot, `testing/differential.py` and `contracts.discover_models_with_expect` read
   YAML directly. **Left for phase 4:** `watcher.py` and `dag/` (YAML import tracking and graph).
2. **Front end** in `tiacad_core/language/`: parser, checker, evaluator, built from `proto_c.py`'s
   structure. One function table drives keyword checking, did-you-mean errors and the generated
   reference. Contracts route the new relations to the existing `_check_clearance`/`_check_no_overlap`
   measurements. Its tests are the prototype goldens (volume, bbox, solids per model).
   *Done 2026-12-07:* `tiacad_core/language/` (`evaluator.py` from the prototype; `build_document()`
   makes every named piece a `Part`, sets `export_config` from `export()`, colours and materials into
   Part metadata, `dependencies` that count `a.z1`/`a.mark` as references, not inputs). `expect(...)`
   statements become a list in `doc.expect`; `testing/contracts.py` checks piece entries with the
   YAML engine's code and measures relations in the evaluator. `build`, `render`, `info`, `check`
   and `verify` work on language files; 31 front-end tests, 2499 in all.
   *Finished 2026-12-31 (TCAD-50):* one 3MF holds several `export()`s, two exports that share volume fail, the
   reference is generated from the function table, and the debug bundle and the differential tester
   (`testing/differential_language.py`) work on language files.
   *Version 2 vocabulary ported 2026-12-07 (TCAD-40):* `evaluator.py` now speaks sections 5 to 10
   and 13; `proto_v2.py` was removed, its 21 models in `language_prototype/v2/` are the goldens
   (volumes against version 1 or by hand, every contract) and its 21 negative models the error
   tests, until phase 5 moves them. Side-word `expect` keys are checked in `testing/contracts.py`.
   The version 1 `.tcad` prototypes and `proto_c.py` stay as the frozen record of version 1.
3. **Production first.** Convert `sticker_tray_numbered.yaml` and `sticker_tray_rim.yaml` (which
   becomes one tray model, closing TCAD-36). `tray_batch.py` builds `-p sticker_tray` and
   `-p number_inlay` with `--set number=N`, so those names and that parameter are its interface and
   must not change. Accept when a batch of trays matches today's STLs by volume and bbox.
   *Done 2026-12-07:* [sticker_tray_numbered.tiacad](../../examples/sticker_drawer/sticker_tray_numbered.tiacad)
   is the one tray model (the rim design; Scott chose it from the tray 49 print, so the plain design
   went to git history rather than into a shared body). It builds the same solids as
   `sticker_tray_rim.yaml`: zero symmetric-difference volume for the tray and the inlay at numbers 1
   to 150 and with `inlay=`/`wall=` overrides. `tray_batch.py` builds it by default; trays 51-52
   re-run from it gave STLs with the same volume and bbox as the plate on the USB stick, and pass the
   wall check. Its contracts check the cavity to 0.1 mm (a wall change the 1% volume tolerance
   misses) and the number flush with the shelf. Both YAML trays and the prototype `v2/rim_tray.tiacad`
   are deleted; `tests/test_language/test_sticker_tray.py` holds the volumes and the CLI command.
   Also: `--set` on a piece name is now an error, and the determinism gate loads language files.
   **Decision gate.** After phase 3 the language is real and in production use for the trays, and
   new models can be written in it. Most of the 151 existing files are demos and tests nobody edits.
   Phases 4 to 7 are judged then, on how the language holds up in use: if it does, finish the
   migration and delete YAML (one way to say each thing); if it doesn't, the cost so far is a front
   end and a seam, and YAML still works.
4. **Incremental build** (TCAD-51). Build `watch`, `debug` and the build cache on the AST graph: an edit
   rebuilds the changed name and the names downstream of it.
5. **Converter and migration.** *Started 2026-12-08 (Scott's go after phase 3): census, converter design, acceptance and order in [LANGUAGE_MIGRATION.md](LANGUAGE_MIGRATION.md); acceptance tool `scripts/compare_models.py`.* A converter handles the mechanical majority (parameters, primitives,
   booleans, translates, patterns, sketches); the anchor, constraint and `align_to_face` demos and
   the TCAD-37 examples are rewritten by hand (TCAD-37 fixed, not carried over). Every file is
   accepted by the comparison harness: same volume and bbox as today, and its contracts pass. Then
   the 35 test files with inline YAML (`test_parser/` mostly retires with the parser; the rest are
   rewritten), and goldens are regenerated only where TCAD-37 changes geometry.
   *Paused 2026-12-10 behind an evaluation against build123d
   ([LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md](LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md) step D);
   resumed Scott, 2026-12-12, when Scott dropped the gate (TCAD-48 rejected).* Next: the converter (TCAD-44).
6. **Remove YAML.** Delete `parser/`, the YAML branch of `load_model`, `tiacad-schema.json` and
   `utils/yaml_context.py`. *Done 2027-01-01,* with `dag/`, the spatial resolver, the sketch classes and the validation rules that read YAML
   operations. Keep a one-release `tiacad convert` command for anyone with private YAML
   models.
7. **Docs** (TCAD-52). *Done 2026-12-21:* `docs/user/LANGUAGE_REFERENCE.md` is generated from
   `tiacad_core/language/reference.py` and the function table (tests build every example and fail when
   it is out of date), and is also `tiacad help`. TUTORIAL and GLOSSARY are rewritten, EXAMPLES_GUIDE
   became `examples/README.md` and `examples/language/README.md`, and 18 goldens moved to
   `examples/language/`. This spec stays as the rules and reasons. YAML_REFERENCE went to the archive with phase 6.

### 20.3 Risks

- **Scope.** Phases 1 to 5 are the bulk, and the converter is easy to over-build; hand rewrites are
  cheaper for anything a converter can't do in an afternoon.
- **Hidden YAML coupling.** Phase 1 finds it before anything breaks, which is why it comes first.
- **Speed.** Every name is built eagerly. The rim tray builds in seconds; if a large model is slow,
  build only what exports, expects and `-p` need.
- **Breaking public users.** The repo is public; the `convert` command and a CHANGELOG milestone
  cover anyone outside.
