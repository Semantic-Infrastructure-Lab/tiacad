---
title: "TiaCAD language reference"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - language-reference
---

# TiaCAD language reference

<!-- Generated from tiacad_core/language/reference.py by `tiacad help --markdown`. Edit that file, not this one. -->

Every word in the language. The same text is on the command line: `tiacad help fillet`. To learn the language start with
[LANGUAGE_QUICKSTART.md](LANGUAGE_QUICKSTART.md); complete models are in [examples/language/](../../examples/language/README.md).
The rules behind it are in [TIACAD_LANGUAGE_SPEC.md](../architecture/TIACAD_LANGUAGE_SPEC.md).

A model is a list of `name = expression` lines, plus `expect(...)` and `export(...)`. A name is given once, before it is used.
Text on the first line describes the model. Sizes are millimetres and angles degrees. `x=` means the argument is written with
its label. The examples start from these two pieces:

```python
plate = box(width=80, depth=60, height=6, left=0, front=0, bottom=0)
boss = cylinder(d=20, length=10, start=plate.top.center)
```

## The file

### `export(piece, ..., color=, material=, may_overlap=)`

Names what the model makes. `tiacad build` writes these pieces and nothing else.

- `color`: a name ("blue"), "#0066CC", or [r, g, b]; also picks the filament when printing
- `material`: a name from the materials library, such as "abs-black"
- `may_overlap`: pairs of exported names that are meant to share volume: [["screw", "plate"]]

```python
export(plate, color="black")
```

- Every exported piece is checked without being asked: a valid solid, one piece, no sealed void, nothing thinner than 0.05 mm. Two exports may touch but not share volume.
- Export a piece the way up it prints.

In use: [bent_pipe](../../examples/language/bent_pipe.tiacad), [m3_screw](../../examples/language/m3_screw.tiacad), [square_to_round](../../examples/language/square_to_round.tiacad)

### `use("./file.tiacad", name=value, ...)`

Reads another model and gives its public names. Its top-level numbers and text can be set.

```python
dims = use("./dims.tiacad", wall=2)
lid = box(width=dims.outer_w, depth=30, height=dims.wall)
```

- The path is relative to this file. `std/...` is the library that ships with TiaCAD: `use("std/hardware/m3_nut.tiacad").nut` (screws, nuts, a washer, a standoff).
- Names starting with `_` are private to their file.
- Use the same file several times with different numbers to get several sizes of one part.

In use: [bolted_bracket](../../examples/language/bolted_bracket.tiacad), [sticker_fit_check](../../examples/language/sticker_fit_check.tiacad), [fan_guard](../../examples/language/fan_guard.tiacad)

## Solids

### `box(width= left= right= cx=, depth= front= back= cy=, height= bottom= top= cz=)`

A block. Give each axis two of its four words: low side, high side, size, centre. A size alone is centred on 0.

```python
wall = box(width=3, left=plate.left, front=plate.front, back=plate.back, bottom=plate.top, height=20)
```

- Left to right: `left right width cx`. Front to back: `front back depth cy`. Bottom to top: `bottom top height cz`.
- There is no `[x, y, z]` size: the order is what people and agents get wrong.

In use: [bracket_part](../../examples/language/bracket_part.tiacad), [bolt_circle_plate](../../examples/language/bolt_circle_plate.tiacad), [sticker_divider](../../examples/language/sticker_divider.tiacad)

### `inset(piece, wall=, floor=, roof=, open=[])`

The space inside a piece's bounding box, for cutting a cavity. Every argument is a thickness.

- `piece`: a piece
- `wall`: a number; thickness on every side
- `floor`: a number; thickness at the bottom (default: wall)
- `roof`: a number; thickness at the top (default: wall)
- `open`: a list; sides left with no wall, such as [top]

```python
block = box(width=40, depth=30, height=20)
tray = block - inset(block, wall=2, floor=3, open=[top])
```

- Use `shell` instead when the outside is not a box.

In use: [toy_brick](../../examples/language/toy_brick.tiacad), [sticker_bin](../../examples/language/sticker_bin.tiacad), [box_with_lid](../../examples/language/box_with_lid.tiacad)

### `cylinder(length=, d=, r=, along=top, start=, center=)`

A round bar. It grows from `start` toward the side word `along`.

- `length`: a number above 0
- `d`: a number above 0; diameter; or give r=, the radius
- `r`: a number above 0
- `start`: a point [x, y, z]; centre of the end it grows from
- `center`: a point [x, y, z]; its middle, instead of start (default [0, 0, 0])

```python
pin = cylinder(d=6, length=20, start=plate.top.center)
axle = cylinder(r=3, length=40, along=back)
```

- It is `length=`, never `height=`, because it can lie down.
- It carries the marks `start` and `end`.

In use: [m3_screw](../../examples/language/m3_screw.tiacad), [m3_standoff](../../examples/language/m3_standoff.tiacad), [bolt_circle_plate](../../examples/language/bolt_circle_plate.tiacad)

### `cone(length=, d1=, d2=, r1=, r2=, along=top, start=, center=)`

A cone or a tapered bar, from diameter d1 at its start to d2 at its end.

- `length`: a number above 0
- `d1`: a number; diameter at the start; or r1=
- `d2`: a number; diameter at the end, 0 for a point; or r2=
- `r1`: a number
- `r2`: a number
- `start`: a point [x, y, z]
- `center`: a point [x, y, z]

```python
tip = cone(d1=12, d2=0, length=15, start=plate.top.center)
funnel = cone(d1=30, d2=10, length=20)
```

In use: [toy_brick](../../examples/language/toy_brick.tiacad), [cable_clip](../../examples/language/cable_clip.tiacad), [egg_cup](../../examples/language/egg_cup.tiacad)

### `sphere(d=, r=, center=[0, 0, 0])`

A ball.

- `d`: a number above 0; diameter; or give r=, the radius
- `r`: a number above 0
- `center`: a point [x, y, z]

```python
ball = sphere(d=12, center=[0, 0, 6])
```

In use: [ball_joint](../../examples/language/ball_joint.tiacad)

### `torus(major=, minor=, center=[0, 0, 0])`

A ring with a round section, lying flat.

- `major`: a number above 0; radius to the middle of the tube
- `minor`: a number above 0; radius of the tube
- `center`: a point [x, y, z]

```python
o_ring = torus(major=20, minor=2)
```

In use: [sealed_cap](../../examples/language/sealed_cap.tiacad)

### `hull(pieces, ...)`

The tightest convex solid around several pieces, like shrink wrap.

- `pieces`: a piece

```python
post = cylinder(d=10, length=5)
pad = hull(post, move(post, toward=right, by=30))
```

- Round surfaces become many small flats, so `fillet` afterwards usually fails; use `extrude` where the shape is flat.

In use: [hull_fairing](../../examples/language/hull_fairing.tiacad)

## Reading a piece

Every piece answers where it is. All of these are of its bounding box.

| Written | Gives |
|---|---|
| `plate.left` `.right` `.front` `.back` `.bottom` `.top` | where that side is; also the surface to draw or drill on |
| `plate.width` `.depth` `.height` | its size left to right, front to back, bottom to top |
| `plate.cx` `.cy` `.cz`, `plate.center` | its centre on one axis, or as a point |
| `plate.top.center` | the centre of that side (any side) |
| `bolt.start` | a mark: see `mark` |

Pieces join with `a + b` (together), `a - b` (cut b out of a) and `a & b` (only what they share), read left to
right. Put `&` in parentheses when it is mixed with the others.

## Placing

### `place(piece, on=, left= right= cx=, front= back= cy=, bottom= top= cz=, MARK=)`

Moves a piece so its sides, centre or a mark land where you say. This is the usual way to position things.

- `on`: sit on top of that piece, centred on it unless an axis is given

```python
lid = place(box(width=80, depth=60, height=2), on=plate)
tab = place(box(width=10, depth=10, height=10), left=plate.right, bottom=plate.bottom)
```

- One word per axis; an axis you do not name stays put.
- A mark (`place(bolt, start=bracket.hole_top)`) sets all three axes, so it is given alone.

In use: [sticker_divider](../../examples/language/sticker_divider.tiacad), [soap_dish](../../examples/language/soap_dish.tiacad), [sticker_clip](../../examples/language/sticker_clip.tiacad)

### `move(piece, toward=, by=)`

Slides a piece along one side word.

- `piece`: a piece
- `by`: a number; distance in mm

```python
raised = move(boss, toward=top, by=5)
```

- Prefer `place` when it should end up against something.

In use: [sticker_fit_check](../../examples/language/sticker_fit_check.tiacad), [egg_cup](../../examples/language/egg_cup.tiacad), [box_with_lid](../../examples/language/box_with_lid.tiacad)

### `tilt(piece, toward=, by=, about=)`

Leans a piece's top toward a side.

- `piece`: a piece
- `toward`: front, back, left or right
- `by`: a number; degrees
- `about`: a point [x, y, z]; the point it pivots on (default the piece's centre)

```python
leaning = tilt(boss, toward=back, by=15)
```

- Make holes and other features before tilting: a tilted piece's `top` is only its bounding box.

In use: [bolted_bracket](../../examples/language/bolted_bracket.tiacad), [ball_joint](../../examples/language/ball_joint.tiacad), [guitar_hanger](../../examples/language/guitar_hanger.tiacad)

### `turn(piece, toward=, by=, about=)`

Spins a piece about the vertical, so its front turns toward a side.

- `piece`: a piece
- `toward`: left or right
- `by`: a number; degrees
- `about`: a point [x, y, z]; a point on the axis (default the piece's centre)

```python
angled = turn(plate, toward=right, by=30)
```

In use: [fan_guard](../../examples/language/fan_guard.tiacad)

### `mirror(piece, x=, y=, z=)`

The reflection of a piece in the plane x=, y= or z= a value. It gives only the reflection.

- `piece`: a piece
- `x`: a number; mirror left to right in the plane at this x
- `y`: a number; front to back
- `z`: a number; bottom to top

```python
arm = box(width=20, depth=5, height=5, left=10)
both = arm + mirror(arm, x=0)
joined = both + box(width=20, depth=5, height=5)
```

- It flips handedness, so text comes out backwards. To turn a part over for printing use `tilt(p, toward=back, by=180)`.

In use: [pipe_strap](../../examples/language/pipe_strap.tiacad)

### `mark(piece, name=point, ...)`

Names points on a piece. They follow it when it is moved, tilted or mirrored, so another part can be attached to them.

```python
bracket = mark(plate, hole_top=[10, 10, plate.top])
leaned = tilt(bracket, toward=front, by=30)
bolt = place(cylinder(d=5, length=20), start=leaned.hole_top)
```

- `a - b + c` keeps the marks of `a` only.
- `row`, `ring` and `copies` keep none.

In use: [bracket_part](../../examples/language/bracket_part.tiacad), [m3_standoff](../../examples/language/m3_standoff.tiacad), [sticker_divider](../../examples/language/sticker_divider.tiacad)

## Repeating

### `row(piece, count=, spacing=, toward=right)`

Copies of a piece in a straight line, joined into one piece.

- `piece`: a piece
- `count`: a whole number, 1 or more
- `spacing`: a number; from one copy to the same point on the next
- `toward`: the side word it runs toward

```python
pegboard = plate + row(cylinder(d=4, length=8, start=[10, 10, plate.top]), count=4, spacing=15)
```

- Copies that do not touch are several solids: join them to a base, or say `solids=N` in expect().

In use: [soap_dish](../../examples/language/soap_dish.tiacad), [toy_brick](../../examples/language/toy_brick.tiacad), [sticker_bin](../../examples/language/sticker_bin.tiacad)

### `ring(piece, count=, center=[0, 0, 0], along=top)`

Copies of a piece spaced evenly around an axis.

- `piece`: a piece
- `count`: a whole number, 1 or more
- `center`: a point [x, y, z]; a point on the axis
- `along`: the side word the axis points toward; back for a wheel seen from the front

```python
holes = ring(cylinder(d=5, length=6, start=[60, 30, 0]), count=6, center=plate.center)
flange = plate - holes
```

- The piece goes where the first copy belongs, away from the axis.

In use: [bolt_circle_plate](../../examples/language/bolt_circle_plate.tiacad), [pipe_flange](../../examples/language/pipe_flange.tiacad), [control_knob](../../examples/language/control_knob.tiacad)

### `copies(piece, offsets=)`

One copy of a piece moved by each offset; for spacings that are not regular.

- `piece`: a piece
- `offsets`: a list; a list of [x, y, z] moves; include [0, 0, 0] to keep the original

```python
foot = cylinder(d=8, length=3, along=bottom, start=[8, 8, 0])
stand = plate + copies(foot, offsets=[[0, 0, 0], [64, 0, 0], [32, 44, 0]])
```

In use: [fan_guard](../../examples/language/fan_guard.tiacad), [guitar_hanger](../../examples/language/guitar_hanger.tiacad), [pcb_assembly](../../examples/language/pcb_assembly.tiacad)

## Features

### `drill(side, d=, at=, depth=through)`

Round cutters going into a side. Subtract the result to make the holes.

- `side`: a real flat face, such as plate.top
- `d`: a number above 0
- `at`: one point or a list of points (default the face's centre)
- `depth`: how deep, or `through` for the whole piece

```python
drilled = plate - drill(plate.top, d=4.5, at=[[8, 8, plate.top], [72, 8, plate.top]])
blind = plate - drill(plate.top, d=8, depth=3)
```

- Counterbore: subtract a second, wider `drill` with a `depth`.
- Check the result with `holes_in`.

In use: [bracket_part](../../examples/language/bracket_part.tiacad), [m3_standoff](../../examples/language/m3_standoff.tiacad), [bolt_circle_plate](../../examples/language/bolt_circle_plate.tiacad)

### `fillet(piece, r=, edges=all)`

Rounds edges.

- `piece`: a piece
- `r`: a number above 0
- `edges`: which edges: see `where`, `vertical`, `top`, `circles`, `parallel`

```python
blended = fillet(plate + boss, r=2, edges=where(boss, plate))
soft = fillet(plate, r=5, edges=vertical)
```

- Too large a radius is an error that says what fits.
- Round the big radii first, and before cutting small features.

In use: [mounting_plate](../../examples/language/mounting_plate.tiacad), [shelf_bracket](../../examples/language/shelf_bracket.tiacad), [pipe_strap](../../examples/language/pipe_strap.tiacad)

### `chamfer(piece, d=, edges=all)`

Bevels edges at 45 degrees.

- `piece`: a piece
- `d`: a number above 0; how far the bevel runs along each face
- `edges`: as for `fillet`

```python
eased = chamfer(plate, d=1, edges=top)
```

- Prints better than a fillet on an edge that sits on the bed.

In use: [ball_joint](../../examples/language/ball_joint.tiacad), [pipe_flange](../../examples/language/pipe_flange.tiacad), [sealed_cap](../../examples/language/sealed_cap.tiacad)

### `shell(piece, t=, open=[])`

Hollows a piece to a wall thickness, following its shape.

- `piece`: a piece
- `t`: a number above 0; wall thickness, measured inward
- `open`: a list; sides left open, such as [top]

```python
cup = shell(cylinder(d=40, length=50), t=2, open=[top])
```

- With no `open` it seals the hollow inside, which an exported piece may not have.
- For a different floor thickness subtract `inset`.

In use: [soap_dish](../../examples/language/soap_dish.tiacad)

### `offset(piece, d=)`

Grows every surface of a piece by d, or shrinks it when d is negative. Useful for clearance.

- `piece`: a piece
- `d`: a number; distance; edges round off as they grow

```python
pocket = plate - offset(place(boss, top=plate.top), 0.3)
```

In use: [ball_joint](../../examples/language/ball_joint.tiacad)

## Choosing edges

### `where(a, b)`

The edges where two pieces meet: the seam of a join, or the rim of a cut.

- `a`: a piece
- `b`: a piece

```python
bore = drill(boss.top, d=8)
hub = boss - bore
eased = chamfer(hub, d=0.5, edges=where(bore, hub) & top)
```

- Order does not matter. Combine with a side word using `&`.
- It does not reach the inner corners of a cut, which belong to the cutter alone.

In use: [mounting_plate](../../examples/language/mounting_plate.tiacad), [pipe_strap](../../examples/language/pipe_strap.tiacad), [pipe_flange](../../examples/language/pipe_flange.tiacad)

### `parallel(axis)`

The edges that run along a world axis.

```python
rounded = fillet(plate, r=2, edges=parallel(X))
```

In use: [shelf_bracket](../../examples/language/shelf_bracket.tiacad), [guitar_hanger_braced](../../examples/language/guitar_hanger_braced.tiacad)

### `vertical`

The edges that run bottom to top.

```python
rounded = fillet(plate, r=6, edges=vertical)
```

### `circles`

The circular edges.

```python
eased = chamfer(boss, d=1, edges=circles & top)
```

### `all`

Every edge. This is what `fillet` and `chamfer` use when `edges=` is left out.

```python
soft = fillet(plate, r=1, edges=all)
```

## Profiles (flat shapes)

### `rect(plane, two words for each of its two axes, at=0)`

A rectangle, by the same words as `box` for the plane's two axes.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `at`: where a named plane sits along its third axis; not used on a side

```python
pocket = plate - extrude(rect(plate.top, width=30, cx=plate.cx, depth=20, cy=plate.cy), -2)
```

In use: [square_to_round](../../examples/language/square_to_round.tiacad), [egg_cup](../../examples/language/egg_cup.tiacad), [duck_call](../../examples/language/duck_call.tiacad)

### `circle(plane, d=, r=, center=, at=0)`

A circle.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `d`: a number above 0; diameter; or give r=, the radius
- `r`: a number above 0
- `center`: [x, y] on a named plane (default [0, 0]); on a side, a point [x, y, z] that lies on it (default the side's centre)
- `at`: a number; where a named plane sits along its third axis; not used on a side

```python
tube = extrude(circle(XY, d=20) - circle(XY, d=16), 30)
```

In use: [bent_pipe](../../examples/language/bent_pipe.tiacad), [square_to_round](../../examples/language/square_to_round.tiacad)

### `ellipse(plane, rx=, ry=, center=, rotation=0, at=0)`

An ellipse.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `rx`: a number above 0; half its width along the plane's first axis
- `ry`: a number above 0; half its width along the second
- `center`: [x, y] on a named plane (default [0, 0]); on a side, a point [x, y, z] that lies on it (default the side's centre)
- `rotation`: a number; degrees
- `at`: a number; where a named plane sits along its third axis; not used on a side

```python
oval = extrude(ellipse(XY, rx=20, ry=12), 4)
```

In use: [soap_dish](../../examples/language/soap_dish.tiacad), [egg_cup](../../examples/language/egg_cup.tiacad)

### `ngon(plane, sides=, d=, center=, at=0)`

A regular polygon.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `sides`: a whole number, 1 or more
- `d`: a number above 0; across the corners; a hexagon is 1.1547 times its size across the flats
- `center`: [x, y] on a named plane (default [0, 0]); on a side, a point [x, y, z] that lies on it (default the side's centre)
- `at`: a number; where a named plane sits along its third axis; not used on a side

```python
hexagon = extrude(ngon(XY, sides=6, d=11.55), 5)
```

In use: [fan_guard](../../examples/language/fan_guard.tiacad)

### `slot(plane, start=, end=, d=, at=0)`

A stadium: two half circles joined by straight sides.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `start`: centre of the first round end: [x, y] in the named plane's two axes ([y, z] on YZ, [x, z] on XZ); on a side, a point [x, y, z] of the model that lies on it
- `end`: centre of the other
- `d`: a number above 0; width of the slot
- `at`: a number; where a named plane sits along its third axis; not used on a side

```python
adjust = plate - extrude(slot(XY, start=[20, 30], end=[50, 30], d=5), 6)
groove = plate - extrude(slot(plate.top, start=[20, 30, plate.top], end=[50, 30, plate.top], d=5), -2)
```

In use: [soap_dish](../../examples/language/soap_dish.tiacad), [control_knob](../../examples/language/control_knob.tiacad)

### `polygon(plane, points, ..., at=0)`

A straight-sided outline through the points, in order around it. It closes itself.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `points`: [x, y] in the named plane's two axes ([y, z] on YZ, [x, z] on XZ); on a side, a point [x, y, z] of the model that lies on it
- `at`: a number; where a named plane sits along its third axis; not used on a side

```python
ramp = extrude(polygon(YZ, [0, 6], [60, 6], [60, 30]), 80)
```

In use: [shelf_bracket](../../examples/language/shelf_bracket.tiacad), [duck_call](../../examples/language/duck_call.tiacad), [bolted_shelf_mount](../../examples/language/bolted_shelf_mount.tiacad)

### `path(plane, start, segments, ..., at=0)`

An outline of `line` and `arc` pieces. It closes itself with a straight line.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `start`: [x, y] in the named plane's two axes ([y, z] on YZ, [x, z] on XZ); on a side, a point [x, y, z] of the model that lies on it
- `segments`: line(...) and arc(...), in order
- `at`: a number; where a named plane sits along its third axis; not used on a side

```python
dee = extrude(path(XY, [0, 0], line([20, 0]), arc([30, 10], [20, 20]), line([0, 20])), 5)
```

In use: [cable_clip](../../examples/language/cable_clip.tiacad), [bud_vase](../../examples/language/bud_vase.tiacad)

### `line(to)`

A straight piece of a `path`.

- `to`: where it ends, written as the path's start is

```python
tri = extrude(path(XY, [0, 0], line([20, 0]), line([0, 20])), 5)
```

In use: [cable_clip](../../examples/language/cable_clip.tiacad), [bud_vase](../../examples/language/bud_vase.tiacad)

### `arc(through, to)`

A round piece of a `path`, through one point and on to the next.

- `through`: any point on the arc, written as the path's start is
- `to`: where it ends

```python
half = extrude(path(XY, [-10, 0], line([10, 0]), arc([0, 10], [-10, 0])), 5)
```

In use: [cable_clip](../../examples/language/cable_clip.tiacad), [bud_vase](../../examples/language/bud_vase.tiacad)

### `text(plane, s, size=, center=, at=0, font="Liberation Sans", style="regular")`

Lettering. On a side it reads left to right seen from outside.

- `plane`: XY, YZ, XZ, or a side of a piece such as plate.top
- `s`: the text, or a number
- `size`: a number above 0; font size in mm; capitals are about 0.7 of it
- `center`: [x, y] on a named plane (default [0, 0]); on a side, a point [x, y, z] that lies on it (default the side's centre)
- `at`: a number; where a named plane sits along its third axis; not used on a side
- `style`: "regular", "bold" or "italic"

```python
raised = plate + extrude(text(plate.top, "M4", size=10), 0.8)
engraved = plate - extrude(text(plate.front, "A1", size=4), -0.6)
```

- Capitals under about 5 mm tall do not print readably with a 0.4 nozzle.

In use: [text_on_faces](../../examples/language/text_on_faces.tiacad)

## From profile to solid

### `extrude(profile, length, taper=0)`

Pushes a profile into a solid.

- `profile`: a profile, such as rect(...) or circle(...)
- `length`: a number; out of a side, or toward the plane's positive third axis; negative goes in
- `taper`: a number; degrees the sides lean in; negative leans them out

```python
rib = extrude(rect(plate.top, width=60, cx=plate.cx, depth=2, cy=plate.cy), 12)
```

- Subtract a negative one for a pocket or engraving; add a positive one for a boss or raised text.

In use: [text_on_faces](../../examples/language/text_on_faces.tiacad), [soap_dish](../../examples/language/soap_dish.tiacad), [shelf_bracket](../../examples/language/shelf_bracket.tiacad)

### `revolve(profile, axis=Z, angle=360, about=[0, 0, 0])`

Spins a profile around a world axis, like a lathe.

- `profile`: a profile, such as rect(...) or circle(...)
- `axis`: X, Y or Z
- `angle`: a number; degrees, 360 for a full turn
- `about`: a point [x, y, z]; a point on the axis

```python
knob = revolve(polygon(XZ, [0, 0], [15, 0], [12, 20], [0, 20]))
```

- Draw half the section, on one side of the axis.

In use: [egg_cup](../../examples/language/egg_cup.tiacad), [duck_call](../../examples/language/duck_call.tiacad), [bud_vase](../../examples/language/bud_vase.tiacad)

### `sweep(profile, path=)`

Carries a profile along straight segments; corners are mitred.

- `profile`: a profile, such as rect(...) or circle(...)
- `path`: a list of [x, y, z] points; the profile is drawn at the first, facing along it

```python
pipe = sweep(circle(XY, d=8) - circle(XY, d=6), path=[[0, 0, 0], [0, 0, 30], [40, 0, 30]])
```

- Start the path square to the profile: a slanted start makes the bar thinner than it was drawn.
- A profile that is not at the path's first point is an error.

In use: [bent_pipe](../../examples/language/bent_pipe.tiacad)

### `loft(profiles, ..., ruled=False)`

Blends from one profile to the next.

- `profiles`: a profile, such as rect(...) or circle(...)
- `ruled`: True for straight sides between them

```python
adapter = loft(rect(XY, width=30, depth=30), circle(XY, d=16, at=25))
```

- The profiles are solid outlines, apart from each other (`at=`). For a hollow shape loft the outside and the inside, then subtract.

In use: [square_to_round](../../examples/language/square_to_round.tiacad)

## Checks

### `expect(piece, check=value, ...)  or  expect(relation(...))`

States what must be true of a piece. `tiacad verify` measures the finished solid and fails if it is not.

- `bbox`: [width, depth, height] of the whole piece
- `volume`: mm^3, within 1% (and never tighter than 1 mm^3)
- `volume_tol`: how many mm^3 the volume may be off instead
- `solids`: how many separate solids, or [low, high]
- `watertight`: True
- `thickness_min`: the thinnest wall allowed, between surfaces that face each other within 45 degrees (sampled); a knife edge counts, an ordinary corner does not
- `left right front back bottom top cx cy cz`: where that side or centre is
- `tol`: how far a length may be off (default 0.1 mm)

```python
expect(plate, bbox=[80, 60, 6], solids=1)
expect(boss, bottom=6, top=16, cx=40)
```

- Write the numbers out. A check computed from the model's own parameters moves with the mistake, and `verify` warns about it.
- Prefer checks that say what is meant: `holes_in`, `touching`, `clearance`, `no_overlap`.
- To check one spot, intersect with a thin column: `probe = part & box(cx=5, width=0.2, cy=9, depth=0.2, bottom=0, top=99)`, then `expect(probe, top=2)`.

In use: [bent_pipe](../../examples/language/bent_pipe.tiacad), [m3_screw](../../examples/language/m3_screw.tiacad), [square_to_round](../../examples/language/square_to_round.tiacad)

### `touching(a, b)`

The two pieces touch, with no gap.

- `a`: a piece
- `b`: a piece

```python
expect(touching(boss, plate))
```

In use: [sticker_divider](../../examples/language/sticker_divider.tiacad), [bolted_bracket](../../examples/language/bolted_bracket.tiacad), [ball_joint](../../examples/language/ball_joint.tiacad)

### `clearance(a, b)`

The smallest gap between two pieces. Give `min=`, `max=` or both to expect().

- `a`: a piece
- `b`: a piece

```python
lid = place(box(width=80, depth=60, height=2), bottom=plate.top + 0.3)
expect(clearance(lid, plate), min=0.2, max=0.4)
```

In use: [sticker_fit_check](../../examples/language/sticker_fit_check.tiacad), [ball_joint](../../examples/language/ball_joint.tiacad), [hull_fairing](../../examples/language/hull_fairing.tiacad)

### `no_overlap(a, b)`

The two pieces share no volume. A failure says how much they share and where.

- `a`: a piece
- `b`: a piece

```python
expect(no_overlap(boss, plate))
```

- Model what has to fit as a piece of its own (a bolt, a connector, a display) and check it against the part.

In use: [bolted_bracket](../../examples/language/bolted_bracket.tiacad), [sticker_fit_check](../../examples/language/sticker_fit_check.tiacad), [ball_joint](../../examples/language/ball_joint.tiacad)

### `coaxial(a, b)`

Two pieces with a `start` and `end` mark, such as cylinders, share one axis.

- `a`: a piece
- `b`: a piece

```python
shaft = cylinder(d=8, length=30, start=[40, 30, 0])
expect(coaxial(boss, shaft))
```

In use: [bolted_bracket](../../examples/language/bolted_bracket.tiacad), [fan_guard](../../examples/language/fan_guard.tiacad)

### `holes_in(piece, d=, count=, at=, through=, depth=, along=, open=, tol=0.1)`

The holes of one diameter in the finished piece, however they were made.

- `piece`: a piece
- `d`: a number above 0
- `count`: a whole number (0: there must be none); how many (default: as many as `at`, or at least one; 0 for none)
- `at`: points the axes pass through
- `through`: True or False
- `depth`: a number above 0; of a blind hole
- `along`: which way the axes run
- `open`: the side a blind hole opens on
- `tol`: a number

```python
drilled = plate - drill(plate.top, d=4.5, at=[[8, 8, 6], [72, 8, 6]])
expect(holes_in(drilled, d=4.5, through=True, at=[[8, 8, 0], [72, 8, 0]]))
```

In use: [m3_standoff](../../examples/language/m3_standoff.tiacad), [mounting_plate](../../examples/language/mounting_plate.tiacad), [shelf_bracket](../../examples/language/shelf_bracket.tiacad)

### `cylinders_in(piece, d=, count=, length=, at=, along=, tol=0.1)`

The round outsides of one diameter in the finished piece: pins, shafts, hubs.

- `piece`: a piece
- `d`: a number above 0
- `count`: a whole number (0: there must be none); how many (default 1, or as many as `at`)
- `length`: a number above 0
- `at`: points the axes pass through
- `along`: which way they run
- `tol`: a number

```python
part = plate + boss
expect(cylinders_in(part, d=20, length=10))
```

In use: [mounting_plate](../../examples/language/mounting_plate.tiacad), [sealed_cap](../../examples/language/sealed_cap.tiacad), [bud_vase](../../examples/language/bud_vase.tiacad)

## Direction words, planes and axes

### `left  right  front  back  bottom  top`

The six side words. Each names a side of a piece, a direction, and the edges on that side.

```python
tab = box(width=10, left=plate.right, depth=20, front=plate.front, height=3, bottom=plate.bottom)
eased = chamfer(tab, d=1, edges=top)
```

- Front faces you: it is the low-Y side. Left is low X, bottom is low Z.

### `through`

The depth of a `drill` that goes all the way.

```python
holed = plate - drill(plate.top, d=5, depth=through)
```

### `XY  YZ  XZ`

The planes a profile is drawn on, when it is not on a side of a piece. A positive `extrude` goes toward +Z, +X and +Y in turn.

```python
sign = extrude(rect(XZ, width=40, height=20), 3)
```

### `X  Y  Z`

The world axes, for `revolve` and `parallel` only. Everything else uses side words.

```python
ring_part = revolve(circle(XZ, d=4, center=[20, 0]), axis=Z)
```

## Numbers

### `point(x, y, z)`

A point, the same as `[x, y, z]`. Points add and subtract; `.x .y .z` read one number.

```python
corner = point(8, 8, plate.top)
other = corner + [64, 0, 0]
high = corner.z + 5
```

### `sin(a)  cos(a)  tan(a)  atan(v)`

Trigonometry, in degrees.

```python
rise = 40 * tan(35)
```

### `sqrt(v)  min(a, b)  max(a, b)  abs(v)  round(v)`

Arithmetic.

```python
side = max(plate.width, plate.depth)
```

### `pi`

3.14159...

```python
around = pi * 20
```

### `2.5in  3/8in  12cm  1ft  3mm`

Units, written onto a number with no space. A plain number is millimetres.

```python
w = 2.5in
h = 1.2cm
bolt = 3/8in
```

- `3/8in` is three eighths of an inch. For one and a half, write `1.5in`.

### `True  False`

Yes and no.

```python
expect(plate, watertight=True)
```
