---
title: "3D printers used with TiaCAD: Flashforge Creator 5 Pro setup and slicer baseline"
type: reference
beth_topics:
  - tiacad
  - 3d-printing
  - flashforge-creator-5-pro
  - slicer-settings
  - orcaslicer
---

# 3D printers

## Flashforge Creator 5 Pro

Four-toolhead tool changer, enclosed. Each filament slot feeds its own head with its own nozzle, so choosing a color also chooses a nozzle.

### Where things stand (2026-12-28)

- Numbered trays 1-48 were made in black. A drawer holds 42 trays. Black filament then ran out.
- Tray numbering continues at 49, with a goal of about 150. Blue (slot 4, 0.4 nozzle) was used for the first tray 49 attempts; on 2026-12-07 Scott switched tray 49 to black on slot 3 (0.8 nozzle).
- The rimmed design's 1.0 mm walls are confirmed fine by a print; with no prime tower the white number is acceptable. It is the tray going forward: `examples/sticker_drawer/sticker_tray_numbered.tiacad` (TiaCAD language), which `tray_batch.py` builds by default, so the commands below need no `--model`. It builds the same solid as the retired `sticker_tray_rim.yaml`; a re-run of trays 51-52 from it gave identical STL volumes and bounding boxes and 55.85 g, with the slicer's time estimate 41 s longer (1 h 24 m 43 s against 1 h 24 m 2 s) because the digit pockets' walls are triangulated from the other end.
- Decided 2026-12-07: no prime tower; 3 bottom layers instead of 4 (ramp top stays at 4), after tray 50 printed fine. The current command is "Same rimmed tray in black" below plus `--process bottom_shell_layers=3`.
- Trays 1-142 are printed (1-127 judged good; 128-142 in the drawer on 2026-12-28). 15 per plate (3 x 5, `--count 15 --center-on-bed`) is the standard plate since trays 53-67; 12 (3 x 4) is the fallback. The goal is a full fourth drawer, through 168: 143-157 (15, 10 h 25 m, 419 g) and 158-168 (11, 7 h 40 m, 308 g) were sliced on 2026-12-28 and are on the USB stick.
- **Current plate command** (black body on slot 3 with the 0.8 nozzle, white number, 3 bottom layers, number depth 0.84): `env -u PYTHONPATH .venv/bin/python scripts/tray_batch.py --first N --count 15 --center-on-bed --body-slot 3 --body-nozzle 0.8 --set inlay=0.84 --process wall_loops=1 --process outer_wall_line_width=125% --process inner_wall_line_width=125% --process wall_generator=arachne --process bottom_shell_layers=3 --tag rim465_08black_bot3_inlay084_15c` (10 h 25 m, 419 g a plate). Copy `sliced/plate_1.gcode` to the stick as `trays_NNN-MMM_15PLATE_RIM_BLACK_slot3_08_bot3_inlay084.gcode` and `cmp` it.
- Number depth is 0.84 (3 layers) from tray 83: with an even count (0.56) OrcaSlicer's alternating head order prints the black around the digits after the white in the final layer; an odd count ends on white (checked in the G-code: last tool T1). Pass `--set inlay=0.84` on the 0.8 body nozzle.
- Next steps are tracked in TCAD-17 (`tt show TCAD-17`).

### Installed setup

Update this table when nozzles or spools change, and `SLOTS` in `scripts/slice_orca.py` with it (a test compares the two).

| Tool / filament slot | Filament color | Nozzle |
|---|---|---|
| 1 | red | 0.4 mm |
| 2 | white | 0.4 mm |
| 3 | black (ran out 2026-12-07; reloaded for tray 49, confirm on the printer) | **0.8 mm** (fitted 2026-12-04) |
| 4 | blue | 0.4 mm |

Filament: SUNLU PLA, 1 kg reels. One spare nozzle: the 0.4 taken off tool 3.

### Printing any part

`scripts/print_part.py` goes from a model to checked G-code (needs `env -u PYTHONPATH` in a TIA shell):

```bash
.venv/bin/python scripts/print_part.py slice MODEL.tiacad [--copy-to /media/USER/STICK]
.venv/bin/python scripts/print_part.py result MODEL.tiacad GCODE_NAME "how it came out"
```

It checks the model's contracts, builds every `export()`, centres them on the bed together, slices, and copies the G-code under a name that says material, color, slot and nozzle. An export's `color=` picks the slot loaded with that color. The model has to export each piece the way up it prints (`tilt(p, toward=back, by=180)` turns a part over). At most two colors, and only the larger one can be on the 0.8 nozzle.

How a part prints goes in `MODEL.print.toml` next to the model: material, supports, slots, OrcaSlicer settings. The keys are in the script's docstring and `examples/spool_holder/spool_holder.print.toml` is an example. Without one a part gets the official OrcaSlicer profile plus this printer's few fixed settings, PLA and no supports.

Each slice adds a row to `print_log.tsv` next to the model (model commit, settings, time, weight, result). Commit it, and record the result after printing.

**Bridges on the 0.8 nozzle.** A one-colour part gets full 0.8 mm bridge lines. A two-colour part on mixed nozzles still gets 0.4 mm
ones, because OrcaSlicer refuses a bridge line wider than the smallest nozzle declared; they carry half the plastic and droop, so
avoid visible bridges there. Over a wide gap, model a break-away comb one layer short of the ceiling with fins about 4 mm apart.

**Read the report before printing.** After every slice `slice_orca.py` prints time, weight, support share and longest bridge line. A large support share means hard-to-remove supports: try another way up first (a small mount went from 24% support to none by printing face down). It refuses a plate, and renames it, in two cases:

- **Placement:** anything printed within 3 mm of the purge line (X 216-256, Y 0) becomes `PURGE_LINE_CLASH_*`.
- **Walls:** `gcode_wall_check.py` slices the body mesh at 25/50/75% height and requires an extrusion within 1 mm of every point of the outline; a missing wall becomes `WALLS_MISSING_*`. The slicer's time and weight do not reveal missing walls. By hand: `.venv/bin/python scripts/gcode_wall_check.py plate_1.gcode body.stl`.

**Materials.** Only PLA has been printed here. `--material PETG`, `ASA` and `ABS` use the official Flashforge profiles and are sliced but unproven. ASA and ABS run a 110 C bed and a 60 C chamber, so the open-door rule for PLA below does not apply to them.

**Files must be under the home directory** (or `/media`, `/mnt`): the OrcaSlicer flatpak cannot see `/tmp`, and the scripts refuse it.

### Slicing a plate of numbered trays

On `theta`, OrcaSlicer 2.5.3 is installed as a user flatpak (`com.orcaslicer.OrcaSlicer`). `scripts/tray_batch.py` builds the trays and calls `scripts/slice_orca.py`, which fetches that release's official profiles into `~/.cache/tiacad/` and applies overrides. Output goes to `examples/sticker_drawer/printing/out/<name>/sliced/plate_1.gcode` (gitignored). Nothing is sent to the printer: copy the G-code to a FAT32 USB stick under a name that says color, slot and nozzle.

**Current candidate: rimmed tray, blue, 0.4 nozzle, no tower** (`--first` and `--count` choose the numbers). These are `tray_batch.py`'s 0.4 defaults (Arachne, 2 wall loops of 0.52 mm, 4 top/bottom, 5% gyroid, no prime tower), so no `--process` flags are needed:

```bash
env -u PYTHONPATH .venv/bin/python scripts/tray_batch.py \
  --first 49 --count 1 --body-slot 4 --tag rim465
```

One tray: estimated 51 min, 27.9 g.

**Same rimmed tray in black on the 0.8 nozzle (slot 3)**, one 1.0 mm wall line and 0.28 mm layers; the number depth becomes 0.56 (two layers). **It needs `wall_generator=arachne`.** With the default classic generator and thin-wall detection off, OrcaSlicer drops a 1.0 mm wall that is asked for as one 1.0 mm line, and the G-code has no side or front walls above the floor. The first tray 49 file (2026-12-07, 35 min, 23.2 g) printed that way; it is renamed `BROKEN_no_walls_*`. Fixed slice: 44 min, 29.2 g, no tower, `printing/out/trays_049-049_rim465_08black_arachne/sliced/plate_1.gcode`:

```bash
env -u PYTHONPATH .venv/bin/python scripts/tray_batch.py \
  --first 49 --count 1 --body-slot 3 --body-nozzle 0.8 --set inlay=0.56 --process wall_loops=1 \
  --process outer_wall_line_width=125% --process inner_wall_line_width=125% --process wall_generator=arachne \
  --tag rim465_08black_arachne
```

**Lighter bottom (current, since tray 50 printed fine):** add `--process bottom_shell_layers=3` to the command above, with `--tag rim465_08black_bot3`. One tray: 43 min, 28.0 g against 29.2 g; trays 51-52 together 1 h 24 m, 55.9 g. For a plate use `--count 12`. A 2-tray layout sits at X 48-208, Y 105-151, clear of the purge line; a 12-tray rim plate has not been sliced yet, so check its front edge before printing.

**12 per plate (3 x 4)** with the command above and `--count 12`: trays 53-64 sliced 2026-12-08 at 8 h 19 m, 335 g; OrcaSlicer's arrange put them at X 6.5-249.5, Y 19.4-216.8, 19 mm from the purge line.

**15 per plate (3 x 5)** needs `--center-on-bed` (tray_batch places the 243.5 x 248.5 mm layout at the bed centre and slices with arrange off; arrange alone left it in the corner, over the purge line). Trays 53-67 sliced that way: 10 h 25 m, 419 g, X 6.5-249.5, Y 4.0-252.0, so 4 mm from the purge line and from the back edge. First layer (2026-12-08): the purge strip did not touch the front-right tray; the finished plate is not yet judged. Per tray it is no faster than 12 (41.7 against 41.6 min); it saves plate swaps.

**No purge for the second head.** The stock start G-code primes only the first head, and a number's head goes straight into the number. A custom purge line was rejected: a 12-tray plate comes within 20 mm of the front and the profile's head clearance is 92 mm.

**Wall generator.** `slice_orca.py` defaults to `wall_generator=arachne`. Plates 1-48 were classic; pass `--process wall_generator=classic` to reproduce one.

The rim model's outside length is fixed at 46.5 mm, the same as trays 19-48. Its first slices (before 2026-12-07) were 45.3 mm long because the inside length was held instead; those files are renamed `SUPERSEDED_45mm_*` under `printing/out/tray_049_rim/`. Use `printing/out/trays_049-049_rim465/tray_049_rim_BLUE_slot4.gcode`.

**Last proven plate settings: mixed 0.8 body / 0.4 numbers, 1.6 mm walls** (trays 19-36; needs the 0.8 on the body slot's head, here slot 3):

These trays were the plain design, now in git history. To reproduce one, first restore it (`git show 18c93f2:examples/sticker_drawer/sticker_tray_numbered.yaml > /tmp/plain_tray.yaml`) and add `--model /tmp/plain_tray.yaml`; without it the command builds today's rim tray with 1.6 mm walls.

```bash
env -u PYTHONPATH .venv/bin/python scripts/tray_batch.py --first 25 --count 12 --body-nozzle 0.8 --tag n08_thin \
  --set wall=1.6 --set inlay=0.56 --process outer_wall_line_width=105% --process inner_wall_line_width=105% \
  --process sparse_infill_density=5% --process enable_prime_tower=1
```

A plate of 12: estimated 9 h 27 m, 448 g.

**Rules that came out of printing:**

- Match wall loops to the wall: 2 for 1.0 mm, 3 for 1.2-1.4 mm on the 0.4 nozzle. Extra loops add a band of plastic inside the ramp. `tray_batch.py`'s 0.4 default is 2, for the 1.0 mm rim tray; pass `wall_loops` for anything thicker.
- The prime tower is off by default. Turn it on with `--process enable_prime_tower=1`; the plates up to tray 48 were sliced with it on.
- The plain tray of trays 1-48 (`sticker_tray_numbered.yaml`, now in git history) held the inside length (43.3), so its outside length followed the wall: 46.9 mm at 1.8, 46.5 at 1.6. Today's rim model holds the outside length instead, so `--set wall=` changes the inside.
- G-code sliced for one nozzle setup must not be run on another.
- With the 0.4 nozzle on all heads, 12 per plate (3 x 4) fits; with the prime tower, 14 and 15 failed to slice.
- The mixed-nozzle profile is hand-built; the official ones assume matching nozzles. The 0.8 needs 2.0 mm retraction, which only took effect as a filament-level override (the script does this).

### After changing a nozzle

Set the size under Settings, Extruder Settings, on the printer. Then run extruder offset calibration with the build plate removed, followed by leveling with it installed ([calibration guide](https://wiki.flashforge.com/en/creator-series/creator-5-series/manual/cal_printer)). The nozzle assembly comes off with two screws ([FAQ](https://wiki.flashforge.com/en/creator-series/creator-5-series/faq_c5p)).

### Loading filament

There is no automatic loading. Hold the extruder lever while feeding the filament in until it stops, release, and check it resists a gentle pull; then set type and color on the screen and tap Load. Loading without the lever caused the first "clog detected" stop.

### PLA: open the printer

Flashforge advises opening the front door and top cover for PLA, because chamber heat can soften it in the extruder and jam it (heat creep). Leave chamber heating off.
See the [filament usage guide](https://wiki.flashforge.com/en/creator-series/creator-5-series/filament_usage_guide) and the [PLA guide](https://wiki.flashforge.com/resource/pictures/filament/print_defect_and_solution/flashforge_pla_usage_guide-en.pdf).

### Print results

| Date | Print | Result (Scott) |
|---|---|---|
| 2026-12-04 | Tray 167, 2.0 mm walls, 0.4 nozzle, black with white number | Came out great; walls maybe beefier than needed |
| 2026-12-04 to 05 | Trays 1-6, mixed 0.8/0.4, 1.8 mm walls, 10% infill | Looked great |
| 2026-12-05 | Trays 7-18, same settings | Not separately reported |
| 2026-12-05 | Trays 19-20, 1.6 mm walls, 5% infill | Looked great |
| 2026-12-05 | Trays 21-24, same | Looked good |
| 2026-12-05 to 06 | Trays 25-36, same, 3 x 4 | Looked great |
| 2026-12-06 | Trays 37-48, same | Started; result not separately reported |
| 2026-12-07 | Tray 49, blue, 1.4 mm, 0.4 nozzle, 5 wall loops | Canceled partway: showed the extra loop band inside the ramp |
| 2026-12-07 | Tray 49, rim, black, 0.8 nozzle, one 1.0 mm line, classic wall generator | "Looks completely insane": the G-code had no side or front walls (classic drops them). Re-sliced with Arachne |
| 2026-12-07 | Tray 49, rim, black, 0.8 nozzle, one 1.0 mm line, Arachne, no tower | Wall thickness is fine. Some stringing, mostly across the front/back openings (older filament). White number "good enough", maybe slightly worse than with the tower; none so far looks great |
| 2026-12-07 | Tray 50, as tray 49 but 3 bottom layers (ramp top 4) | "Seemed fine": 3 bottom layers adopted. Trays 51-52 sliced the same way (1 h 24 m, 55.9 g for both) |
| 2026-12-08 | Trays 51-52, rim, black, 0.8 nozzle, 3 bottom layers | Look fine |
| 2026-12-08 | Trays 53-67, same, 15 per plate centred | Looks good; 15 per plate is the standard. Trays 68-82 sliced the same way (10 h 22 m, 419 g), on the stick |
| 2026-12-09 | Trays 83-97, 15 per plate, number depth 0.84 (3 layers) | Came out great (Scott): 0.84 is the standard. Why: with 2 layers the black around the digits printed after the white; an odd layer count ends on white. Trays 98-112 sliced the same way (10 h 25 m, 419 g) |
| 2026-12-09 to 10 | Trays 98-112, same as 83-97 | Looks good. Trays 113-127 sliced the same way (10 h 25 m, 419 g) |
| 2026-12-10 to 11 | Trays 113-127, same | Look good. Trays 128-142 sliced the same way (10 h 25 m, 419 g) |
| by 2026-12-28 | Trays 128-142, same | Printed and in the drawer; no comment on quality |
| 2026-12-12 | Spool holder base (`examples/spool_holder`), blue slot 4, 0.4 nozzle, 5 wall loops, 15% gyroid, 6 h 32 m, 290.7 g | "Okay": the 1 lb slot fits, the 3 lb slot is 1/8-1/4 in too wide, and the large plate curled at the edges (no brim; TCAD-55) |

### Filament per tray

Slicer estimates, not weighed.

| Settings | Per tray | Trays per kg |
|---|---|---|
| Trays 1-18 (1.8 mm) | about 44 g | about 23 |
| Trays 25-48 (1.6 mm, 5% infill) | about 37 g | about 27 |
| Rimmed 1.0 mm, no tower | about 28 g | about 35 |

A prime tower adds about 5 g per print, whatever the tray count.

### Machine limits

From vendor and reseller listings, not measured here.

| Item | Value |
|---|---|
| Build volume | 256 x 256 x 256 mm, reachable by all four tools |
| Nozzle options | 0.25 / 0.4 / 0.6 / 0.8 mm |
| Max volumetric flow | 32 mm3/s (published); our files cap at 12 |
| Hotend / bed / chamber | 320 C / 120 C / 65 C |

The start G-code draws a purge line along the front edge at X 216-256, Y 0.

### Network

The printer answers a local HTTP API on port 8898 (discovery on UDP 48899). Using it needs LAN Only mode and the access code from the printer's screen, which turns off the phone app; this has not been set up. Community docs: [flashforge-api-docs](https://github.com/Parallel-7/flashforge-api-docs). Keep the access code and serial number out of this public repo.

## Creality CR-6 SE

The earlier sticker tray prints used this printer. Settings, results and the scripted PrusaSlicer workflow (`scripts/slice_print.sh`) are in the [sticker drawer README](../../examples/sticker_drawer/README.md).
