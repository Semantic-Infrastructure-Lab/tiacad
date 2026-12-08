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


PURGE_X, PURGE_Y = (216.0, 256.0), 0.0      # the stock start G-code's purge line (Creator 5 Pro)
PURGE_CLEAR = 3.0                           # mm a tray must keep from it


def purge_clearance(gcode):
    """Closest printed point (after the start G-code) to the purge line, in mm, and the tray extents."""
    import re
    x = y = 0.0
    printing, best, xs, ys = False, float("inf"), [], []
    for line in open(gcode):
        if line.startswith(";LAYER_CHANGE"):
            printing = True
        m = re.match(r"G[01]\s(.*)", line)
        if not (printing and m):
            continue
        words = dict((t[0], float(t[1:])) for t in m.group(1).split(";")[0].split() if t[0] in "XYE" and len(t) > 1)
        x, y = words.get("X", x), words.get("Y", y)
        if words.get("E", 0) > 0 and ("X" in words or "Y" in words):
            xs.append(x)
            ys.append(y)
            dx = max(PURGE_X[0] - x, 0.0, x - PURGE_X[1])
            best = min(best, (dx * dx + (y - PURGE_Y) ** 2) ** 0.5)
    return best, (min(xs), max(xs), min(ys), max(ys))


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

    extra = [arg for item in args.process for arg in ("--process", item)]
    if args.center_on_bed:
        extra.append("--no-arrange")
    subprocess.run([sys.executable, str(REPO / "scripts/slice_orca.py"), str(body_stl), str(inlay_stl), *extra,
                    "--body-slot", str(args.body_slot), "--inlay-slot", "2", "--body-nozzle", args.body_nozzle, "-o", str(work / "sliced")], check=True)

    gcode = work / "sliced" / "plate_1.gcode"
    # OrcaSlicer's arrange once left a 15-tray plate in the corner, over the purge line.
    clear, (x0, x1, y0, y1) = purge_clearance(gcode)
    print(f"placement: trays X {x0:.1f}-{x1:.1f}, Y {y0:.1f}-{y1:.1f}; {clear:.1f} mm from the purge line")
    if clear < PURGE_CLEAR:
        bad = gcode.with_name("PURGE_LINE_CLASH_plate_1.gcode")
        gcode.rename(bad)
        sys.exit(f"a tray comes within {clear:.1f} mm of the purge line; renamed to {bad.name}. Do not print it.")

    # The slicer can silently drop walls (see gcode_wall_check.py); refuse a plate that lost any.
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
