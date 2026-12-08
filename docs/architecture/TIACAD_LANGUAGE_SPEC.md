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

**Status: draft, partly implemented (2026-12-07).** `tiacad` reads language files through
`tiacad_core/language/` (phases 1-2 of section 20); YAML still works, and
[YAML_REFERENCE.md](../user/YAML_REFERENCE.md) describes it. **What the language is for, who it
serves and how features are judged: [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md); read it
first.** **A second vocabulary (side words, labelled sizes, `tilt`/`turn`, `drill`) is proposed and
prototyped in [TIACAD_LANGUAGE_V2.md](TIACAD_LANGUAGE_V2.md); once its decisions are taken it
replaces sections 6 to 10 here, and phase 3 waits for it.** The measurements behind this design are in
[LANGUAGE_SIMPLIFICATION_2026-12-07.md](LANGUAGE_SIMPLIFICATION_2026-12-07.md). Every feature
marked *(prototyped)* runs in [language_prototype/proto_c.py](language_prototype/proto_c.py) and
was checked against today's YAML builds.

## 1. Design rules

These rules carry out the goals in [TIACAD_LANGUAGE_GOALS.md](TIACAD_LANGUAGE_GOALS.md) (goal
numbers in brackets). A feature that breaks one needs a strong reason.

1. **One name, one thing.** A piece is named once and never changes meaning. Any name can be built
   and viewed on its own (`tiacad build file.tiacad -p rim`). [3, 5]
2. **Joins read like the description.** `tray = outer - cavity + ramp` is built left to right, so
   order is visible on one line. [1, 5]
3. **Place things by what they touch.** Built geometry can be asked where it is (`cavity.y0`), and
   `place()` sets those same bounds. Absolute coordinates are for the first piece, not every piece.
   [1, 2]
4. **One way to say each thing.** [6]
5. **Nothing is silently misread.** Every name, function and keyword is checked before anything is
   built; an error gives the line and the closest valid spelling. [4, 6]
6. **Restricted and checkable.** A model is not a program: no loops, no functions, no imports of
   code. Nothing in the file is executed. Contracts live in the file. [2, 6]

## 2. A complete model

```python
"""Sticker tray, numbered, 1.0 mm walls with a stiffening rim."""   # description

W = 78.5            # X, outside
L = 46.5            # Y, outside
H = 50.8            # Z
wall = 1.0
floor = 2.0
rim_lip = 1.0
tab_w = 40.0
cut_x0 = (W - tab_w) / 2
number = "49"

outer  = box(min=[0, 0, 0], max=[W, L, H])
cavity = box(min=[wall, wall, floor], max=[W - wall, L - wall, H])
ramp   = extrude(polygon(YZ, [wall, 1], [wall, floor], [L - wall, 32], [L - wall, 1]), W)
notch  = box(min=[cut_x0, -1, 14], max=[cut_x0 + tab_w, cavity.y0 + rim_lip + 1, H + 1])
inlay  = extrude(text(face(outer, -Y), number, size=9, center=[-30, 0]), -0.6)   # into the front wall

tray = outer - cavity + ramp - notch - inlay

expect(tray, bbox=[78.5, 46.5, 50.8], solids=1)
export(tray, color="blue")
export(inlay, color="white")
```

## 3. Files and syntax

- **Extension:** `.tiacad`. (Today's 26 `examples/validation/*.tiacad` files are YAML; they are
  converted with everything else, so the extension is free once migration ends.)
- **Syntax** is a subset of Python's expression grammar, parsed with Python's `ast` module. Python
  supplies line and column numbers; TiaCAD rejects every construct not listed here, with a message
  naming it (`For is not part of the language`).
- **Statements:** an assignment `name = expression`; `export(...)`; `expect(...)`; and an optional
  string on the first line, which becomes the model's description.
- **Booleans** are `True` and `False`.
- **Comments** start with `#`. A long expression continues inside parentheses or brackets.
- **Units:** a number may carry `mm`, `cm`, `in` or `ft` with no space (`9.5in`, `0.016in`). It is
  converted to millimetres before parsing. A bare number is millimetres. *(prototyped)*
- **Angles** are degrees everywhere, including `sin`/`cos`/`tan` and their inverses.
- **Reserved:** Python keywords (`from`, `in`, `for`, `lambda`, ...) cannot be names or keyword
  arguments. That is why boxes use `min=`/`max=`, not `from=`/`to=`.

## 4. Names

- A name is defined exactly once, before it is used. Redefining it is an error that gives the first
  line. *(prototyped)* File order is therefore build order.
- **Parameters** are top-level names bound to a number or string literal. They can be overridden
  with `--set NAME=VALUE` on the command line and as keyword arguments to `use()`. An override of a
  name that isn't defined is an error. *(prototyped)*
- **Built-in names** (functions, `X`/`Y`/`Z`, `XY`/`XZ`/`YZ`, `all`, `circles`, `pi`) cannot be
  rebound. *(prototyped)* So **adding a built-in later breaks every model that already uses that
  name**: adding `shell()` and `slot()` broke four prototype models (outer boxes called `shell`, a divider groove called `slot`). The
  built-in set is fixed before version 1, and a later addition ships with a converter rename.
  The outer box of a hollow part is conventionally `outer`.
- Names starting with `_` are helpers: they build and can be inspected, but `tiacad check` does not
  list them.

## 5. Values

| Kind | Written | Notes |
|---|---|---|
| Number | `12`, `0.5`, `9.5in`, `W / 2` | |
| String | `"49"`, `"Liberation Sans"` | |
| Point | `[x, y, z]`, `point(x, y, z)`, `piece.center` | `+`/`-` work element by element; `*` and `/` by a number; `.x .y .z` read a component. Indexing (`p[0]`) is an error that suggests `.x`. *(prototyped)* |
| Mark | `bracket.hole_top`, `bolt.base` | a named point carried by a piece; reads as a point (section 7.1) *(prototyped)* |
| Axis | `X`, `+Y`, `-Z` | a direction; also an edge selector (section 10) |
| Plane | `XY`, `XZ`, `YZ`, `face(piece, side)` | where a profile is drawn (section 8) |
| Profile | `rect(...)`, `circle(...)`, ... | a 2D region; joins with `+` and `-` |
| Piece | `box(...)`, a join, ... | a solid, or several solids treated as one |
| Namespace | `use("file.tiacad")` | the names of another model |

Mixing a piece and a number in arithmetic is an error. *(prototyped)*

## 6. Pieces and joins

### 6.1 Primitives

| Call | Meaning |
|---|---|
| `box(min=[x0,y0,z0], max=[x1,y1,z1])` | a box between two corners *(prototyped)* |
| `box(size=[w,l,h], center=[x,y,z])` | a box by size; `size=20` is a cube; `center` defaults to the origin *(prototyped)* |
| `cylinder(d= or r=, length=, axis=Z, base= or center=)` | `base` is the centre of the start face; the cylinder grows toward +axis *(prototyped)* |
| `cone(d1=, d2=, length=, axis=Z, base= or center=)` | `d2=0` for a point; marked `base` and `top` *(prototyped)* |
| `sphere(d= or r=, center=)` | *(prototyped)* |
| `torus(major=, minor=, center=)` | lies in XY *(prototyped)* |

Every size is labelled. There is no positional `[x, y, z]` size whose axis order must be
remembered except `size=`, which is always X, Y, Z. A plate that should lie flat is written
`box(size=[100, 80, 5])` and reads as such.

### 6.2 Bounds

Every piece answers, from its bounding box:

| Attribute | Value |
|---|---|
| `.x0 .x1 .y0 .y1 .z0 .z1` | minimum and maximum on each axis |
| `.cx .cy .cz` | centre on each axis |
| `.w .l .h` | extent along X, Y, Z |
| `.center .min .max` | points |

*(prototyped)* Bounds are of the piece as built, so `hollow.z1` is the top of the hollowed shape,
including anything joined to it. A piece also answers its marks by name (section 7.1).

### 6.3 Joins

| Operator | Meaning |
|---|---|
| `a + b` | union |
| `a - b` | subtract `b` from `a` |
| `a & b` | intersection |

*(prototyped)* Joins read left to right: `a - b + c` is `(a - b) + c`. **`&` binds more tightly than
`+` and `-`** (Python's precedence), so write `a - (b & c)` with parentheses whenever `&` is mixed
with other operators. `tiacad check` warns when a subtract removes all of a piece that an earlier
`+` in the same expression added (TCAD-30).

Joins of pieces that only touch (share a face) fuse into one solid; no overlap allowance is needed.
*(prototyped: the rim tray's touching rim and ribs fused with no 0.2 mm overlaps)*

## 7. Placement

| Call | Meaning |
|---|---|
| `move(p, x=, y=, z=)` or `move(p, by=point)` | translate *(prototyped)* |
| `place(p, x0= or x1= or cx=, y0= or y1= or cy=, z0= or z1= or cz=)` | move so the named bounds land on these values; at most one per axis; axes not named stay *(prototyped)* |
| `place(p, point, to=target)` | move so `point` (usually one of `p`'s marks) lands on `target` (usually another piece's mark) *(prototyped)* |
| `rotate(p, x= or y= or z=angle, about=point)` | rotate about one world axis; `about` defaults to the piece's own centre *(prototyped)* |
| `mirror(p, x= or y= or z=value)` | the reflection only, across the plane x=value (or y, z). Keep both with `p + mirror(p, x=...)` *(prototyped)* |
| `copies(p, count=, step=point)` | a row: `count` copies, each `step` further *(prototyped)* |
| `copies(p, count=, around=axis, center=point)` | a ring, evenly spaced *(prototyped)* |
| `copies(p, at=[point, ...])` | one copy offset by each point *(prototyped)* |

`place()` writes bounds with the same names that read them. The common relations are one line each:

```python
shelf  = place(box(size=[30, 30, 4]), z0=base.z1)                # flush: bottom on base top
raised = place(box(size=[30, 30, 4]), z0=base.z1 + 5)            # offset
pin    = place(cylinder(d=6, length=20), cx=base.cx, cy=base.cy) # coaxial
pcb    = place(board, cx=0, cy=0, z0=standoffs.z1)               # stacked
```

These replace the `constraints:` section (flush, offset, coaxial and tangent, all axis-aligned in
every existing use), named reference points and `align_to_face`. Bounds are axis-aligned, so once a
part is rotated they describe its box, not its faces; marks (7.1) cover that case for positions.
Matching orientation to a face of a rotated part is out of scope for the first version (section 15).

### 7.1 Marks: points that travel with a piece *(prototyped)*

Bounds answer "where is this piece's box". Reusable parts also need "where is *this hole*", and the
answer has to survive the part being moved, rotated or mirrored by whoever uses it. A mark is a
named point attached to a piece:

```python
# bracket_part.tiacad: the component names its attachment point
body    = box(size=[30, 30, 8])
hole    = cylinder(d=6, length=12)
bracket = mark(body - hole, hole_top=[0, 0, body.z1])

# assembly.tiacad: tilt the bracket, then seat a bolt on its hole
parts   = use("bracket_part.tiacad")
bracket = rotate(parts.bracket, x=30, about=[0, 0, 0])
bolt    = rotate(head + shaft, x=30, about=[0, 0, 0])
bolt_in = place(bolt, bolt.base, to=bracket.hole_top)
expect(coaxial(bolt_in, rotate(parts.hole, x=30, about=[0, 0, 0])))
```

Rules:

- `mark(p, name=point, ...)` returns `p` with those marks added. A mark name may not be a bound name
  (`cx`, `z1`, ...) or repeat one `p` already has.
- `move`, `place`, `rotate`, `mirror`, `fillet`, `chamfer` and `shell` carry marks with the piece.
- **A join keeps the left operand's marks.** `a - b + c` is a changed `a`, so it answers `a`'s marks;
  `b`'s and `c`'s are dropped. To keep a mark from the right side, mark the result again.
- `copies()` keeps no marks, because every copy would carry the same names. Mark the result if needed.
- `cylinder` and `cone` are marked `base` and `top` (the centres of their end faces), which also
  gives them an axis for `coaxial()`.
- Reading a mark gives a point, which a later `move` of the piece does not change: `bolt.base` is
  where the base is *now*.

Marks give position, not orientation. A part rotated to meet an inclined face is still rotated by
an explicit `rotate`; `attach()` (section 15) is the later answer to that.

## 8. Profiles

A profile is a 2D region on a plane.

### 8.1 Planes

| Plane | Profile x, y map to | A positive extrude grows toward |
|---|---|---|
| `XY` | world X, Y | +Z |
| `YZ` | world Y, Z | +X |
| `XZ` | world X, Z | **+Y** |
| `face(p, side)` | across the face, seen from outside (y is up, or +Y on a top or bottom face) | out of the face |

Every named plane extrudes toward the positive third axis. This removes today's exception, where
`XZ` extruded toward -Y (TCAD-35). `at=` places a named plane along its third axis
(`rect(XY, ..., at=5)` sits at z = 5). `face(p, side)` is the bounding-box face of `p` on side `+Z`,
`-Y` and so on, with its origin at the face centre. *(prototyped)*

### 8.2 Shapes

| Call | Shape |
|---|---|
| `rect(plane, min=[x,y], max=[x,y])` or `rect(plane, center=, size=)` | *(prototyped)* |
| `circle(plane, d= or r=, center=)` | *(prototyped)* |
| `ellipse(plane, rx=, ry=, center=, rotation=)` | *(prototyped)* |
| `ngon(plane, sides=, d=, center=)` | regular polygon, `d` across corners *(prototyped)* |
| `slot(plane, start=[x,y], end=[x,y], d=)` | a stadium: two half-circles of diameter `d` joined by straight sides (slotted holes, cable passes) *(prototyped)* |
| `polygon(plane, [x,y], [x,y], ...)` | closed automatically *(prototyped)* |
| `path(plane, start=[x,y], line(to), arc(through, to), ...)` | lines and arcs, closed back to `start` *(prototyped)* |
| `text(plane, "string", size=, font=, style=, center=)` | *(prototyped)* |

Profiles join with `+` and `-` like pieces: a tube profile is `circle(YZ, r=5) - circle(YZ, r=4)`.
*(prototyped)* Text cannot be joined; it can only be extruded.

### 8.3 From profile to piece

| Call | Meaning |
|---|---|
| `extrude(profile, length, taper=0)` | positive length grows in the plane's extrude direction, negative the other way *(prototyped)* |
| `revolve(profile, axis=Z, angle=360, about=[0,0,0])` | the axis is a world axis through `about` *(prototyped)* |
| `sweep(profile, path=[point, ...])` | along a polyline; corners are mitred *(prototyped)* |
| `loft(profile, profile, ..., ruled=False)` | blend between profiles on parallel planes *(prototyped)* |

On a face, positive emboss and negative engrave follow from the same rule:

```python
labelled = cube + extrude(text(face(cube, +Z), "TOP", size=6), 1)    # raised 1 mm
engraved = cube - extrude(text(face(cube, +Z), "TOP", size=6), -1)   # cut 1 mm in
```

## 9. Features

| Call | Meaning |
|---|---|
| `fillet(p, r=, edges=all)` | round edges *(prototyped)* |
| `chamfer(p, d=, edges=all)` | bevel edges *(prototyped)* |
| `shell(p, t=, open=[side, ...])` | hollow to wall `t`, leaving the listed sides open; none listed makes a closed hollow *(prototyped)* |
| `offset(p, d)` | grow the piece by `d` on every surface (negative shrinks): clearance envelopes, thickened skins; convex edges round off *(prototyped)* |
| `hull(p, q, ...)` | convex hull *(prototyped)* |

Hardware holes (counterbore, countersink, heat-set insert pocket) are `std/` components that export
a cutter piece with a `top` mark, not primitives: `plate - place(m3.counterbore, m3.counterbore.top,
to=plate_hole)`.

A feature returns a new piece; its input is unchanged, so `outside` and `fillet(outside, ...)` both
stay available.

## 10. Edge selectors

| Selector | Edges |
|---|---|
| `all` | every edge |
| `+Z`, `-X`, ... | edges at that extreme of the piece (the topmost, the leftmost, ...) |
| `parallel(Z)` | edges parallel to an axis |
| `circles` | circular edges |
| `a & b` | edges matching both, e.g. `circles & +Z` |

*(prototyped)* A selector that matches no edges is an error. These cover every edge choice in the
current examples. A point-based selector (`near(point, r)`, TCAD-FIN-1) is the first addition if a
model needs one.

## 11. Components

```python
standoff = use("std/hardware/m3_standoff.tiacad", height=10).standoff
legs = use("./leg.tiacad", length=120)
table = top + legs.leg
```

`use(path, **parameters)` builds another model with those parameter overrides and returns its
names. *(prototyped)* A component is a value: use it once, then place and copy it like any piece.
This replaces one import per instance. A namespace's names include its own `use()` namespaces, so
`fc.bin_a.sticker_bin` reaches into a component of a component (today's `fit_check_clearance.yaml`
does this).

**A component's interface is its names and its marks.** Mark the places a user attaches to (hole
tops, mounting faces, shaft ends) so callers write `place(part, part.mount, to=...)` instead of
re-deriving the component's internal coordinates. Changing a component's mark is a breaking change
to every model that uses it, so the `std/` library documents its marks next to its parameters. Paths: `std/...` for the bundled library, `./` or `../` for
files relative to the model, `github:user/repo/path@branch` for remote files (cached, as today).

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
- **Assemblies are checked.** When several pieces are exported, `tiacad check` reports any piece that
  touches no other, and any two that overlap. A deliberate overlap is declared:
  `export(screw, plate, may_overlap=[["screw", "plate"]])`. *(prototyped: on today's guitar hanger
  it reports the beam lying entirely inside the plate)*

## 13. Contracts

```python
expect(tray, bbox=[78.5, 46.5, 50.8], volume=72730.3, solids=1, watertight=True,
       thickness_min=0.8)
```

`expect(piece, ...)` sits beside what it checks, and a file may have several. Keys: `volume`,
`bbox`, `solids`, `watertight`, `thickness_min`, `tol`. **Write literal numbers**, never
expressions over the model's own parameters: a contract computed from the formulas it checks passes
whatever those formulas do (TCAD-12). `tiacad check` warns when an `expect` value refers to a
parameter. *(volume, bbox and solids prototyped)*

**Relations between pieces** are written as a check inside `expect`. These carry over today's
`relations:` and `no_overlap:` contract keys (`testing/contracts.py`), which 11 models use,
including the sticker drawer's `fit_check.yaml` and `fit_check_clearance.yaml`:

```python
expect(coaxial(bolt_in, hole))                        # axes on one line (pieces with base/top marks)
expect(clearance(divider, bin), min=0.2, max=0.2)     # true minimum distance between solids
expect(clearance(bolt_in, bracket), max=0)            # touching
expect(no_overlap(bolt_in, bracket))                  # no shared volume
expect(flush(face(base, +Z), face(top, -Z), gap=0))   # two faces facing each other, gap apart
```

`tol=` overrides the default tolerance (0.01 mm for lengths, 0.5 mm³ for volumes). A relation is
only valid inside `expect`; binding one to a name is an error. `flush` uses `face()`, which is a
bounding-box face, so on rotated pieces use `coaxial`, `clearance` and `no_overlap` instead.
*(prototyped: all five; on the tilted bolted bracket a 0.5 mm off-axis bolt, a shaft wider than its
hole and a bolt shifted 1 mm all fail, and the correct one passes)*

## 14. Errors

Every error names the file and line. Examples from the prototype:

```
bin.tiacad:19: unknown name 'cavty'; did you mean 'cavity'?
bin.tiacad:17: copies() has no 'stepp'; did you mean 'step'?
bin.tiacad:19: cannot mix a piece and a number
bin.tiacad:2: 'a' is already defined (line 1)
bin.tiacad:2: For is not part of the language
guitar.tiacad:25: indexing is not part of the language; use .x, .y or .z on a point
model.tiacad:7: box min [5, 0, 0] must be below max [2, 1, 1] on every axis
```

Python's own syntax errors are reported in this form too, not as Python tracebacks.

## 15. Not in the language

| Left out | Instead | Why |
|---|---|---|
| Loops, `if`, functions, `import` | `copies()`, parameters, `use()` | rule 6; add only when a real model needs it |
| Indexing `p[0]` | `.x .y .z` | readable, checkable |
| Reassigning a name | a new name | rule 1 |
| Orienting a part to a face of a rotated part | marks for position, `rotate` for orientation | no current model needs it; first candidate for a later version (`attach(p, to=face(...))`) |
| Constraint solving | `place()` | every existing constraint is an axis-aligned relation |
| Sketches as a separate section | profiles as values | one kind of thing: a named value |

## 16. Mapping from the YAML format

| YAML today | New language |
|---|---|
| `parameters:` | top-level names |
| `parts:` with `primitive:` | `box(...)`, `cylinder(...)`, ... |
| `size:` + `origin:` (four origin modes) | `min`/`max`, or `size` + `center` |
| `parameters:` vs top-level dimensions | labelled keyword arguments only |
| `type: boolean` + `operation:` + `base`/`subtract`/`inputs` | `+`, `-`, `&` |
| `type: transform`, part `translate:`/`transforms:` | `move`, `rotate`, `place` |
| `references:`/`anchors:`, auto anchors (`face_top`) | bounds (`.z1`), `face(p, +Z)`, marks (`mark()`) |
| auto axes (`axis_z`) of cylinders | the `base`/`top` marks |
| `constraints:` | `place()` |
| `type: pattern` (linear, circular, grid), `{pattern: name}` | `copies()`; the result is one piece |
| `sketches:` + `type: extrude/revolve/sweep/loft` | profile values + `extrude`/`revolve`/`sweep`/`loft` |
| `reverse: true`, `direction:` | negative length |
| `type: finishing` + `finish:` | `fillet`, `chamfer`, `shell` |
| `type: text` (on a face) | `extrude(text(face(p, side), ...), ±depth)` |
| `type: gusset` | `extrude(polygon(...), t)` |
| `type: mirror` + `merge:` | `p + mirror(p, ...)` |
| `colors:`, part `color:`/`material:`/`appearance:` | names, and `export(..., color=, material=)` |
| `imports:` (one per instance) | `use()` once, then place and copy |
| `export: default_part` | `export(...)` |
| `expect:` | `expect(...)` statements |
| `expect: relations:` (`flush`, `coaxial`, `clearance`), `no_overlap:` | `expect(flush(...))`, `expect(coaxial(...))`, ... |
| `metadata:` | the first-line string |
| `${...}` and its quoting | plain expressions |

## 17. Command line

The commands stay: `build`, `check`, `verify`, `section`, `render`, `audit`, `watch`, `debug`,
`validate-geometry`. Changes:

- `-p NAME` accepts any name in the file, not only exported ones.
- `--set NAME=VALUE` overrides a parameter (section 4).
- `measure` takes two piece names or points instead of named references.
- `validate` checks syntax and names without building.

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

## 19. Open decisions

**All six accepted as recommended (Scott, 2026-12-07).** Each item keeps its reasoning.

1. **Profile `center=` on a face plane.** Coordinates are relative to the face centre. That reads
   well for labels but differs from named planes, whose origin is the world origin.
   *Recommend: keep the face centre.* Labels are the main use, and the rule is one sentence.
   *Reopened by [version 2](TIACAD_LANGUAGE_V2.md) (R7, decision 3): world points on every side,
   so nothing mirrors on the back or bottom face.*
2. **`shell(open=...)` with separate wall and floor thickness** (TCAD-31). OCCT supports one
   thickness; per-face thickness needs checking, or a container stays two boxes.
   *Recommend: one thickness in version 1.* `box - box` already says wall and floor plainly, as the
   rim tray shows.
3. **Bounds of rotated pieces** are axis-aligned boxes, so they grow under rotation. That is
   correct for "what does it touch", but `place()` on a rotated piece can surprise.
   *Recommend: keep it and document it;* marks (7.1) are the tool for rotated parts.
4. **Whether `std/` hardware models keep their names** (`standoff`, `shaft`) or each exports one
   conventional name (`part`).
   *Recommend: keep descriptive names,* plus documented marks (section 11). One component may
   export several useful pieces (a screw and its clearance cutter).
5. **What a union does with marks.** Keeping only the left operand's marks is predictable but drops
   the right side's. The alternative is to merge both and make a name clash an error.
   *Recommend: left only (as prototyped).* It matches reading `a - b + c` as "a, changed", and
   re-marking is one line.
6. **`place(p, p.foot, to=...)` names the piece twice.** The fit check needed an intermediate name
   (`new_divider = use(...).divider`) to avoid building a component twice in one line. A shorter
   form such as `place(p, mark="foot", to=...)` is possible.
   *Recommend: keep the explicit form in version 1;* it is ordinary values with no special rule,
   and the intermediate name reads well.
   *Answered in [version 2](TIACAD_LANGUAGE_V2.md) section 3.3: `place(p, foot=bin.slot1)`, the
   keyword checked against the piece's marks.*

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

**Stays:** `Part`/`PartRegistry`, the geometry backends, exporters and 3MF colour handling, the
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
   **Still open:** one 3MF holding several `export()`s, the assembly touch/overlap report in `check`,
   the generated reference from the function table, and the debug bundle and differential tester for
   language files. The prototype's `.tcad` files are the goldens until phase 5 moves them.
3. **Production first.** *Waits for the version 2 decisions ([TIACAD_LANGUAGE_V2.md](TIACAD_LANGUAGE_V2.md)
   section 10), so the tray is written once; [v2/rim_tray.tiacad](language_prototype/v2/rim_tray.tiacad)
   already builds to today's volume.* Convert `sticker_tray_numbered.yaml` and `sticker_tray_rim.yaml` (which
   becomes one tray model, closing TCAD-36). `tray_batch.py` builds `-p sticker_tray` and
   `-p number_inlay` with `--set number=N`, so those names and that parameter are its interface and
   must not change. Accept when a batch of trays matches today's STLs by volume and bbox.
   **Decision gate.** After phase 3 the language is real and in production use for the trays, and
   new models can be written in it. Most of the 151 existing files are demos and tests nobody edits.
   Phases 4 to 7 are judged then, on how the language holds up in use: if it does, finish the
   migration and delete YAML (one way to say each thing); if it doesn't, the cost so far is a front
   end and a seam, and YAML still works.
4. **Incremental build.** Build `watch`, `debug` and the build cache on the AST graph: an edit
   rebuilds the changed name and the names downstream of it.
5. **Converter and migration.** A converter handles the mechanical majority (parameters, primitives,
   booleans, translates, patterns, sketches); the anchor, constraint and `align_to_face` demos and
   the TCAD-37 examples are rewritten by hand (TCAD-37 fixed, not carried over). Every file is
   accepted by the comparison harness: same volume and bbox as today, and its contracts pass. Then
   the 35 test files with inline YAML (`test_parser/` mostly retires with the parser; the rest are
   rewritten), and goldens are regenerated only where TCAD-37 changes geometry.
6. **Remove YAML.** Delete `parser/`, the YAML branch of `load_model`, `tiacad-schema.json` and
   `utils/yaml_context.py`. Keep a one-release `tiacad convert` command for anyone with private YAML
   models.
7. **Docs.** This spec becomes `docs/user/LANGUAGE_REFERENCE.md`, generated in part from the function
   table, replacing YAML_REFERENCE. Rewrite TUTORIAL, EXAMPLES_GUIDE and GLOSSARY, and update the
   project card's syntax traps (most of them disappear).

### 20.3 Risks

- **Scope.** Phases 1 to 5 are the bulk, and the converter is easy to over-build; hand rewrites are
  cheaper for anything a converter can't do in an afternoon.
- **Hidden YAML coupling.** Phase 1 finds it before anything breaks, which is why it comes first.
- **Speed.** Every name is built eagerly. The rim tray builds in seconds; if a large model is slow,
  build only what exports, expects and `-p` need.
- **Breaking public users.** The repo is public; the `convert` command and a CHANGELOG milestone
  cover anyone outside.
