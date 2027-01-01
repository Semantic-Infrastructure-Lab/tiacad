---
title: "TiaCAD glossary"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - glossary
---

# TiaCAD glossary

The words used about the TiaCAD language. For the words *in* it, see [LANGUAGE_REFERENCE.md](LANGUAGE_REFERENCE.md)
or `./tiacad help`. The retired YAML format's terms are in [YAML_REFERENCE.md](../archive/YAML_REFERENCE.md).

| Term | Means |
|---|---|
| **Model** | One `.tiacad` file. |
| **Piece** | A solid with a name, or several solids treated as one. Boxes, joins and finished parts are all pieces. |
| **Join** | `a + b` (together), `a - b` (cut b out of a), `a & b` (only what they share). |
| **Cutter** | A piece made to be subtracted, such as what `drill` returns. |
| **Side** | `plate.top`: where that side of the piece's bounding box is, and the surface there to draw or drill on. |
| **Side word** | `left right front back bottom top`. Front is the low-Y side, facing you. |
| **Bounding box** | The smallest upright box around a piece. Sides and sizes are read from it, so a tilted piece's `top` is not a face. |
| **Mark** | A named point carried by a piece. It follows the piece when that is moved or tilted, so other parts can attach to it. |
| **Profile** | A flat shape (`rect`, `circle`, `polygon`, `text`) to be extruded, revolved, swept or lofted. |
| **Plane** | Where a profile is drawn: `XY`, `YZ`, `XZ` or a side of a piece. |
| **Parameter** | A top-level name bound to a number or text. `--set NAME=VALUE` and `use(..., NAME=value)` change it. |
| **Component** | A model read by another with `use()`. Its public names and marks are what it offers. |
| **Export** | A piece the model makes. Everything else is a step on the way. |
| **Contract** | All the `expect(...)` lines of a model. `verify` measures the finished solids against them. |
| **Relation** | A check between two pieces: `touching`, `clearance`, `no_overlap`, `coaxial`. |
| **Probe** | A piece intersected with a thin column, to check a height or thickness at one spot. |
| **Watertight** | The surface closes with no gaps, so a slicer can tell inside from outside. |
| **Membrane** | A skin thinner than 0.05 mm, usually left by a cutter that stops just short of a face. |
| **Knife edge** | Where two faces meet at a sharp angle and almost no thickness. `thickness_min` finds it; it will not print. |
| **Golden** | A recorded result (volume, size, mesh hash) that tests compare a model's build against. |
