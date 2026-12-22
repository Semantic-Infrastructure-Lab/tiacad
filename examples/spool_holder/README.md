---
title: "Filament spool holder base"
type: reference
beth_topics:
  - tiacad
  - spool-holder
  - printing
  - slicing
---

# Filament spool holder base

`spool_holder.tiacad` is a printed base with slots for two upright wheel holders (printed rails
with wheels, each 1 in wide and 6.5-7 in long). The spool's two flanges rest on the wheels, one
holder under each flange, so the holders' centre-to-centre spacing is the spool's width:

| Spool | Width = holder spacing | Right holder goes in |
|---|---|---|
| 1 lb (1 kg PLA) | 2.5 in | middle slot |
| 3 lb | 4 in (first print: 1/8-1/4 in too wide; see TCAD-55) | right slot |

The left holder always sits in the left slot. No shim is needed: the slots are the two positions.
Each slot is 1 in deep in a raised housing on a thin plate, which keeps a holder from flopping
over. The `unit_*` pieces in the model are stand-ins for the real holders (fit check only, not
exported; their 50 mm height is a guess). Every size is a named parameter at the top of the file.

## Build and view

```bash
env -u PYTHONPATH ./tiacad verify examples/spool_holder/spool_holder.tiacad
env -u PYTHONPATH ./tiacad build examples/spool_holder/spool_holder.tiacad -p base -o examples/spool_holder/spool_holder_base.stl
```

## Print (Creator 5 Pro)

```bash
env -u PYTHONPATH .venv/bin/python scripts/print_part.py slice examples/spool_holder/spool_holder.tiacad
```

The settings are in `spool_holder.print.toml`. First print, 2026-12-12, blue on slot 4 with the 0.4 nozzle:
6 h 32 m, 290.7 g, wall check OK. A 0.8 nozzle slice (3 loops, 15%) was
6 h 05 m, 306 g. Result: the 1 lb position fits, the 3 lb position is too wide, and the 157 x 208 mm
plate curled at the edges. Open work: TCAD-55. G-code goes in `printing/` (git-ignored).
