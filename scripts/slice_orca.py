#!/usr/bin/env python3
"""Slice a two-color part for the Flashforge Creator 5 Pro with OrcaSlicer (flatpak).

Takes the official OrcaSlicer profiles for the installed version, resolves their
inheritance, applies the settings below, and slices a body STL plus an inlay STL as
one object with two parts. Writes a sliced project (.gcode.3mf) and the resolved
profiles. Nothing is sent to a printer.

    scripts/slice_orca.py BODY.stl [INLAY.stl] --body-slot 3 --inlay-slot 2 -o OUTDIR
"""

import argparse
import json
import pathlib
import subprocess
import sys

APP = "com.orcaslicer.OrcaSlicer"
PROFILE_TAG = "v2.5.3"  # keep equal to the installed app version
MACHINE = "Flashforge Creator 5 Pro 0.4 nozzle"
PROCESS = "0.20mm Standard @FF C5"
FILAMENT = "Generic PLA @FF C5P"
SLOT_COLORS = {1: ("red", "#E02020"), 2: ("white", "#FFFFFF"),
               3: ("black", "#101010"), 4: ("blue", "#1F5FD0")}
# 0.4 nozzle defaults: the rimmed 1.0 mm tray (sticker_tray_numbered.tiacad), two 0.52 mm wall lines.
# Match wall_loops to the wall (2 for 1.0 mm, 3 for 1.2-1.4 mm): extra loops lay a band of
# plastic inside the ramp. Thicker trays pass --process overrides (docs/developer/PRINTERS.md).
PROCESS_OVERRIDES = {
    # Arachne centres variable-width lines in thin walls. Classic drops a wall exactly one line
    # wide (tray 49, 2026-12-07: a 1.0 mm wall asked for as one 1.0 mm line printed no walls).
    # Plates 1-48 were sliced with classic; pass --process wall_generator=classic to reproduce them.
    "wall_generator": "arachne",
    "wall_loops": "2",
    "outer_wall_line_width": "0.52",
    "inner_wall_line_width": "0.52",
    "top_shell_layers": "4",
    "bottom_shell_layers": "4",
    "sparse_infill_density": "5%",
    "sparse_infill_pattern": "gyroid",
    "enable_prime_tower": "0",  # on: --process enable_prime_tower=1 (fallback prime_volume=15, width 20)
    "curr_bed_type": "Textured PEI Plate",
}
FILAMENT_OVERRIDES = {"filament_max_volumetric_speed": ["12"]}  # SUNLU PLA, cautious
# Mixed nozzles: a 0.8 on the body tool, 0.4 elsewhere. Hand-built (the official profiles assume
# matching nozzles). Line widths are percentages so each tool gets its own; both nozzles share 0.28 layers.
WIDE_PROCESS = {
    "layer_height": "0.28", "initial_layer_print_height": "0.28",
    "wall_loops": "2", "top_shell_layers": "4", "bottom_shell_layers": "4",
    "line_width": "105%", "initial_layer_line_width": "105%", "outer_wall_line_width": "116%",
    "inner_wall_line_width": "116%", "sparse_infill_line_width": "105%",
    "internal_solid_infill_line_width": "105%", "top_surface_line_width": "105%",
    "support_line_width": "105%", "bridge_line_width": "0.4",
}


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


def main():
    ap = argparse.ArgumentParser(description="Slice a two-color part for the Creator 5 Pro.")
    ap.add_argument("body")
    ap.add_argument("inlay", nargs="?", help="second-colour mesh; leave out for a one-colour part")
    ap.add_argument("--body-slot", type=int, default=3, choices=SLOT_COLORS)
    ap.add_argument("--inlay-slot", type=int, default=2, choices=SLOT_COLORS)
    ap.add_argument("-o", "--outdir", required=True)
    ap.add_argument("--no-arrange", action="store_true",
                    help="keep the meshes where they are (bed coordinates) instead of letting OrcaSlicer arrange them")
    ap.add_argument("--body-nozzle", choices=("0.4", "0.8"), default="0.4",
                    help="nozzle fitted on the body slot; the other tools stay 0.4")
    ap.add_argument("--process", action="append", default=[], metavar="KEY=VALUE",
                    help="extra OrcaSlicer process setting, e.g. inner_wall_line_width=0.515 (repeatable)")
    args = ap.parse_args()

    out = pathlib.Path(args.outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    root = profile_root()

    def write(filename, data):
        path = out / filename
        path.write_text(json.dumps(data, indent=1))
        return str(path)

    wide = args.body_nozzle == "0.8"
    printer = resolve(root, "machine", MACHINE)
    if wide:
        for key, narrow, big in (("nozzle_diameter", "0.4", "0.8"), ("max_layer_height", "0.28", "0.56"),
                                 ("min_layer_height", "0.08", "0.16")):
            printer[key] = [big if slot == args.body_slot else narrow for slot in SLOT_COLORS]
    machine = write("machine.json", printer)
    process = resolve(root, "process", PROCESS)
    process.update(PROCESS_OVERRIDES, name="Sticker tray 0.20 @C5P", **{"from": "User"})
    if wide:
        process.update(WIDE_PROCESS)
    process.update(item.split("=", 1) for item in args.process)
    process = write("process.json", process)
    filaments = []
    for slot, (color, hexcode) in SLOT_COLORS.items():
        data = resolve(root, "filament", FILAMENT)
        data.update(FILAMENT_OVERRIDES, name=f"SUNLU PLA {color} @C5P",
                    filament_colour=[hexcode], default_filament_colour=[hexcode], **{"from": "User"})
        if wide and slot == args.body_slot:
            # the 0.8 profile's retraction; a machine-level per-tool value did not take effect
            data["filament_retraction_length"] = ["2"]
        filaments.append(write(f"filament{slot}.json", data))

    name = pathlib.Path(args.body).stem.replace("_body", "") + ".gcode.3mf"
    meshes = [str(pathlib.Path(mesh).resolve()) for mesh in (args.body, args.inlay) if mesh]
    cmd = ["flatpak", "run", APP,
           "--load-settings", f"{machine};{process}",
           "--load-filaments", ";".join(filaments),
           "--load-filament-ids", ",".join(str(slot) for slot in (args.body_slot, args.inlay_slot)[:len(meshes)]),
           "--assemble", "--arrange", "0" if args.no_arrange else "1", "--ensure-on-bed",
           "--export-statistics", "--slice", "0",
           "--outputdir", str(out), "--export-3mf", name,
           *meshes]
    log = out / "slice.log"
    with log.open("w") as fh:
        fh.write(" ".join(cmd) + "\n")
        fh.flush()
        code = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT).returncode
    if code or not (out / name).exists():
        sys.exit(f"slicing failed (exit {code}); see {log}")
    print(out / name)


if __name__ == "__main__":
    main()
