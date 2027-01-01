"""`tiacad measure` — the distance between two pieces, sides, marks or points."""

import json
import traceback
from pathlib import Path

from .output import print_error, print_header


def _measure(doc, first: str, second: str) -> dict:
    """The gap between two pieces, sides, marks or points of a model."""
    from ..language.evaluator import ModelError, Piece, Point, Side, side_center
    import cadquery as cq

    values = []
    for text in (first, second):
        value = doc.evaluate(text)
        if not isinstance(value, (Piece, Side, Point, list)):
            raise ModelError(f"'{text}' is {value!r}; measure takes a piece (plate), a side (plate.top), or a point such as "
                             f"a mark (bolt.start) or a centre (plate.top.center)")
        values.append(Point(value) if isinstance(value, list) else value)
    a, b = values
    result = {'ref1': first, 'ref2': second}
    if isinstance(a, Side) and isinstance(b, Side) and a.dir.name == b.dir.name:
        return {**result, 'distance': abs(float(b) - float(a)), 'along': a.dir.name.lower()}
    a, b = (side_center(v) if isinstance(v, Side) else v for v in (a, b))
    shapes = [v.shape if isinstance(v, Piece) else cq.Vertex.makeVertex(*v) for v in (a, b)]
    result['distance'] = shapes[0].distance(shapes[1])
    if isinstance(a, Point) and isinstance(b, Point):
        result['offset'] = [round(c, 6) + 0.0 for c in b - a]
    return result


def cmd_measure(args):
    """The distance between two pieces, sides, marks or points, e.g. `plate.top` and `lid`."""
    from ..loader import load_model

    input_file = Path(args.input)
    if not input_file.exists():
        print_error(f"File not found: {input_file}")
        return 1
    try:
        result = _measure(load_model(str(input_file)), args.ref1, args.ref2)
    except Exception as e:
        print_error(f"Could not measure: {e}")
        if args.verbose:
            traceback.print_exc()
        return 1
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    print_header(f"\n{args.ref1}  <->  {args.ref2}")
    print(f"  distance:  {result['distance']:.4f}" + (f"  along {result['along']}" if 'along' in result else ""))
    if 'offset' in result:
        print("  offset:    " + "  ".join(f"{axis} {v:g}" for axis, v in zip("xyz", result['offset'])))
    return 0
