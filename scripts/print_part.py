#!/usr/bin/env python3
"""Model to checked G-code for any part on the Creator 5 Pro, and a log of what was printed.

    scripts/print_part.py slice MODEL.tiacad                     # build, check, slice, log
    scripts/print_part.py slice MODEL.tiacad --copy-to /media/me/STICK
    scripts/print_part.py result MODEL.tiacad GCODE_NAME "fits; slight sag"

`slice` checks the model's contracts, builds every export(), centres them on the bed together
(so a second color stays aligned), and slices with slice_orca.py. The model exports each piece the
way up it prints. An export's color picks the filament slot loaded with that color.

How a part is printed goes in MODEL.print.toml next to it, all of it optional:

    material = "PLA"            # PLA, PETG, ASA, ABS
    supports = "none"           # none, bed, everywhere
    out = "../out/sliced"       # relative to this file; default printing/out beside the model
    [slots]                     # export name = slot, when the color does not decide it
    housing = 3
    [process]                   # OrcaSlicer process settings
    sparse_infill_density = "15%"

The log is print_log.tsv next to the model: commit it. One row per G-code file; slicing the same
name again replaces its row until a result is recorded.
"""

import argparse
import csv
import datetime
import filecmp
import os
import pathlib
import shutil
import subprocess
import sys
import tomllib

import trimesh

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO), str(REPO / "scripts")]

from slice_orca import MATERIALS, SLOTS, SUPPORTS, slice_part, visible  # noqa: E402

BED = 256.0
PRINT_KEYS = {"material", "supports", "out", "slots", "process"}
LOG_COLUMNS = ["date", "gcode", "model_commit", "set", "material", "slots", "supports", "process",
               "time", "grams", "support", "bridge_mm", "result"]


def print_file(model):
    """MODEL.print.toml as a dict ({} without one); an unknown key or value is an error, not a silent default."""
    path = model.with_suffix(".print.toml")
    spec = tomllib.loads(path.read_text()) if path.exists() else {}
    unknown = set(spec) - PRINT_KEYS
    if unknown:
        sys.exit(f"{path}: unknown {sorted(unknown)}; keys are {sorted(PRINT_KEYS)}")
    for key, allowed in (("material", MATERIALS), ("supports", SUPPORTS)):
        if key in spec and spec[key] not in allowed:
            sys.exit(f"{path}: {key} = {spec[key]!r}; choose from {list(allowed)}")
    return spec


def slot_for(name, rgba, chosen):
    """The slot an export prints from: the one named for it, else the slot loaded with its color."""
    from tiacad_core.parser.color_parser import ColorParser
    if name in chosen:
        if chosen[name] not in SLOTS:
            sys.exit(f"{name}: no slot {chosen[name]}; slots are {list(SLOTS)}")
        return chosen[name]
    if rgba:
        for number, slot in SLOTS.items():
            if tuple(ColorParser().parse(slot.color).to_rgba()[:3]) == tuple(rgba[:3]):
                return number
    loaded = ", ".join(f"{number} {slot.color}" for number, slot in SLOTS.items())
    sys.exit(f"{name}: its color is not loaded (slots: {loaded}); pass --slot {name}=N or set it in the print file")


def build(model, overrides, chosen, parts):
    """Check the contracts and build every export. Returns {slot: mesh}, centred on the bed together."""
    from tiacad_core.cli.build import _check_stl_watertight
    from tiacad_core.loader import load_model
    from tiacad_core.testing.contracts import check_contract
    doc = load_model(str(model), param_overrides=overrides)
    if doc.expect:
        result = check_contract(doc)
        print(result.summary())
        if not result.ok:
            sys.exit(1)
    exports = (doc.export_config or {}).get("exports") or [doc.default_part_name()]
    unknown = set(chosen) - set(exports)
    if unknown:
        sys.exit(f"no export named {sorted(unknown)}; {model.name} exports {exports}")
    slots = {}
    for name in exports:
        slot = slot_for(name, doc.get_part(name).metadata.get("color"), chosen)
        path = parts / f"{name}.stl"
        doc.export_stl(str(path), part_name=name)
        _check_stl_watertight(path)
        slots.setdefault(slot, []).append(trimesh.load_mesh(path))
    slots = {slot: trimesh.util.concatenate(meshes) for slot, meshes in slots.items()}
    whole = trimesh.util.concatenate(list(slots.values()))
    if max(whole.extents) > BED:
        sys.exit(f"{' x '.join(f'{v:.1f}' for v in whole.extents)} mm does not fit the {BED:.0f} mm cube")
    low, high = whole.bounds
    for mesh in slots.values():
        mesh.apply_translation([BED / 2 - (low[0] + high[0]) / 2, BED / 2 - (low[1] + high[1]) / 2, -low[2]])
    return slots


def model_commit(model):
    """The model folder's commit, marked -dirty when a .tiacad or print file there has uncommitted changes."""
    def git(*args):
        return subprocess.run(["git", "-C", str(model.parent), *args], capture_output=True, text=True).stdout.strip()
    commit = git("rev-parse", "--short", "HEAD") or "none"
    return commit + ("-dirty" if git("status", "--porcelain", "--", "*.tiacad", "*.toml") else "")


def read_log(path):
    if not path.exists():
        return []
    with path.open(newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def write_log(path, rows):
    fresh = path.with_suffix(".tmp")
    with fresh.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, LOG_COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    fresh.replace(path)


def log_slice(path, row):
    """Add the row, replacing an earlier slice of the same G-code name that has no result yet."""
    rows = [r for r in read_log(path) if r["gcode"] != row["gcode"] or r["result"]]
    write_log(path, rows + [row])


def log_result(path, gcode, text):
    """Record what came off the printer on the newest row for that G-code name."""
    rows = read_log(path)
    for row in reversed(rows):
        if row["gcode"] == gcode:
            row["result"] = f"{row['result']}; {text}" if row["result"] else text
            write_log(path, rows)
            return
    sys.exit(f"{path}: no G-code named {gcode}; it has {[r['gcode'] for r in rows]}")


def cmd_slice(args):
    from tiacad_core.cli._common import _parse_set_args
    model = args.model.resolve()
    spec = print_file(model)
    material = args.material or spec.get("material", "PLA")
    supports = args.supports or spec.get("supports", "none")
    process = [f"{k}={v}" for k, v in spec.get("process", {}).items()] + args.process
    chosen = {**spec.get("slots", {}), **{name: int(slot) for name, slot in (s.split("=", 1) for s in args.slot)}}

    out = visible(args.outdir or model.parent / spec.get("out", "printing/out")) / (args.tag or model.stem)
    (out / "parts").mkdir(parents=True, exist_ok=True)
    slots = build(model, _parse_set_args(args.set), chosen, out / "parts")
    if len(slots) > 2:
        sys.exit(f"exports use slots {sorted(slots)}; slice_orca.py takes a body and one inlay color")
    body, *inlay = sorted(slots, key=lambda slot: -slots[slot].volume)
    if inlay and SLOTS[inlay[0]].nozzle != "0.4":
        sys.exit(f"the smaller color is on slot {inlay[0]}, which has a {SLOTS[inlay[0]].nozzle} nozzle; "
                 "the mixed-nozzle profile only covers a 0.8 on the body")
    paths = {}
    for slot, mesh in slots.items():
        paths[slot] = out / f"{model.stem}_slot{slot}.stl"
        mesh.export(paths[slot])

    print(f"{material}, " + ", ".join(f"slot {s} {SLOTS[s].color} {SLOTS[s].nozzle}" for s in (body, *inlay)))
    gcode, found = slice_part(out / "sliced", paths[body], paths[inlay[0]] if inlay else None, body_slot=body,
                              inlay_slot=inlay[0] if inlay else 2, material=material, supports=supports,
                              process=process, arrange=False)
    used = "_".join(f"{SLOTS[s].color.upper()}_slot{s}_{SLOTS[s].nozzle.replace('.', '')}" for s in (body, *inlay))
    named = out / f"{args.tag or model.stem}_{material}_{used}.gcode"
    shutil.copyfile(gcode, named)
    log_slice(model.parent / "print_log.tsv", {
        "date": datetime.date.today().isoformat(), "gcode": named.name, "model_commit": model_commit(model),
        "set": " ".join(args.set), "material": material, "slots": " ".join(map(str, (body, *inlay))),
        "supports": supports, "process": " ".join(process), "time": found.time, "grams": f"{found.grams:.1f}",
        "support": f"{found.support:.0%}", "bridge_mm": f"{found.bridge:.0f}", "result": ""})
    print(f"ready: {named}")
    if args.copy_to:
        copy = args.copy_to / named.name
        shutil.copyfile(named, copy)
        os.sync()
        if not filecmp.cmp(named, copy, shallow=False):
            sys.exit(f"{copy} differs from the original: do not print it")
        print(f"copied: {copy}")


def main():
    ap = argparse.ArgumentParser(description="Model to checked G-code for the Creator 5 Pro, with a print log.")
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("slice", help="build, check, slice and log a model")
    s.add_argument("model", type=pathlib.Path)
    s.add_argument("-o", "--outdir", type=pathlib.Path, help="overrides the print file's `out`")
    s.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="model parameter override")
    s.add_argument("--slot", action="append", default=[], metavar="EXPORT=N", help="filament slot for an export")
    s.add_argument("--material", choices=MATERIALS)
    s.add_argument("--supports", choices=SUPPORTS)
    s.add_argument("--process", action="append", default=[], metavar="KEY=VALUE", help="OrcaSlicer process setting")
    s.add_argument("--tag", help="name for this variant (default: the model's name)")
    s.add_argument("--copy-to", type=pathlib.Path, metavar="DIR", help="also copy the G-code there and compare it")
    s.set_defaults(run=cmd_slice)
    r = sub.add_parser("result", help="record how a print came out")
    r.add_argument("model", type=pathlib.Path)
    r.add_argument("gcode", help="G-code file name, as in print_log.tsv")
    r.add_argument("text")
    r.set_defaults(run=lambda a: log_result(a.model.resolve().parent / "print_log.tsv", a.gcode, a.text))
    args = ap.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
