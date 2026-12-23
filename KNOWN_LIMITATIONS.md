---
title: "TiaCAD known limitations"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - limitations
---

# TiaCAD known limitations

What TiaCAD cannot do today, and what to do instead. Bugs and planned work are in [TASKS.md](TASKS.md).

## The language

A feature is added when a real model needs it ([TIACAD_LANGUAGE_GOALS.md](docs/architecture/TIACAD_LANGUAGE_GOALS.md)); these wait for
one (TCAD-53).

### Shapes

| Cannot | Instead |
|---|---|
| Curve a `sweep`: it follows straight segments with mitred corners | `revolve(..., angle=90)` for a bend, joined to straight bars |
| Start a `sweep` at a slant without thinning the bar | Sweep it square to the profile, then `tilt` it |
| Blend hollow profiles with `loft` | Loft the outside and the inside, then subtract |
| Use different wall thicknesses in one `shell` | Subtract `inset(p, wall=, floor=, open=[top])` from a box |
| Join, revolve, taper or loft `text` | Extrude it, then join the pieces |
| Draw a spline | `path` with `arc` segments |
| Compute an outline (gear teeth) | Type the points, or import the part from elsewhere |
| Cut a thread | A plain hole the screw threads itself into, a nut trap ([fan_guard](examples/language/fan_guard.tiacad)), or an insert |
| Stretch or scale a finished piece | Give its dimensions as parameters |

### Edges

- `edges=where(a, b)` finds the seam of a join and the rim of a cut, not a cut's inner corners. Round the cutter before subtracting it.
- `fillet` after `hull` usually fails, because a hull is made of many small flats. Round the pieces first, or `extrude` the shape.
- A boss standing on a curved surface often cannot be filleted where they meet (OpenCascade). Round the boss before joining it.

### Checks

- `holes_in` and `cylinders_in` are the only feature checks. For a slot or pocket, model what goes in it and use `no_overlap` and
  `clearance`; for a fillet, state an exact `volume=` with `volume_tol=`.
- `thickness_min` is sampled (20,000 points), so a pass is strong evidence, not proof. It measures between surfaces that face
  each other within 45 degrees. `tiacad section` gives exact thicknesses at one place.
- A piece's sides are those of its upright bounding box. After `tilt`, `top` is not a face: use a `mark`.
- Nothing checks that a part is held in place, can be assembled, or is strong enough.

## Output

- Formats are 3MF, STL and STEP. There is no DXF, SVG or IGES: export STEP and convert it in FreeCAD. G-code comes from the slicer
  (`scripts/print_part.py`, [PRINTERS.md](docs/developer/PRINTERS.md)).
- STL and STEP hold one piece; 3MF holds every export with its colour.
- A box with **all** its edges filleted, and a whole sphere, export as an STL with hairline cracks where the surfaces meet, though
  the solid is sound. Slicers repair it. To avoid it, fillet the vertical edges and then the top ones instead of `edges=all`.
- `watch` rebuilds the whole language model on each save (TCAD-51).

## The older YAML format

In maintenance, and removed once its models are converted ([ROADMAP.md](ROADMAP.md)). Nothing here will be extended.

- `constraints:` supports flush, offset, coaxial and tangent. A part held by three faces, or by two that are not opposite, is an error.
- Imported components stay at their own origin until a `transform` or constraint moves them.
- `parts:` is required even in a model made only of sketches; name the placeholder with a leading `_`.
- `polygon` and `text` primitives ignore a list-form `origin:`.

Code comments that cite "KNOWN_LIMITATIONS.md #1" to "#24" mean the numbered entries this page used to hold: mostly fixed
YAML bugs, with their causes. They keep their numbers in [YAML_ENGINE_ISSUES.md](docs/archive/YAML_ENGINE_ISSUES.md).
