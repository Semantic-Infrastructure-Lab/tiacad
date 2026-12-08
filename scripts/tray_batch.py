#!/usr/bin/env python3
"""Build and slice a plate of consecutively numbered sticker trays for the Creator 5 Pro.

Builds each tray with TiaCAD, lays the trays out in a grid (numbers run left to right,
front to back), merges the bodies and the number inlays into one STL each, and slices
them with slice_orca.py, then checks the G-code still prints every wall (gcode_wall_check.py)
and refuses the plate if not. Nothing is sent to a printer.

    .venv/bin/python scripts/tray_batch.py --first 1 --count 6
"""

import argparse
import os
import pathlib
import subprocess
import sys

import trimesh

REPO = pathlib.Path(__file__).resolve().parents[1]
MODEL = REPO / "examples/sticker_drawer/sticker_tray_numbered.tiacad"
OUT = REPO / "examples/sticker_drawer/printing/out"
BED = 256.0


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
    ap.add_argument("--body-slot", type=int, default=3, choices=(1, 2, 3, 4), help="filament slot for the tray")
    ap.add_argument("--body-nozzle", choices=("0.4", "0.8"), default="0.4")
    ap.add_argument("--tag", default="", help="suffix for the output name, e.g. n08")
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
    body_stl, inlay_stl = work / f"{name}_body.stl", work / f"{name}_number.stl"
    merged.export(body_stl)
    trimesh.util.concatenate(inlays).export(inlay_stl)
    print(f"{args.count} trays, layout {width:.1f} x {depth:.1f} mm")

    extra = [arg for item in args.process for arg in ("--process", item)]
    subprocess.run([sys.executable, str(REPO / "scripts/slice_orca.py"), str(body_stl), str(inlay_stl), *extra,
                    "--body-slot", str(args.body_slot), "--inlay-slot", "2", "--body-nozzle", args.body_nozzle, "-o", str(work / "sliced")], check=True)

    # The slicer can silently drop walls (see gcode_wall_check.py); refuse a plate that lost any.
    gcode = work / "sliced" / "plate_1.gcode"
    print(f"wall check: {gcode}")
    check = subprocess.run([sys.executable, str(REPO / "scripts/gcode_wall_check.py"), str(gcode), str(body_stl)])
    if check.returncode:
        bad = gcode.with_name("WALLS_MISSING_plate_1.gcode")
        gcode.rename(bad)
        for project in gcode.parent.glob("*.gcode.3mf"):   # the sliced project holds the same G-code
            project.rename(project.with_name("WALLS_MISSING_" + project.name))
        sys.exit(f"walls missing from the sliced plate; renamed to {bad.name}. Do not print it.")


if __name__ == "__main__":
    main()
