---
title: "TiaCAD standard library"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - standard-library
---

# The standard library

Parts to read with `use()`, from any model, by a path that starts with `std/`:

```python
bolt = use("std/hardware/m3_screw.tiacad", length=12).screw
nut = use("std/hardware/m3_nut.tiacad").nut
seated = place(bolt, seat=[10, 10, 6])
```

Use them to check that a part fits its hardware (`no_overlap`, `clearance`, `coaxial`). Threads are not modelled: shafts and
bores are plain. A piece is placed by a side, or by one of its marks.

| File | Piece | Marks | Sizes you can set |
|---|---|---|---|
| [m3_screw](hardware/m3_screw.tiacad), [m4_screw](hardware/m4_screw.tiacad), [m5_screw](hardware/m5_screw.tiacad) | `screw` | `seat` under the head, `start` at the tip | `length`, `head_height`, `head_radius`, `shaft_radius` |
| [m6_bolt](hardware/m6_bolt.tiacad) | `bolt` | the same | the same |
| [m3_nut](hardware/m3_nut.tiacad), [m4_nut](hardware/m4_nut.tiacad), [m5_nut](hardware/m5_nut.tiacad), [m6_nut](hardware/m6_nut.tiacad) | `nut` | `start`, `end` of the bore | `diameter` (across the corners), `thickness`, `bore_radius` |
| [m3_washer](hardware/m3_washer.tiacad) | `washer` | `start`, `end` | `outer_radius`, `inner_radius`, `thickness` |
| [m3_standoff](hardware/m3_standoff.tiacad) | `standoff` | `foot`, `seat` | `height`, `outer_radius`, `bore_radius` |
| [mounting_bracket](hardware/mounting_bracket.tiacad) | `bracket` | none | `width`, `base_depth`, `flange_height`, `thickness` |

Renaming a piece, a mark or a size breaks the models that use it. YAML models import the same files as `tiacad://std/hardware/m3_screw`.
