"""Grade TiaCAD models against the task checks of the silent-failure CAD benchmark.

The benchmark's check kinds (approx, range, equal, true, cylinder_count, bolt_circle) are
re-implemented here from its grader; its code is not run. Cylinders are found with
tiacad_core.language.features (holes and outward cylinders, grouped by axis and merged along it, as
the benchmark's extractor does). See eval/silent_failure_bench/README.md.

    env -u PYTHONPATH .venv/bin/python scripts/grade_silent_failure_bench.py \\
        eval/silent_failure_bench/tasks eval/silent_failure_bench/models
"""
import glob
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from tiacad_core.language.features import find_cylinders, find_holes  # noqa: E402
from tiacad_core.loader import load_model  # noqa: E402


def properties(path):
    """What the benchmark measures, from the model's default (exported) piece."""
    doc = load_model(path)
    shape = doc.get_part(doc.default_part_name()).geometry.val()
    bb = shape.BoundingBox()
    cylinders = [{"radius": h.d / 2, "height": h.depth, "center": h.point.toTuple()} for h in find_holes(shape)]
    cylinders += [{"radius": c.d / 2, "height": c.length, "center": c.point.toTuple()} for c in find_cylinders(shape)]
    return {"bbox": [bb.xlen, bb.ylen, bb.zlen], "volume": shape.Volume(), "valid_solid": shape.isValid(),
            "solid_count": len(shape.Solids()), "com": shape.Center().toTuple(),
            "bbox_center": bb.center.toTuple(), "cylinders": cylinders}


def scalar(p, name):
    dx, dy, dz = p["bbox"]
    com, bc = p["com"], p["bbox_center"]
    return {"bbox_x": dx, "bbox_y": dy, "bbox_z": dz, "bbox_xy_max": max(dx, dy), "bbox_xy_min": min(dx, dy),
            "volume": p["volume"], "solid_count": p["solid_count"],
            "com_off_x": com[0] - bc[0], "com_off_y": com[1] - bc[1], "com_off_z": com[2] - bc[2]}[name]


def matching(p, c):
    return [y for y in p["cylinders"] if abs(y["radius"] - c["radius"]) <= c.get("radius_tol", 0.5)
            and (c.get("height") is None or abs(y["height"] - c["height"]) <= c.get("height_tol", 1.0))]


def evaluate(c, p):
    """(passed, measured value) for one check."""
    kind = c["kind"]
    if kind == "approx":
        v = scalar(p, c["property"])
        return abs(v - c["target"]) <= c["tol"], v
    if kind == "range":
        v = scalar(p, c["property"])
        return c["lo"] <= v <= c["hi"], v
    if kind == "equal":
        v = scalar(p, c["property"])
        return v == c["target"], v
    if kind in ("true", "false"):
        v = bool(p[c["property"]])
        return v == (kind == "true"), v
    if kind == "cylinder_count":
        n = len(matching(p, c))
        return n == c["target"], n
    if kind == "bolt_circle":
        cs = matching(p, c)
        n = len(cs)
        if n != c["target"]:
            return False, n
        cx = sum(y["center"][0] for y in cs) / n
        cy = sum(y["center"][1] for y in cs) / n
        off = math.hypot(cx - p["com"][0], cy - p["com"][1])
        radii = [math.hypot(y["center"][0] - cx, y["center"][1] - cy) for y in cs]
        dev = max(abs(2 * r - c["pcd"]) for r in radii)
        angles = sorted(math.atan2(y["center"][1] - cy, y["center"][0] - cx) for y in cs)
        gaps = [angles[i + 1] - angles[i] for i in range(n - 1)] + [2 * math.pi - (angles[-1] - angles[0])]
        err = max(abs(math.degrees(g) - 360 / n) for g in gaps)
        ok = dev <= c.get("pcd_tol", 0.5) and off <= c.get("center_tol", 1.5) and err <= c.get("ang_tol", 10)
        return ok, round(2 * sum(radii) / n, 3)
    return False, f"unknown check kind {kind}"


def main(tasks, models):
    total = passed = 0
    for f in sorted(glob.glob(os.path.join(tasks, "*.json"))):
        task = json.load(open(f))
        try:
            p = properties(os.path.join(models, task["id"] + ".tiacad"))
        except Exception as e:  # noqa: BLE001 - a model that does not build fails every check
            print(f"{task['id']:24s} BUILD FAILED {e}")
            total += len(task["checks"])
            continue
        results = [(c["id"],) + evaluate(c, p) for c in task["checks"]]
        failed = [r for r in results if not r[1]]
        total += len(results)
        passed += len(results) - len(failed)
        print(f"{task['id']:24s} {len(results) - len(failed)}/{len(results)}"
              + ("  FAILED: " + ", ".join(f"{i}={v}" for i, _, v in failed) if failed else ""))
    print(f"checks passed {passed}/{total}")
    return passed, total


if __name__ == "__main__":
    ok, n = main(sys.argv[1], sys.argv[2])
    sys.exit(0 if ok == n else 1)
