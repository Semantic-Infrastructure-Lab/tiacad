"""Grade TiaCAD models against the silent-failure benchmark's checks, in TiaCAD's own environment.

A quick gate for the test suite, which has no build123d. The checks are evaluated by the
benchmark's own grader (eval/silent_failure_bench/upstream/benchmark/grader.py, standard library
only). The properties are measured as the benchmark's extractor (upstream/benchmark/_extract.py)
measures them: in particular every cylindrical face counts, grouped by its axis line and merged along
it, not only the holes and outward cylinders TiaCAD's own feature checks find (an inside fillet is
neither). The evaluation itself grades through STEP with the extractor unchanged
(eval/silent_failure_bench/check_harness.py, run_eval.py).

    env -u PYTHONPATH .venv/bin/python scripts/grade_silent_failure_bench.py \\
        eval/silent_failure_bench/tasks eval/silent_failure_bench/tasks_placement eval/silent_failure_bench/models
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "eval", "silent_failure_bench", "upstream"))

from benchmark.grader import grade  # noqa: E402
from benchmark.schema import load_suite  # noqa: E402

from OCP.BRep import BRep_Tool  # noqa: E402
from OCP.BRepTools import BRepTools  # noqa: E402
from OCP.GeomAbs import GeomAbs_Cylinder  # noqa: E402
from OCP.GeomAdaptor import GeomAdaptor_Surface  # noqa: E402

from tiacad_core.loader import load_model  # noqa: E402


def cylinders(shape):
    """Cylindrical faces as the benchmark's extractor reports them (its algorithm, MIT licence,
    upstream/benchmark/_extract.py): grouped by radius and axis line, overlapping spans merged."""
    groups = {}
    for face in shape.Faces():
        ad = GeomAdaptor_Surface(BRep_Tool.Surface_s(face.wrapped))
        if ad.GetType() != GeomAbs_Cylinder:
            continue
        cyl = ad.Cylinder()
        r, loc, d = cyl.Radius(), cyl.Axis().Location(), cyl.Axis().Direction()
        dx, dy, dz = d.X(), d.Y(), d.Z()
        flip = (dz, dy, dx) < (0.0, 0.0, 0.0)
        if flip:
            dx, dy, dz = -dx, -dy, -dz
        t0 = loc.X() * d.X() + loc.Y() * d.Y() + loc.Z() * d.Z()
        foot = (loc.X() - t0 * d.X(), loc.Y() - t0 * d.Y(), loc.Z() - t0 * d.Z())
        _, _, vmin, vmax = BRepTools.UVBounds_s(face.wrapped)
        lo, hi = t0 + vmin, t0 + vmax
        if flip:
            lo, hi = -hi, -lo
        key = (round(r, 3), round(dx, 3), round(dy, 3), round(dz, 3), *(round(f, 2) for f in foot))
        groups.setdefault(key, {"radius": r, "dir": (dx, dy, dz), "foot": foot, "spans": []})["spans"].append((lo, hi))
    out = []
    for g in groups.values():
        spans = sorted(g["spans"])
        merged = [list(spans[0])]
        for lo, hi in spans[1:]:
            if lo <= merged[-1][1] + 1e-3:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
        for lo, hi in merged:
            mid = (lo + hi) / 2
            out.append({"radius": g["radius"], "height": hi - lo,
                        "center": [f + mid * a for f, a in zip(g["foot"], g["dir"])]})
    return out


def properties(path):
    """What the benchmark measures, from the model's default (exported) piece."""
    doc = load_model(path)
    shape = doc.get_part(doc.default_part_name()).geometry.val()
    bb = shape.BoundingBox()
    return {"bbox": [bb.xlen, bb.ylen, bb.zlen], "volume": shape.Volume(), "valid_solid": shape.isValid(),
            "solid_count": len(shape.Solids()), "com": shape.Center().toTuple(),
            "bbox_center": bb.center.toTuple(), "cylinders": cylinders(shape)}


def main(tasks, models):
    """`tasks` is one task directory or a list of them."""
    total = passed = 0
    for task in [t for d in ([tasks] if isinstance(tasks, str) else tasks) for t in load_suite(d)]:
        try:
            props = properties(os.path.join(models, task.id + ".tiacad"))
        except Exception as e:  # noqa: BLE001 - a model that does not build fails every check
            props = None
            print(f"{task.id:24s} BUILD FAILED {e}")
        result = grade(task, props)
        failed = result.failed_checks()
        total += len(result.checks)
        passed += len(result.checks) - len(failed)
        print(f"{task.id:24s} {len(result.checks) - len(failed)}/{len(result.checks)}"
              + ("  FAILED: " + ", ".join(f"{c.id} ({c.reason})" for c in failed) if failed else ""))
    print(f"checks passed {passed}/{total}")
    return passed, total


if __name__ == "__main__":
    main(sys.argv[1:-1], sys.argv[-1])
