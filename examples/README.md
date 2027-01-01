---
title: "TiaCAD examples"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - examples
---

# TiaCAD examples

| Folder | Holds |
|---|---|
| [language/](language/README.md) | **Start here.** Complete models in the TiaCAD language, listed by what they show |
| [sticker_drawer/](sticker_drawer/README.md) | The production sticker trays, with print history |
| [spool_holder/](spool_holder/README.md) | A printed spool holder base |
| `*.yaml`, `thingiverse_rebuilds/` | Models in the older YAML format, kept until they are converted ([plan](../docs/architecture/LANGUAGE_MIGRATION.md)). Do not copy these for a new model |
| [trust/](trust/) | The simplest possible models, one for each thing the kernel does, each saying what its picture should show; [SIGNOFF](trust/SIGNOFF.md) records who looked |
| `validation/` | Small models the tests measure, with each expected number worked out by hand in its comments. Its `negative*/` folders are broken on purpose, and YAML |

Five YAML files are known to be built wrong, and say so on their first line with a pointer to the correct version:
`pcb_standoff_assembly`, `guitar_hanger_named_points`, `lego_brick_2x1`, `lego_brick_3x1` and `text_operation_multi_face`.
