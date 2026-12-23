#!/usr/bin/env python3
"""Accept a converted model: does NEW build the same solids as OLD? (TCAD-38 phase 5)

Builds both files through load_model (either may be YAML or the TiaCAD language) and compares each
named piece: volume, bounding box, and the volume of the symmetric difference (what one has and the
other lacks). Zero symmetric difference is the bar; volume and bbox alone can hide a moved feature.

    env -u PYTHONPATH .venv/bin/python scripts/compare_models.py old.yaml new.tiacad
    ... --part sticker_tray --part number_inlay --set number=118

With no --part, compares OLD's default part and its expect: part, and every name both files export.
Exit status 0 when every compared piece matches, 1 otherwise.
"""

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

SYMDIFF_TOL = 1e-3      # mm^3
LENGTH_TOL = 1e-3       # mm


def _shape(doc, name):
    import cadquery as cq
    names = [name] if name in doc.parts else []
    if not names:               # a YAML pattern is its copies, holes_0, holes_1, ...; the language makes one piece
        names = [p for p in doc.parts.list_parts() if re.fullmatch(rf"{re.escape(name)}(_\d+)+", p)]
    if not names:
        return None
    joined = doc.parts.get(names[0]).geometry
    for other in names[1:]:
        joined = joined.union(doc.parts.get(other).geometry)
    vals = joined.vals()
    return vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)


def _bbox(shape):
    from tiacad_core.utils.geometry import exact_bounding_box
    b = exact_bounding_box(shape)
    return (b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax)


def _symdiff(a, b):
    return sum(s.Volume() for s in a.cut(b).Solids()) + sum(s.Volume() for s in b.cut(a).Solids())


def default_names(old, new):
    names = []
    for doc in (old,):
        names.append(doc.default_part_name())
        expect = doc.expect if isinstance(doc.expect, dict) else {}
        if expect.get("final"):
            names.append(expect["final"])
    shared = set(old.export_config.get("exports", []) or []) & set(new.export_config.get("exports", []) or [])
    names += sorted(shared)
    return list(dict.fromkeys(n for n in names if n))


def compare(old_path, new_path, parts=None, overrides=None, renamed=None):
    """[(name, ok, message)] for each compared piece. `renamed` maps an old name to its new one
    (tiacad convert renames YAML names that are built-in words in the language)."""
    renamed = renamed or {}
    from tiacad_core.loader import load_model
    old = load_model(old_path, param_overrides=dict(overrides or {}))
    new = load_model(new_path, param_overrides=dict(overrides or {}))
    results = []
    for name in parts or default_names(old, new):
        a, b = _shape(old, name), _shape(new, renamed.get(name, name))
        if a is None or b is None:
            results.append((name, False, f"missing in {'old' if a is None else 'new'}"))
            continue
        va, vb = a.Volume(), b.Volume()
        diff = _symdiff(a, b)
        box_ok = all(abs(x - y) < LENGTH_TOL for x, y in zip(_bbox(a), _bbox(b)))
        ok = diff < SYMDIFF_TOL and box_ok
        msg = f"volume {va:.3f} / {vb:.3f}  symdiff {diff:.6f}" + ("" if box_ok else
              f"  bbox {[round(v, 3) for v in _bbox(a)]} vs {[round(v, 3) for v in _bbox(b)]}")
        results.append((name, ok, msg))
    return results


def main():
    from tiacad_core.cli._common import _parse_set_args
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--part", action="append", help="piece name to compare (repeatable)")
    ap.add_argument("--set", action="append", metavar="NAME=VALUE", help="parameter override for both files")
    args = ap.parse_args()
    results = compare(args.old, args.new, args.part, _parse_set_args(args.set))
    for name, ok, msg in results:
        print(f"{'OK ' if ok else 'BAD'} {name:20s} {msg}")
    return 0 if results and all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
