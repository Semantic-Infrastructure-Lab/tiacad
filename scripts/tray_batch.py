#!/usr/bin/env python3
"""Build and slice a plate of consecutively numbered sticker trays for the Creator 5 Pro.

Builds each tray with TiaCAD, lays the trays out in a grid (numbers run left to right,
front to back), merges the bodies and the number inlays into one STL each, and slices
them with slice_orca.py, which refuses a plate that lost a wall or touches the purge line.
Nothing is sent to a printer.

    .venv/bin/python scripts/tray_batch.py --first 1 --count 6
"""

import argparse
import os
import pathlib
import subprocess
import sys

import trimesh

from slice_orca import SLOTS, slice_part

REPO = pathlib.Path(__file__).resolve().parents[1]
MODEL = REPO / "examples/sticker_drawer/sticker_tray_numbered.tiacad"
OUT = REPO / "examples/sticker_drawer/printing/out"
BED = 256.0

# The tray recipe, on top of slice_orca.py's defaults; --process items come after it and win.
TRAY = ["sparse_infill_density=5%", "sparse_infill_pattern=gyroid"]
TRAY_NOZZLE = {
    # Two 0.52 mm lines make the 1.0 mm wall. Match wall_loops to the wall (2 for 1.0 mm, 3 for 1.2-1.4 mm):
    # extra loops lay a band of plastic inside the ramp (docs/developer/PRINTERS.md).
    "0.4": ["wall_loops=2", "outer_wall_line_width=0.52", "inner_wall_line_width=0.52",
            "top_shell_layers=4", "bottom_shell_layers=4"],
    "0.8": ["outer_wall_line_width=116%", "inner_wall_line_width=116%"],
}


def build(model, number, part, path, overrides):
    # PYTHONPATH is dropped: an outside `secrets` package can shadow the stdlib one numpy imports.
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    cmd = [str(REPO / "tiacad"), "build", str(model), "-p", part, "-o", str(path),
           "--set", f'number="{number}"']  # inner quotes keep a plain number as text
    for item in overrides:
        cmd += ["--set", item]
    result = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if result.returncode or not path.exists():
        sys.exit(f"build failed for tray {number} ({part}):\n{result.stdout}{result.stderr}")
    return trimesh.load_mesh(path)


def main():
    ap = argparse.ArgumentParser(description="Build and slice a plate of numbered sticker trays.")
    ap.add_argument("--first", type=int, required=True, help="first tray number")
    ap.add_argument("--count", type=int, default=6)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--gap", type=float, default=4.0, help="mm between trays")
    ap.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="model parameter override")
    ap.add_argument("--process", action="append", default=[], metavar="KEY=VALUE", help="OrcaSlicer process override")
    ap.add_argument("--model", type=pathlib.Path, default=MODEL, help="tray model with a `number` parameter")
    ap.add_argument("--body-slot", type=int, default=3, choices=SLOTS, help="filament slot for the tray")
    ap.add_argument("--body-nozzle", choices=("0.4", "0.8"), help="default: the one installed on the body slot")
    ap.add_argument("--tag", default="", help="suffix for the output name, e.g. n08")
    ap.add_argument("--center-on-bed", action="store_true",
                    help="place the layout at the bed centre and keep it there (OrcaSlicer's arrange put a "
                         "15-tray plate in the corner, over the purge line)")
    args = ap.parse_args()

    numbers = range(args.first, args.first + args.count)
    name = f"trays_{numbers[0]:03d}-{numbers[-1]:03d}" + (f"_{args.tag}" if args.tag else "")
    work = OUT / name
    (work / "parts").mkdir(parents=True, exist_ok=True)

    bodies, inlays = [], []
    for i, number in enumerate(numbers):
        body = build(args.model, number, "sticker_tray", work / "parts" / f"{number:03d}_body.stl", args.set)
        inlay = build(args.model, number, "number_inlay", work / "parts" / f"{number:03d}_number.stl", args.set)
        size = body.extents
        offset = [(i % args.cols) * (size[0] + args.gap), (i // args.cols) * (size[1] + args.gap), 0]
        body.apply_translation(offset)
        inlay.apply_translation(offset)
        bodies.append(body)
        inlays.append(inlay)

    merged = trimesh.util.concatenate(bodies)
    width, depth = merged.extents[:2]
    if width > BED or depth > BED:
        sys.exit(f"layout {width:.1f} x {depth:.1f} mm does not fit the {BED:.0f} mm bed")
    if args.center_on_bed:
        lo, hi = merged.bounds
        shift = [BED / 2 - (lo[0] + hi[0]) / 2, BED / 2 - (lo[1] + hi[1]) / 2, -lo[2]]
        merged.apply_translation(shift)
        for inlay in inlays:
            inlay.apply_translation(shift)
    body_stl, inlay_stl = work / f"{name}_body.stl", work / f"{name}_number.stl"
    merged.export(body_stl)
    trimesh.util.concatenate(inlays).export(inlay_stl)
    print(f"{args.count} trays, layout {width:.1f} x {depth:.1f} mm")

    nozzle = args.body_nozzle or SLOTS[args.body_slot].nozzle
    slice_part(work / "sliced", body_stl, inlay_stl, body_slot=args.body_slot, inlay_slot=2, body_nozzle=nozzle,
               process=[*TRAY, *TRAY_NOZZLE[nozzle], *args.process], arrange=not args.center_on_bed)


if __name__ == "__main__":
    main()
