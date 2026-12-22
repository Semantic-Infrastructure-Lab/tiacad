#!/usr/bin/env python3
"""Check that sliced G-code actually prints the walls of the model it came from.

Slices the body mesh at a few heights, walks each cross-section's outline, and checks that
every point of it has an extrusion move within `--tol` mm on the matching G-code layer. A
wall the slicer dropped (OrcaSlicer's classic generator drops a wall exactly one line width
thick) leaves a stretch of outline with nothing near it, and the check fails.

The slicer arranges the part on the bed, so G-code and mesh are aligned by the XY bounding
box of all model extrusions against the mesh's. Skirt, brim, prime tower and support moves are
ignored: supports have layers of their own at slightly different heights.

    .venv/bin/python scripts/gcode_wall_check.py plate_1.gcode body.stl [more.stl ...]
"""

import argparse
import re
import sys
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
import trimesh

IGNORED_TYPES = ("Skirt", "Brim", "Prime tower", "Custom", "Support")   # by prefix: Support interface, ...
MOVE = re.compile(r"([XYZE])(-?(?:\d+\.?\d*|\.\d+))")   # E.06648: no leading zero


@dataclass
class LayerResult:
    z: float
    covered: float          # fraction of outline points with an extrusion within tol
    worst_gap: float        # largest distance from an outline point to any extrusion, mm
    gap_at: tuple           # mesh XY of that point


class Move(NamedTuple):
    """One extruding XY move."""
    kind: str               # the slicer's ;TYPE:, e.g. "Outer wall"
    z: float                # the layer's ;Z:
    x0: float
    y0: float
    x1: float
    y1: float
    e: float                # filament fed, mm


def read_moves(path):
    """Every extruding XY move after the start G-code. Extrusion must be relative (M83), as OrcaSlicer writes it.

    The layer is the slicer's `;Z:` marker, not the Z word of a move: z-hops (OrcaSlicer lifts
    with G2/G3 arcs) would otherwise file a layer's moves under the hop height. Arcs are taken
    as their chord, which is close enough for a distance check at millimetre tolerance."""
    moves, z, x, y, kind, printing = [], 0.0, 0.0, 0.0, "", False
    with open(path) as fh:
        for line in fh:
            if line.startswith(";TYPE:"):
                kind = line[6:].strip()
            elif line.startswith(";LAYER_CHANGE"):
                printing = True
            elif line.startswith(";Z:"):
                z = round(float(line[3:]), 3)
            elif line.startswith("M82"):
                raise SystemExit(f"{path}: absolute extrusion (M82) is not supported")
            elif line.startswith(("G0", "G1", "G2", "G3")):
                p = {k: float(v) for k, v in MOVE.findall(line.split(";", 1)[0])}
                nx, ny = p.get("X", x), p.get("Y", y)
                if printing and not line.startswith("G0") and p.get("E", 0) > 0 and (nx, ny) != (x, y):
                    moves.append(Move(kind, z, x, y, nx, ny, p["E"]))
                x, y = nx, ny
    if not moves:
        raise SystemExit(f"{path}: no extrusion moves found")
    return moves


def model_layers(moves):
    """The part's own moves as {layer_z: array of segments [[x0, y0, x1, y1], ...]}."""
    layers = {}
    for m in moves:
        if not m.kind.startswith(IGNORED_TYPES):
            layers.setdefault(m.z, []).append(m[2:6])
    return {z: np.array(segments) for z, segments in layers.items()}


def outline_points(mesh, z, step=0.5):
    """Points every `step` mm along the mesh's cross-section outline at height z."""
    section = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if section is None:
        return np.empty((0, 2))
    pts = []
    for path in section.discrete:
        seg = np.diff(path[:, :2], axis=0)
        for start, d in zip(path[:-1, :2], seg):
            n = max(1, int(np.ceil(np.hypot(*d) / step)))
            pts.extend(start + d * t for t in np.arange(n) / n)
    return np.array(pts)


def distances(points, segments):
    """Distance from each point to the nearest segment."""
    a, b = segments[:, :2], segments[:, 2:]
    ab = b - a
    denom = np.maximum((ab ** 2).sum(1), 1e-12)
    best = np.full(len(points), np.inf)
    for i in range(0, len(points), 512):            # chunked to bound memory
        p = points[i:i + 512, None, :]
        t = np.clip(((p - a) * ab).sum(2) / denom, 0, 1)
        d = np.linalg.norm(p - (a + t[..., None] * ab), axis=2)
        best[i:i + 512] = d.min(1)
    return best


def check(moves, stls, fractions=(0.25, 0.5, 0.75), tol=1.0):
    mesh = trimesh.util.concatenate([trimesh.load_mesh(s) for s in stls])
    layers = model_layers(moves)
    allseg = np.concatenate(list(layers.values()))
    g_lo = np.minimum(allseg[:, :2], allseg[:, 2:]).min(0)
    g_hi = np.maximum(allseg[:, :2], allseg[:, 2:]).max(0)
    shift = (g_lo + g_hi) / 2 - (mesh.bounds[0, :2] + mesh.bounds[1, :2]) / 2   # mesh XY -> G-code XY
    zs = np.array(sorted(layers))
    height = mesh.bounds[1, 2] - mesh.bounds[0, 2]
    results = []
    for f in fractions:
        target = mesh.bounds[0, 2] + f * height
        lz = zs[np.argmin(abs(zs - target))]
        below = zs[zs < lz]
        mid = (lz + (below.max() if len(below) else 0.0)) / 2      # the middle of that layer
        pts = outline_points(mesh, mid)
        if not len(pts):
            continue
        d = distances(pts + shift, layers[lz])
        i = int(d.argmax())
        results.append(LayerResult(float(lz), float((d <= tol).mean()), float(d[i]), tuple(float(v) for v in pts[i].round(1))))
    return results


def walls_ok(results, min_cover=0.98):
    """Print one line per checked layer; True when every outline is covered."""
    ok = bool(results)
    for r in results:
        good = r.covered >= min_cover
        ok &= good
        print(f"  z={r.z:6.2f}  outline covered {r.covered:6.1%}  worst gap {r.worst_gap:5.2f} mm at {r.gap_at}"
              + ("" if good else "  <-- MISSING WALL"))
    print("walls OK" if ok else "WALLS MISSING: do not print this G-code")
    return ok


def main():
    ap = argparse.ArgumentParser(description="Check that G-code prints the model's walls.")
    ap.add_argument("gcode")
    ap.add_argument("stl", nargs="+", help="the body mesh(es) that were sliced (not the inlay)")
    ap.add_argument("--tol", type=float, default=1.0, help="max mm from outline to an extrusion (default 1.0)")
    ap.add_argument("--min-cover", type=float, default=0.98, help="fraction of outline that must be covered")
    args = ap.parse_args()
    sys.exit(0 if walls_ok(check(read_moves(args.gcode), args.stl, tol=args.tol), args.min_cover) else 1)


if __name__ == "__main__":
    main()
