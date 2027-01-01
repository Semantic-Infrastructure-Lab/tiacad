---
title: "TiaCAD language quick start"
type: guide
beth_topics:
  - tiacad
  - tiacad-language
  - quickstart
  - modeling
---

# TiaCAD language quick start

A TiaCAD model is a short text file (`.tiacad`) of named pieces joined with `+`, `-` and `&`,
placed by their sides, with the checks that prove it right written in the same file. This page gets
you from nothing to a checked, printable part. To be walked through one, read [TUTORIAL.md](TUTORIAL.md). Any word is
explained by `./tiacad help WORD` ([LANGUAGE_REFERENCE.md](LANGUAGE_REFERENCE.md) is the same text). The full definition is
[TIACAD_LANGUAGE_SPEC.md](../architecture/TIACAD_LANGUAGE_SPEC.md) (sections 1-15); why the language
looks the way it does is [TIACAD_LANGUAGE_GOALS.md](../architecture/TIACAD_LANGUAGE_GOALS.md).

## A complete model

[examples/language/mounting_plate.tiacad](../../examples/language/mounting_plate.tiacad): a plate
with four corner holes and a filleted boss.

```python
"""Mounting plate with four corner holes and a central boss. Units mm."""
W = 80              # left to right
D = 60              # front to back
T = 6               # plate thickness
hole_d = 4.5        # M4 clearance
inset_xy = 8        # hole centres in from each edge
boss_d = 20
boss_h = 10

plate = box(width=W, depth=D, height=T, left=0, front=0, bottom=0)
corners = [[plate.left + inset_xy, plate.front + inset_xy, plate.top],
           [plate.right - inset_xy, plate.front + inset_xy, plate.top],
           [plate.left + inset_xy, plate.back - inset_xy, plate.top],
           [plate.right - inset_xy, plate.back - inset_xy, plate.top]]
holes = drill(plate.top, d=hole_d, at=corners)
boss = cylinder(d=boss_d, length=boss_h, start=plate.top.center)

body = fillet(plate + boss, r=2, edges=where(boss, plate))
mount = body - holes

expect(mount, bbox=[80, 60, 16], volume=31616.23, solids=1, watertight=True)
expect(holes_in(mount, d=4.5, through=True, at=[[8, 8, 0], [72, 8, 0], [8, 52, 0], [72, 52, 0]]))
expect(cylinders_in(mount, d=20, length=8))
export(mount, color="gray")
```

Run it:

```bash
./tiacad verify examples/language/mounting_plate.tiacad     # checks every expect()
./tiacad build  examples/language/mounting_plate.tiacad     # writes mounting_plate.3mf (.stl/.step with -o)
./tiacad describe examples/language/mounting_plate.tiacad -p mount
```

`describe` answers spatial questions as text, which is the fastest way to see whether a piece is
where you meant it:

```
mount  (line 20: mount = body - holes)
  size     width 80  depth 60  height 16
  sides    left 0  right 80  front 0  back 60  bottom 0  top 16
  holes    d 4.5 through, bottom to top, axis through [8.0, 8.0, 3.0]
           ...
  rounds   d 20, 8 long, bottom to top, centre [40.0, 30.0, 12.0]
  built from:
    body  (31,997.937 mm^3)
    - holes: removes 381.704 mm^3 at x 5.75 to 74.25, y 5.75 to 54.25, z 0 to 6, reaching the part's bottom
```

## The ideas, in order

**Names.** Every line binds a name once (`plate = ...`). Any name can be built or viewed on its own:
`./tiacad build file.tiacad -p boss`. Top-level numbers and strings are parameters, overridable from
the command line (`build`, `verify`, `check`, `describe`, `render`): `--set W=100`.

**Directions are words.** `left right front back bottom top`, and **front faces you (−Y)**. Sizes are
`width` (left to right), `depth` (front to back) and `height` (bottom to top), never `[x, y, z]`.

**A box is placed by two words per axis**: a size and a side (`width=W, left=0`), two sides
(`front=a.front, back=b.front`), or a size and a centre (`cx=plate.cx, width=10`). A size alone
centres it on 0.

**Pieces answer where they are.** `plate.top` is the height of its top, `plate.cx` its centre left to
right, `plate.top.center` the centre of its top face. Place new pieces against these instead of
working out coordinates: `place(lid, on=base)`, `place(pin, cx=base.cx, cy=base.cy)`,
`place(b, left=a.right)`.

**Draw on a side in the model's own coordinates.** A profile goes on a named plane with 2D points, `slot(XY, start=[20, 30], ...)`,
or on a side with 3D points that lie on it: `slot(plate.top, start=[20, 30, plate.top], ...)`. Nothing is measured from the middle of
the face, so a position means the same on the back as on the front.

**Joins read left to right.** `a - b + c` is `(a - b) + c`. Pieces that only touch fuse; cutters are
written flush, never 1 mm oversize.

**Features return pieces.** `drill(plate.top, d=, at=)`, `fillet(p, r=, edges=)`,
`chamfer(p, d=, edges=)`, `shell(p, t=, open=[top])`. `edges=where(boss, plate)` picks the seam where
two pieces meet, so a fillet says what it rounds.

**Units.** Numbers are millimetres; `9.5in`, `3/8in` and `2cm` are converted (no space before the unit). Angles
are degrees.

**Checks live in the file.** `expect(piece, ...)` with **fixed numbers** (`bbox=[80, 60, 16]`), never
formulas over the model's own parameters, or a wrong change still passes. Prefer checks that state
intent: `holes_in(...)`, `cylinders_in(...)`, `touching(a, b)`, `clearance(a, b, min=)`,
`no_overlap(a, b)`. Every exported piece is also checked automatically (valid, one solid, no hidden
voids or membranes), and two exports may touch but not share volume.

**Not in the language, on purpose:** loops, `if`, functions, reassigning a name. Repeat with
`row()`, `ring()`, `copies()`; reuse a model with `use()`.

**`use()` reads another model.** Two patterns replace most copy and paste:

```python
dims = use("./dims.tiacad")                        # a file of numbers only, shared by several models
lid = box(width=dims.box_w, depth=dims.box_d, height=2)

tight = use("./stub.tiacad", clr=0.2).stub         # one component, built three times
loose = place(use("./stub.tiacad", clr=0.6).stub, left=tight.right + 5)
```

Screws, nuts, a washer and a standoff come with TiaCAD: `use("std/hardware/m3_screw.tiacad", length=12).screw`. Place one where it goes and
check that it fits ([the list](../../tiacad_core/stdlib/README.md)).

Numbers that two parts must agree on belong in one shared file, so changing one cannot leave the other behind.

## When something is wrong

Errors name the file and line and say what to write instead, including for words from OpenSCAD,
CadQuery and the old YAML format (`size=`, `rotate`, `.z1`, `translate`, `difference`). `./tiacad help countersink` answers those
words too. A misspelled
keyword or `expect` key is an error, never ignored. A fillet or chamfer that is too large says what size fits.

`verify` also warns about steps that build but are probably mistakes: a cut that misses the part, an addition that is
already inside it, a later cut that removes all of something added before it (`body + rib - cavity`: cut first, then
add), and an `expect` whose numbers come from the model's own parameters. If `thickness_min` reports almost 0 mm, look for a knife edge at that point before doubting the check (it ignores ordinary corners). The
usual cause is a cut that stops at a wall and leaves the foot of a rounded inside corner standing.

`render` draws what the model exports. `render FILE -p housing -p display` draws the named pieces instead, to see a
part with what goes in it.

## Real models to read

[examples/language/](../../examples/language/README.md) lists complete models by what they show. Start with
[box_with_lid](../../examples/language/box_with_lid.tiacad): two parts that have to fit, checked closed and exported the way
up they print. `./tiacad help WORD` ends with the models that use the word. In production: [the sticker tray](../../examples/sticker_drawer/sticker_tray_numbered.tiacad) and
[the spool holder](../../examples/spool_holder/spool_holder.tiacad).

The other `.yaml` files under `examples/` are in the older format until they are converted
([LANGUAGE_MIGRATION.md](../architecture/LANGUAGE_MIGRATION.md)). The tool tells the two apart by content, not by name.
