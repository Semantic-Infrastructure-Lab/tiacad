"""Features measured on a finished solid, independent of how the model built them.

A hole is found from the geometry alone: cylindrical faces whose material lies outside the cylinder
(the surface faces its own axis), grouped by axis line and diameter, that wrap the full 360 degrees.
So a hole made by drill(), by subtracting a cylinder, or by a revolve is found the same way, and a
rounded inside corner (a quarter cylinder) is not a hole. This is what expect(holes_in(...)) checks and
what `tiacad describe` lists: a check written as literal numbers against the result, so a model that
puts a hole in the wrong place, the wrong size, or stops it short fails whatever code made it.
"""

import math
from dataclasses import dataclass
from typing import List, Optional

import cadquery as cq

_TOL = 1e-3                     # mm and radians: grouping faces into one hole
_AXES = {'Z': ('bottom', 'top'), 'X': ('left', 'right'), 'Y': ('front', 'back')}


@dataclass
class Hole:
    d: float
    axis: cq.Vector             # unit direction, sign normalised (first non-zero component > 0)
    point: cq.Vector            # on the axis, at the middle of the hole's length
    depth: float                # length of the cylindrical wall along the axis
    through: bool               # a rod just under d along the whole axis meets no material
    opens: Optional[str] = None # a blind hole: the side word its open end faces ('top', ...)

    def axis_word(self) -> Optional[str]:
        """'Z' for a hole running bottom to top, and so on; None when not along a world axis."""
        for name, v in (('X', (1, 0, 0)), ('Y', (0, 1, 0)), ('Z', (0, 0, 1))):
            if abs(abs(self.axis.dot(cq.Vector(*v))) - 1) < _TOL:
                return name
        return None

    def off_axis(self, p) -> float:
        """Distance from point p to this hole's axis line (its coordinate along the axis is ignored)."""
        v = cq.Vector(*p) - self.point
        return (v - self.axis * v.dot(self.axis)).Length

    def describe(self) -> str:
        word = self.axis_word()
        runs = f"{_AXES[word][0]} to {_AXES[word][1]}" if word else \
            "along [" + ", ".join(f"{c:.3g}" for c in self.axis.toTuple()) + "]"
        kind = "through" if self.through else \
            f"blind, {self.depth:.4g} deep" + (f", open at the {self.opens}" if self.opens else "")
        at = [round(c, 3) for c in self.point.toTuple()]
        return f"d {self.d:.4g} {kind}, {runs}, axis through {at}"


def _signed(v: cq.Vector) -> cq.Vector:
    for c in v.toTuple():
        if abs(c) > _TOL:
            return v if c > 0 else -v
    return v


def _cylinder_of(face):
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.GeomAbs import GeomAbs_Cylinder
    s = BRepAdaptor_Surface(face.wrapped)
    if s.GetType() != GeomAbs_Cylinder:
        return None
    c = s.Cylinder()
    loc, dirn = c.Axis().Location(), c.Axis().Direction()
    u0, u1, v0, v1 = s.FirstUParameter(), s.LastUParameter(), s.FirstVParameter(), s.LastVParameter()
    p = s.Value((u0 + u1) / 2, (v0 + v1) / 2)
    return (cq.Vector(loc.X(), loc.Y(), loc.Z()), cq.Vector(dirn.X(), dirn.Y(), dirn.Z()),
            c.Radius(), u1 - u0, cq.Vector(p.X(), p.Y(), p.Z()))


def _clear(shape, start, direction, r, span) -> bool:
    """Does a rod of radius just under r from `start` along `direction` meet no material?"""
    rod = cq.Solid.makeCylinder(r * 0.98, span, start, direction)
    common = shape.intersect(rod)
    return not common.Solids() or common.Volume() < 1e-6


def _opening(shape, mid, axis, r) -> tuple:
    """(through, the side word a blind hole opens toward or None). Half rods from the middle of the
    hole: through if neither meets material; open toward the end whose half rod is clear."""
    span = shape.BoundingBox().DiagonalLength + 1
    up, down = _clear(shape, mid, axis, r, span), _clear(shape, mid, -axis, r, span)
    if up and down:
        return True, None
    word = None
    for name, (lo, hi) in _AXES.items():
        v = cq.Vector(*[1.0 if a == name else 0.0 for a in 'XYZ'])
        if abs(abs(axis.dot(v)) - 1) < _TOL:
            positive = (axis.dot(v) > 0) == up
            word = hi if positive else lo
    return False, word if (up or down) else None


def _round_faces(shape, inward: bool):
    """Full-circle cylindrical surfaces of the shape, one per stretch along its axis: inward (holes,
    the surface faces its axis) or outward (the material is inside: a pin, a hub, a disc's rim).
    Faces on one axis with one radius are merged where their stretches overlap or touch, so a hole
    split into two half-faces is one hole, and two bearing seats at either end of a shaft are two."""
    groups = {}
    for face in shape.Faces():
        cyl = _cylinder_of(face)
        if cyl is None:
            continue
        loc, dirn, r, sweep, p = cyl
        axis = _signed(dirn.normalized())
        radial = (p - loc) - axis * (p - loc).dot(axis)
        if (face.normalAt(p).dot(radial) < 0) != inward:
            continue
        foot = loc - axis * loc.dot(axis)              # where the axis line crosses the plane through 0
        key = tuple(round(c, 3) for c in axis.toTuple() + foot.toTuple()) + (round(r, 3),)
        ts = [(e.positionAt(t) - foot).dot(axis) for e in face.Edges() for t in (0.0, 0.5, 1.0)]
        groups.setdefault(key, {'axis': axis, 'foot': foot, 'r': r, 'spans': []})['spans'].append(
            [min(ts), max(ts), sweep])
    out = []
    for g in groups.values():
        merged = []
        for lo, hi, sweep in sorted(g['spans']):
            if merged and lo <= merged[-1][1] + _TOL:
                merged[-1][1] = max(merged[-1][1], hi)
                merged[-1][2] += sweep
            else:
                merged.append([lo, hi, sweep])
        for lo, hi, sweep in merged:
            if sweep < 2 * math.pi - _TOL:              # part of a circle: a rounded corner or a slot end
                continue
            out.append((2 * g['r'], g['axis'], g['foot'] + g['axis'] * ((lo + hi) / 2), hi - lo))
    return out


def find_holes(shape) -> List[Hole]:
    holes = []
    for d, axis, mid, length in _round_faces(shape, inward=True):
        through, opens = _opening(shape, mid, axis, d / 2)
        holes.append(Hole(d=d, axis=axis, point=mid, depth=length, through=through, opens=opens))
    holes.sort(key=lambda h: (-h.d, h.point.x, h.point.y, h.point.z))
    return holes


@dataclass
class Round:
    """An outward cylindrical surface: a pin or shaft section, a hub, the rim of a disc."""
    d: float
    axis: cq.Vector
    point: cq.Vector
    length: float

    axis_word = Hole.axis_word
    off_axis = Hole.off_axis

    def describe(self) -> str:
        word = self.axis_word()
        runs = f"{_AXES[word][0]} to {_AXES[word][1]}" if word else \
            "along [" + ", ".join(f"{c:.3g}" for c in self.axis.toTuple()) + "]"
        return f"d {self.d:.4g}, {self.length:.4g} long, {runs}, centre {[round(c, 3) for c in self.point.toTuple()]}"


def find_cylinders(shape) -> List[Round]:
    found = [Round(d=d, axis=a, point=m, length=n) for d, a, m, n in _round_faces(shape, inward=False)]
    found.sort(key=lambda c: (-c.d, c.point.x, c.point.y, c.point.z))
    return found


def check_cylinders(shape, d: float, count: Optional[int] = None, length: Optional[float] = None,
                    at=None, axis: Optional[str] = None, tol: float = 0.1) -> List[str]:
    """Problems with the outward cylinders of diameter d (and `length`, if given) in `shape`."""
    found = find_cylinders(shape)
    match = [c for c in found if abs(c.d - d) <= tol and (axis is None or c.axis_word() == axis)
             and (length is None or abs(c.length - length) <= tol)]
    problems = []
    want = len(at) if at is not None and count is None else (1 if count is None and at is None else count)
    what = f"d {d:g}" + (f", {length:g} long" if length is not None else "") + (f" along {axis}" if axis else "")
    if len(match) != want:
        problems.append(f"{len(match)} cylinders of {what}, expected {want}")
    if at is not None:
        free = list(match)
        for p in at:
            best = min(free, key=lambda c: c.off_axis(p), default=None)
            if best is None or best.off_axis(p) > tol:
                problems.append(f"no cylinder of {what} with its axis through {list(p)}")
            else:
                free.remove(best)
    if problems:
        problems.append("cylinders found: " + ("; ".join(c.describe() for c in found) if found else "none"))
    return problems


def check_holes(shape, d: float, count: Optional[int] = None, at=None, through: Optional[bool] = None,
                depth: Optional[float] = None, axis: Optional[str] = None, opens: Optional[str] = None,
                tol: float = 0.1) -> List[str]:
    """Problems with the holes of diameter d in `shape`; an empty list when they are as stated.
    With neither `count` nor `at` there must be at least one: a check that finds nothing has checked nothing.
    `depth` and `opens` describe a blind hole, so a hole that goes through fails them.
    `at` is a list of points the holes' axes pass through (the coordinate along the axis is
    ignored, as for drill(at=)); `axis` is 'X', 'Y' or 'Z'."""
    found = find_holes(shape)
    match = [h for h in found if abs(h.d - d) <= tol and (axis is None or h.axis_word() == axis)]
    problems = []
    want = len(at) if at is not None and count is None else count
    if want is not None and len(match) != want:
        problems.append(f"{len(match)} holes of d {d:g}{' along ' + axis if axis else ''}, expected {want}")
    if want is None and not match:
        problems.append(f"no hole of d {d:g}{' along ' + axis if axis else ''} (count=0 says there must be none)")
    if at is not None:
        free = list(match)
        for p in at:
            best = min(free, key=lambda h: h.off_axis(p), default=None)
            if best is None or best.off_axis(p) > tol:
                near = f" (nearest axis {best.off_axis(p):.3f} away)" if best else ""
                problems.append(f"no hole of d {d:g} at {list(p)}{near}")
            else:
                free.remove(best)
    for h in match:
        if through is not None and h.through != through:
            problems.append(f"hole {h.describe()}: expected {'through' if through else 'blind'}")
        if h.through and through is not False and (depth is not None or opens is not None):
            problems.append(f"hole {h.describe()}: expected blind, because {'depth=' if depth is not None else 'open='} is given")
        if depth is not None and not h.through and abs(h.depth - depth) > tol:
            problems.append(f"hole {h.describe()}: depth {h.depth:.4g}, expected {depth:g}")
        if opens is not None and not h.through and h.opens != opens:
            problems.append(f"hole {h.describe()}: expected open at the {opens}")
    if problems:
        problems.append("holes found: " + ("; ".join(h.describe() for h in found) if found else "none"))
    return problems
