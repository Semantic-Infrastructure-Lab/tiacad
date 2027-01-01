---
title: "TiaCAD language examples"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - examples
---

# TiaCAD language examples

Complete models. Each one builds, passes its own checks with no warnings, and is compared with a recorded result by the
tests. Open the one closest to what you need, then change it.

```bash
./tiacad verify examples/language/box_with_lid.tiacad
./tiacad render examples/language/box_with_lid.tiacad
```

## Start here

| Model | What it is | Shows |
|---|---|---|
| [mounting_plate](mounting_plate.tiacad) | Plate with corner holes and a boss | `drill`, `fillet` where two pieces meet; the [quick start](../../docs/user/LANGUAGE_QUICKSTART.md)'s example |
| [shelf_bracket](shelf_bracket.tiacad) | L bracket with a rib | Placing by sides, a drawn profile; the [tutorial](../../docs/user/TUTORIAL.md)'s example |
| [box_with_lid](box_with_lid.tiacad) | Electronics box, screw posts, lid | Two parts that must fit, checking the fit closed, exporting both the way up they print |

## Parts

| Model | What it is | Shows |
|---|---|---|
| [bolt_circle_plate](bolt_circle_plate.tiacad) | Plate with holes on a circle | `ring` |
| [control_knob](control_knob.tiacad) | Knob for a D-shaped shaft | A slot cut into a side, `ring` for the grip, checking the fit on the shaft |
| [cable_clip](cable_clip.tiacad) | Snap-in clip with a countersunk screw | `path` with `line` and `arc`, `cone` for the countersink |
| [pipe_strap](pipe_strap.tiacad) | Two-eared strap | `mirror`, and keeping both halves |
| [fan_guard](fan_guard.tiacad) | 40 mm fan guard | `turn`, `ngon` nut traps, checking them with a nut and screw from the [standard library](../../tiacad_core/stdlib/README.md) |
| [soap_dish](soap_dish.tiacad) | Oval dish with drain slots | `ellipse`, a leaning wall with `taper`, `shell` |
| [pipe_flange](pipe_flange.tiacad) | Flange with a blended hub | `where(a, b)` for a join and for a cut's rim |
| [guitar_hanger](guitar_hanger.tiacad) | Wall hanger with raised arms | `tilt`, and checking where a tilted part ended up |
| [guitar_hanger_braced](guitar_hanger_braced.tiacad) | A stronger one, with braces and countersunk screws | Checking a part against what it works with: the guitar's neck, and the screwdriver |
| [bolted_shelf_mount](bolted_shelf_mount.tiacad) | Equipment bracket with two ribs | Bolts from the standard library seated by a mark, and room for the socket that turns them |
| [toy_brick](toy_brick.tiacad) | Hollow studded brick | `inset` from below, `row`, `&` to trim |
| [duck_call](duck_call.tiacad) | Turned insert with a stepped bore | `revolve`, order of rounding and boring |
| [bud_vase](bud_vase.tiacad) | Vase with a curved shoulder | `path` with `arc` spun by `revolve`; two arcs that meet with no corner, and a wall of one thickness |
| [bent_pipe](bent_pipe.tiacad) | Bent rod | `sweep` |
| [square_to_round](square_to_round.tiacad) | Duct adapter shape | `loft` |
| [hull_fairing](hull_fairing.tiacad) | Hollow cover for a circuit board | `hull`, and the same hull again, smaller, for the inside |
| [text_on_faces](text_on_faces.tiacad) | Labelled cube | Raised and engraved `text` on different sides |

## Assemblies and components

| Model | What it is | Shows |
|---|---|---|
| [bolted_bracket](bolted_bracket.tiacad) | Bolt through a tilted bracket | Marks, `coaxial`, `touching` |
| [bracket_part](bracket_part.tiacad) | The bracket it uses | A component that marks where to attach |
| [ball_joint](ball_joint.tiacad) | Ball stud and the cup that holds it | `sphere`, `offset` to make the clearance, checking the pair assembled |
| [window_box](window_box.tiacad) | Electronics box with a clear window and a gasket | Three materials in one file, a pane let into a wall, a groove and what goes in it |
| [egg_cup](egg_cup.tiacad) | An egg and its cup | Halves of an `ellipse` spun with `revolve`, a hollow the shape of what it holds |
| [sealed_cap](sealed_cap.tiacad) | Tube cap with an O-ring | `torus`, measuring how far the ring is squeezed |
| [pcb_assembly](pcb_assembly.tiacad) | Board on standoffs with screws | `use` with sizes, `copies`, checks between all the parts |
| [m3_standoff](m3_standoff.tiacad), [m3_screw](m3_screw.tiacad) | The hardware it uses | Small parametric components |
| [sticker_fit_check](sticker_fit_check.tiacad) | Two bins, divider and clip together | Proving designed clearances before printing |
| [sticker_bin](sticker_bin.tiacad), [sticker_divider](sticker_divider.tiacad), [sticker_clip](sticker_clip.tiacad) | Its three parts | Marks as the interface between parts |

## In production

- [The numbered sticker tray](../sticker_drawer/README.md): two colours, a ramp, a number set from the command line.
- [The spool holder](../spool_holder/README.md): a printed base with its slicer settings.
