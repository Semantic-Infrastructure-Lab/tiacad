#!/usr/bin/env python3
"""Slice a one- or two-color part for the Flashforge Creator 5 Pro with OrcaSlicer (flatpak).

Takes the official OrcaSlicer profiles for the installed version, resolves their
inheritance, applies the settings below, and slices a body STL (plus an optional inlay STL
in a second color) as one object. Then reads the G-code back: prints time, weight, support
share and longest bridge, and refuses a plate that lost a wall or touches the purge line.
Nothing is sent to a printer.

    scripts/slice_orca.py BODY.stl [INLAY.stl] --body-slot 3 --inlay-slot 2 -o OUTDIR

To go from a model straight to checked G-code, use print_part.py.
"""

import argparse
import json
import pathlib
import subprocess
import sys
from typing import NamedTuple

APP = "com.orcaslicer.OrcaSlicer"
PROFILE_TAG = "v2.5.3"  # keep equal to the installed app version
MACHINE = "Flashforge Creator 5 Pro 0.4 nozzle"
PROCESS = "0.20mm Standard @FF C5"
MATERIALS = {
    "PLA": "Generic PLA @FF C5P",
    "PETG": "Flashforge HS PETG @FF C5P",
    "ASA": "Flashforge ASA Basic @FF C5P",
    "ABS": "Flashforge ABS Basic @FF C5P",
}


class Slot(NamedTuple):
    color: str
    hexcode: str        # preview only
    nozzle: str


# What is installed: keep equal to the table in docs/developer/PRINTERS.md.
SLOTS = {1: Slot("red", "#E02020", "0.4"), 2: Slot("white", "#FFFFFF", "0.4"),
         3: Slot("black", "#101010", "0.8"), 4: Slot("blue", "#1F5FD0", "0.4")}

# Any part gets the official profile plus these, which hold for this printer whatever is printed.
# A recipe for one model belongs with that model: tray_batch.py for the trays, MODEL.print.toml for print_part.py.
PROCESS_OVERRIDES = {
    # Arachne centres variable-width lines in thin walls. Classic drops a wall exactly one line
    # wide (tray 49, 2026-12-07: a 1.0 mm wall asked for as one 1.0 mm line printed no walls).
    "wall_generator": "arachne",
    "enable_prime_tower": "0",  # on: --process enable_prime_tower=1 (fallback prime_volume=15, width 20)
    "curr_bed_type": "Textured PEI Plate",
}
FILAMENT_OVERRIDES = {"filament_max_volumetric_speed": ["12"]}  # cautious, for every material
# Mixed nozzles: a 0.8 on the body tool, 0.4 elsewhere. Hand-built (the official profiles assume
# matching nozzles). Line widths are percentages so each tool gets its own; both nozzles share 0.28 layers.
WIDE_PROCESS = {
    "layer_height": "0.28", "initial_layer_print_height": "0.28",
    "wall_loops": "2", "top_shell_layers": "4", "bottom_shell_layers": "4",
    "line_width": "105%", "initial_layer_line_width": "105%", "outer_wall_line_width": "105%",
    "inner_wall_line_width": "105%", "sparse_infill_line_width": "105%",
    "internal_solid_infill_line_width": "105%", "top_surface_line_width": "105%",
    "support_line_width": "105%", "bridge_line_width": "0.4",
}
# OrcaSlicer refuses a bridge line wider than the smallest nozzle on the machine, used or not, so the mixed setup has to
# say 0.4: from the 0.8 nozzle that is half the plastic a line needs, and it droops (a mount's back wall, 2026-12-27).
# A part in one filament has no such limit: every tool is declared as its nozzle.
ONE_NOZZLE = {"bridge_line_width": "100%"}
SUPPORTS = {
    "none": {"enable_support": "0"},
    "bed": {"enable_support": "1", "support_on_build_plate_only": "1"},
    "everywhere": {"enable_support": "1", "support_on_build_plate_only": "0"},
}
FLATPAK_ROOTS = [pathlib.Path.home(), *map(pathlib.Path, ("/media", "/run/media", "/mnt"))]


def visible(path):
    """The absolute path, or a plain refusal when the slicer's flatpak sandbox cannot see it."""
    path = pathlib.Path(path).resolve()
    if not any(path.is_relative_to(root.resolve()) for root in FLATPAK_ROOTS):
        sys.exit(f"{path}: the OrcaSlicer flatpak cannot see this folder; use one under {pathlib.Path.home()}")
    return path


def profile_root():
    """Profiles from the OrcaSlicer source tag (the app ships them packed). Cached after first use."""
    cache = pathlib.Path.home() / ".cache/tiacad" / f"orcaslicer-{PROFILE_TAG}"
    if not cache.exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", PROFILE_TAG, "--filter=blob:none",
                        "--sparse", "https://github.com/OrcaSlicer/OrcaSlicer.git", str(cache)], check=True)
        subprocess.run(["git", "-C", str(cache), "sparse-checkout", "set", "resources/profiles/Flashforge",
                        "resources/profiles/OrcaFilamentLibrary"], check=True)
    return cache / "resources/profiles"


def resolve(root, kind, name):
    for vendor in ("Flashforge", "OrcaFilamentLibrary"):
        hits = sorted((root / vendor / kind).rglob(f"{name}.json"))
        if hits:
            data = json.loads(hits[0].read_text())
            base = resolve(root, kind, data["inherits"]) if data.get("inherits") else {}
            base.update(data)
            base.pop("inherits", None)
            return base
    sys.exit(f"profile not found: {kind}/{name}")


def profiles(root, body_slot, body_nozzle, material="PLA", supports="none", process=(), one_filament=False):
    """The resolved machine, process and four filament profiles; `process` is KEY=VALUE items, last one wins."""
    wide = body_nozzle == "0.8"
    machine = resolve(root, "machine", MACHINE)
    if wide:
        for key, narrow, big in (("nozzle_diameter", "0.4", "0.8"), ("max_layer_height", "0.28", "0.56"),
                                 ("min_layer_height", "0.08", "0.16")):
            machine[key] = [big if one_filament or slot == body_slot else narrow for slot in SLOTS]
    settings = resolve(root, "process", PROCESS)
    settings.update(PROCESS_OVERRIDES, name="TiaCAD part @C5P", **{"from": "User"})
    if wide:
        settings.update(WIDE_PROCESS, **(ONE_NOZZLE if one_filament else {}))
    settings.update(SUPPORTS[supports])
    settings.update(item.split("=", 1) for item in process)
    filaments = []
    for number, slot in SLOTS.items():
        data = resolve(root, "filament", MATERIALS[material])
        data.update(FILAMENT_OVERRIDES, name=f"{material} {slot.color} @C5P",
                    filament_colour=[slot.hexcode], default_filament_colour=[slot.hexcode], **{"from": "User"})
        if wide and number == body_slot:
            # the 0.8 profile's retraction; a machine-level per-tool value did not take effect
            data["filament_retraction_length"] = ["2"]
        filaments.append(data)
    return machine, settings, filaments


def command(out, meshes, slots, name, arrange):
    """The OrcaSlicer command line for profiles already written to `out`."""
    filaments = ";".join(str(out / f"filament{slot}.json") for slot in SLOTS)
    return ["flatpak", "run", APP,
            "--load-settings", f"{out / 'machine.json'};{out / 'process.json'}",
            "--load-filaments", filaments,
            "--load-filament-ids", ",".join(map(str, slots)),
            "--assemble", "--arrange", "1" if arrange else "0", "--ensure-on-bed",
            "--export-statistics", "--slice", "0",
            "--outputdir", str(out), "--export-3mf", name, *map(str, meshes)]


def inspect(gcode, body):
    """Report on the G-code, and set it aside under a telling name if it must not be printed."""
    from gcode_report import PURGE_CLEAR, report
    from gcode_wall_check import check, read_moves, walls_ok
    moves = read_moves(gcode)
    found = report(gcode, moves)
    print(found)
    problem = None
    if found.purge < PURGE_CLEAR:       # OrcaSlicer's arrange once left a 15-tray plate in the corner
        problem = "PURGE_LINE_CLASH_"
    if not walls_ok(check(moves, [body])):      # the slicer can silently drop walls
        problem = "WALLS_MISSING_"
    if problem:
        for path in (gcode, *gcode.parent.glob("*.gcode.3mf")):     # the sliced project holds the same G-code
            path.rename(path.with_name(problem + path.name))
        sys.exit(f"do not print this plate; renamed to {problem}{gcode.name}")
    return found


def slice_part(out, body, inlay=None, *, body_slot=3, inlay_slot=2, body_nozzle=None, material="PLA",
               supports="none", process=(), arrange=True):
    """Slice, check, and return (G-code path, Report). Exits with the reason when the plate is not printable."""
    out = visible(out)
    meshes = [visible(mesh) for mesh in (body, inlay) if mesh]
    out.mkdir(parents=True, exist_ok=True)
    for stale in (*out.glob("*plate_1.gcode"), *out.glob("*.gcode.3mf")):   # never check an earlier run's output
        stale.unlink()
    machine, settings, filaments = profiles(profile_root(), body_slot, body_nozzle or SLOTS[body_slot].nozzle,
                                            material, supports, process, one_filament=inlay is None)
    (out / "machine.json").write_text(json.dumps(machine, indent=1))
    (out / "process.json").write_text(json.dumps(settings, indent=1))
    for number, data in zip(SLOTS, filaments):
        (out / f"filament{number}.json").write_text(json.dumps(data, indent=1))

    name = meshes[0].stem.replace("_body", "") + ".gcode.3mf"
    cmd = command(out, meshes, (body_slot, inlay_slot)[:len(meshes)], name, arrange)
    log = out / "slice.log"
    with log.open("w") as fh:
        fh.write(" ".join(cmd) + "\n")
        fh.flush()
        code = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT).returncode
    gcode = out / "plate_1.gcode"
    if code or not gcode.exists():
        sys.exit(f"slicing failed (exit {code}); see {log}")
    print(gcode)
    return gcode, inspect(gcode, meshes[0])


def main():
    ap = argparse.ArgumentParser(description="Slice a one- or two-color part for the Creator 5 Pro.")
    ap.add_argument("body")
    ap.add_argument("inlay", nargs="?", help="second-color mesh; leave out for a one-color part")
    ap.add_argument("--body-slot", type=int, default=3, choices=SLOTS)
    ap.add_argument("--inlay-slot", type=int, default=2, choices=SLOTS)
    ap.add_argument("-o", "--outdir", required=True)
    ap.add_argument("--no-arrange", action="store_true",
                    help="keep the meshes where they are (bed coordinates) instead of letting OrcaSlicer arrange them")
    ap.add_argument("--body-nozzle", choices=("0.4", "0.8"),
                    help="nozzle on the body slot (default: the one installed there); the other tools stay 0.4")
    ap.add_argument("--material", choices=MATERIALS, default="PLA", help="what is loaded in the slots used")
    ap.add_argument("--supports", choices=SUPPORTS, default="none")
    ap.add_argument("--process", action="append", default=[], metavar="KEY=VALUE",
                    help="extra OrcaSlicer process setting, e.g. inner_wall_line_width=0.515 (repeatable)")
    args = ap.parse_args()
    slice_part(args.outdir, args.body, args.inlay, body_slot=args.body_slot, inlay_slot=args.inlay_slot,
               body_nozzle=args.body_nozzle, material=args.material, supports=args.supports,
               process=args.process, arrange=not args.no_arrange)


if __name__ == "__main__":
    main()
