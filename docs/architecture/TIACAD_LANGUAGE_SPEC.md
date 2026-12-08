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

**Status: draft, 2026-12-07. Not implemented.** This replaces the YAML format once the plan at the
end is carried out; until then [YAML_REFERENCE.md](../user/YAML_REFERENCE.md) describes what
`tiacad` actually reads. The reasons and the measurements behind this design are in
[LANGUAGE_SIMPLIFICATION_2026-12-07.md](LANGUAGE_SIMPLIFICATION_2026-12-07.md). Every feature
marked *(prototyped)* runs in [language_prototype/proto_c.py](language_prototype/proto_c.py) and
was checked against today's YAML builds.

## 1. Design rules

The language is built around six rules. A feature that breaks one needs a strong reason.

1. **One name, one thing.** A piece is named once and never changes meaning. Any name can be built
   and viewed on its own (`tiacad build file.tiacad -p rim`).
2. **Joins read like the description.** `tray = shell - cavity + ramp` is built left to right, so
   order is visible on one line.
3. **Place things by what they touch.** Built geometry can be asked where it is (`cavity.y0`), and
   `place()` sets those same bounds. Absolute coordinates are for the first piece, not every piece.
4. **One way to say each thing.**
5. **Nothing is silently misread.** Every name, function and keyword is checked before anything is
   built; an error gives the line and the closest valid spelling.
6. **Restricted and checkable.** A model is not a program: no loops, no functions, no imports of
   code. Nothing in the file is executed. Contracts live in the file.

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

shell  = box(min=[0, 0, 0], max=[W, L, H])
cavity = box(min=[wall, wall, floor], max=[W - wall, L - wall, H])
ramp   = extrude(polygon(YZ, [wall, 1], [wall, floor], [L - wall, 32], [L - wall, 1]), W)
notch  = box(min=[cut_x0, -1, 14], max=[cut_x0 + tab_w, cavity.y0 + rim_lip + 1, H + 1])
inlay  = extrude(text(face(shell, -Y), number, size=9, center=[-30, 0]), -0.6)   # into the front wall

tray = shell - cavity + ramp - notch - inlay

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
  rebound. *(prototyped)*
- Names starting with `_` are helpers: they build and can be inspected, but `tiacad check` does not
  list them.

## 5. Values

| Kind | Written | Notes |
|---|---|---|
| Number | `12`, `0.5`, `9.5in`, `W / 2` | |
| String | `"49"`, `"Liberation Sans"` | |
| Point | `[x, y, z]`, `point(x, y, z)`, `piece.center` | `+`/`-` work element by element; `*` and `/` by a number; `.x .y .z` read a component. Indexing (`p[0]`) is an error that suggests `.x`. *(prototyped)* |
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
| `cone(d1=, d2=, length=, axis=Z, base= or center=)` | `d2=0` for a point |
| `sphere(d= or r=, center=)` | *(prototyped)* |
| `torus(major=, minor=, center=)` | lies in XY |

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
including anything joined to it.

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
every existing use), named reference points and `align_to_face`. Placement against a face of a
rotated part, which bounds can't express, is out of scope for the first version (section 15).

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
| `ellipse(plane, rx=, ry=, center=, rotation=)` | |
| `ngon(plane, sides=, d=, center=)` | regular polygon, `d` across corners |
| `polygon(plane, [x,y], [x,y], ...)` | closed automatically *(prototyped)* |
| `path(plane, start=[x,y], line(to), arc(through, to), ...)` | lines and arcs |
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
| `shell(p, t=, open=[side, ...])` | hollow to wall `t`, leaving the listed sides open |
| `hull(p, q, ...)` | convex hull *(prototyped)* |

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
This replaces one import per instance. Paths: `std/...` for the bundled library, `./` or `../` for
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
| Placement against faces of rotated parts | bounds and `rotate` | no current model needs it; first candidate for a later version (`attach(p, to=face(...))`) |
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
| `references:`/`anchors:`, auto anchors (`face_top`) | bounds (`.z1`), `face(p, +Z)` |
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

Fifteen models were written in this language and built by the prototype, against today's builds:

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
| Constraints, units, M3 standoff and screw | | as specified |

## 19. Open decisions

1. **Profile `center=` on a face plane.** Coordinates are relative to the face centre. That reads
   well for labels but differs from named planes, whose origin is the world origin.
2. **`shell(open=...)` with separate wall and floor thickness** (TCAD-31). OCCT supports one
   thickness; per-face thickness needs checking, or a container stays two boxes.
3. **Bounds of rotated pieces** are axis-aligned boxes, so they grow under rotation. That is
   correct for "what does it touch", but `place()` on a rotated piece can surprise. Keep it, and
   document it.
4. **Whether `std/` hardware models keep their names** (`standoff`, `shaft`) or each exports one
   conventional name (`part`).

## 20. Implementation plan

1. **Front end:** parser, checker and evaluator producing the existing `Part` objects, so exporters,
   3MF colour handling, contracts, `section`, `render` and the CLI keep working. Start from
   `proto_c.py`'s structure; the function table drives keyword checking, error hints and the
   generated reference.
2. **Converter** from YAML, checked per file by volume and bounding box against today's build. It
   converts what it can and lists what needs a hand rewrite (expected: the anchor and constraint
   demos, and the examples in TCAD-37, which are fixed rather than carried over).
3. **Switch:** convert all 151 model files and the 35 test files with inline YAML, regenerate
   goldens only where TCAD-37 changes geometry, then delete the YAML parser and its builders.
4. **Docs:** this spec becomes `docs/user/LANGUAGE_REFERENCE.md`, replacing YAML_REFERENCE; the
   tutorial, examples guide and glossary are rewritten.
