"""
A second interpretation of a TiaCAD language model, on the manifold3d kernel.

:mod:`differential` compares a model built by CadQuery/OpenCascade with the same model built by
manifold3d, a mesh kernel that shares no code with it. This module does the second building: it walks each named piece's expression and makes the solid again, with its own code for every
word, so a mistake in how the language drives OpenCascade (a rotation the wrong way, a pattern about
the wrong axis, a cut the kernel drops) shows up as a difference.

Two things are taken from the first build rather than worked out again: the model has already been
read and checked, so nothing here reports a mistake in it; and a named *number* has the value it had
there, which is how `--set` and use(..., size=5) overrides reach this build. Positions read from
pieces inside an expression (`plate.top`) come from the manifold3d solid.

Words without an independent version (fillet, chamfer, shell, offset, sweep, loft, text) raise
:class:`Unsupported` with the reason; they are reported, never approximated.
"""

from __future__ import annotations

import ast
import math
from typing import Any, Dict, List, Sequence

import numpy as np

from ..language.evaluator import FIXED, MATH, Namespace, Piece, run, used_file

SEGMENTS = 256      # a multiple of 4, so a round piece's outermost points lie exactly on the axes

# side word -> (axis, sign); front faces the viewer, -Y
SIDES = {"left": (0, -1), "right": (0, 1), "front": (1, -1), "back": (1, 1), "bottom": (2, -1), "top": (2, 1)}
SIZES = {"width": 0, "depth": 1, "height": 2}
CENTRES = {"cx": 0, "cy": 1, "cz": 2}


class Unsupported(Exception):
    """The piece uses a word this module has no independent version of."""


def _unit(word: str) -> np.ndarray:
    axis, sign = SIDES[word]
    return np.eye(3)[axis] * sign


def _rotation(axis: np.ndarray, degrees: float) -> np.ndarray:
    """Right-handed rotation about a unit axis through the origin (Rodrigues)."""
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    a = math.radians(degrees)
    return np.eye(3) + math.sin(a) * k + (1 - math.cos(a)) * (k @ k)


class Solid:
    """A manifold3d solid and the named points that move with it."""

    def __init__(self, shape, marks=None):
        self.shape, self.marks = shape, dict(marks or {})

    @property
    def low(self) -> np.ndarray:
        return np.array(self.shape.bounding_box()[:3])

    @property
    def high(self) -> np.ndarray:
        return np.array(self.shape.bounding_box()[3:])

    @property
    def centre(self) -> np.ndarray:
        return (self.low + self.high) / 2

    @property
    def mass_centre(self) -> np.ndarray:
        """Where the material is centred: it moves when a feature is in the wrong place, though volume and box do not."""
        mesh = self.shape.to_mesh()
        a, b, c = np.array(mesh.vert_properties, float)[:, :3][np.array(mesh.tri_verts)].transpose(1, 0, 2)
        volumes = np.einsum("ij,ij->i", a, np.cross(b, c))
        return (volumes[:, None] * (a + b + c) / 4).sum(axis=0) / volumes.sum()

    def transformed(self, matrix: np.ndarray, about=(0, 0, 0), shift=(0, 0, 0)) -> "Solid":
        """p -> matrix (p - about) + about + shift."""
        about, shift = np.array(about, float), np.array(shift, float)
        offset = about + shift - matrix @ about
        return Solid(self.shape.transform(np.column_stack([matrix, offset])),
                     {name: matrix @ p + offset for name, p in self.marks.items()})

    def moved(self, shift) -> "Solid":
        return self.transformed(np.eye(3), shift=shift)


class Side(float):
    """A side's position, which also knows its piece: what drill() goes into."""

    def __new__(cls, piece: Solid, word: str):
        axis, sign = SIDES[word]
        side = super().__new__(cls, (piece.high if sign > 0 else piece.low)[axis])
        side.piece, side.word = piece, word
        return side

    @property
    def center(self) -> np.ndarray:
        point = self.piece.centre.copy()
        point[SIDES[self.word][0]] = float(self)
        return point


def _section(loops):
    """A manifold3d CrossSection of these outlines. It fills what runs anticlockwise, and a mirrored plane turns every loop round."""
    import manifold3d as m
    loops = [np.asarray(p, float) for p in loops]
    area = sum((p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum() for p in loops)
    return m.CrossSection([p if area > 0 else p[::-1] for p in loops])


class Outline:
    """A flat shape: outlines in the two directions u and v of a plane, `level` along `out` from 0."""

    def __init__(self, loops, u, v, out, level):
        import manifold3d as m
        self.u, self.v, self.out, self.level = u, v, out, level
        self.section = loops if isinstance(loops, m.CrossSection) else _section(loops)

    def loops(self) -> List[np.ndarray]:
        """The outlines as points of the model."""
        return [p[:, :1] * self.u + p[:, 1:] * self.v + self.out * self.level for p in map(np.array, self.section.to_polygons())]

    def joined(self, other: "Outline", op: str) -> "Outline":
        there = Outline([np.column_stack([p @ self.u, p @ self.v]) for p in other.loops()], self.u, self.v, self.out, self.level)
        section = self.section + there.section if op == "+" else self.section - there.section
        return Outline(section, self.u, self.v, self.out, self.level)


def _plane(plane, at=0):
    """(u, v, out, level) of XY, YZ, XZ or a side. A positive extrude goes toward `out`; on a side u runs left to right as
    seen from outside."""
    x, y, z = np.eye(3)
    if isinstance(plane, Side):
        out = _unit(plane.word)
        v = y if plane.word in ("top", "bottom") else z
        return np.cross(v, out), v, out, float(plane) * SIDES[plane.word][1]
    return {"XY": (x, y, z), "YZ": (y, z, x), "XZ": (x, z, y)}[plane] + (at,)


def _flat(plane, point, frame) -> np.ndarray:
    """A position on the plane in its own two directions: [a, b] on XY, YZ or XZ, a point of the model on a side."""
    point = np.array(point, float)
    return np.array([point @ frame[0], point @ frame[1]]) if isinstance(plane, Side) else point


def _middle(plane, centre, frame) -> np.ndarray:
    if centre is None:
        return _flat(plane, plane.center, frame) if isinstance(plane, Side) else np.zeros(2)
    return _flat(plane, centre, frame)


def _round_loop(rx, ry, turned=0, count=SEGMENTS) -> np.ndarray:
    a = np.radians(np.arange(count) * 360 / count)
    x, y, t = rx * np.cos(a), ry * np.sin(a), math.radians(turned)
    return np.column_stack([x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)])


def _polygon(plane, *points, at=0) -> Outline:
    frame = _plane(plane, at)
    return Outline([np.array([_flat(plane, p, frame) for p in points])], *frame)


def _rect(plane, at=0, **words) -> Outline:
    frame = _plane(plane, at)
    across = "XYZ"[int(np.argmax(np.abs(frame[2])))]
    sizes = {"X": "width", "Y": "depth", "Z": "height"}
    block = _box(**words, **{sizes[across]: 1})         # the same words as box(), which needs the third axis too
    corners = np.array([[(block.low, block.high)[i][k] for k, i in enumerate(c)] for c in np.ndindex(2, 2, 2)])
    flat = np.column_stack([corners @ frame[0], corners @ frame[1]])
    (a, b), (c, d) = flat.min(axis=0), flat.max(axis=0)
    return Outline([np.array([[a, b], [c, b], [c, d], [a, d]])], *frame)


def _circle(plane, d=None, r=None, center=None, at=0) -> Outline:
    return _ellipse(plane, *[d / 2 if r is None else r] * 2, center=center, at=at)


def _ellipse(plane, rx, ry, center=None, rotation=0, at=0) -> Outline:
    frame = _plane(plane, at)
    return Outline([_round_loop(rx, ry, rotation) + _middle(plane, center, frame)], *frame)


def _ngon(plane, sides, d, center=None, at=0) -> Outline:
    frame = _plane(plane, at)
    return Outline([_round_loop(d / 2, d / 2, count=int(sides)) + _middle(plane, center, frame)], *frame)


def _slot(plane, start, end, d, at=0) -> Outline:
    import manifold3d as m
    frame = _plane(plane, at)
    ends = [_section([_round_loop(d / 2, d / 2) + _flat(plane, p, frame)]) for p in (start, end)]
    return Outline(m.CrossSection.batch_hull(ends), *frame)


def _path(plane, start, *segments, at=0) -> Outline:
    frame = _plane(plane, at)
    points = [_flat(plane, start, frame)]
    for kind, *given in segments:
        flat = [_flat(plane, p, frame) for p in given]
        points += _arc_points(points[-1], *flat) if kind == "arc" else flat
    return Outline([np.array(points)], *frame)


def _arc_points(a, b, c) -> List[np.ndarray]:
    """Points along the circle from a through b to c, without a."""
    m = np.array([b - a, c - a]) * 2
    centre = np.linalg.solve(m, [b @ b - a @ a, c @ c - a @ a])
    angle = [math.atan2(*(p - centre)[::-1]) for p in (a, b, c)]
    full = 2 * math.pi
    turn = (angle[2] - angle[0]) % full
    if (angle[1] - angle[0]) % full > turn:         # b is not on the way round this way, so go the other
        turn -= full
    steps = max(2, math.ceil(abs(turn) / full * SEGMENTS))
    radius = np.linalg.norm(a - centre)
    return [centre + radius * np.array([math.cos(t), math.sin(t)]) for t in angle[0] + turn * np.arange(1, steps + 1) / steps]


def _extrude(outline, length, taper=0) -> Solid:
    import manifold3d as m
    if taper:       # every side leans in by the same angle, so a convex outline is the hull of its two ends
        hull = outline.section.hull()
        if outline.section.num_contour() != 1 or hull.area() - outline.section.area() > 1e-6:
            raise Unsupported("taper of an outline that is not convex has no independent version")
        end = outline.section.offset(-abs(length) * math.tan(math.radians(taper)), m.JoinType.Miter, 10)
        slab = 1e-6
        shape = m.Manifold.batch_hull([m.Manifold.extrude(outline.section, slab),
                                       m.Manifold.extrude(end, slab).translate((0, 0, abs(length) - slab))])
        if length < 0:
            shape = shape.mirror((0, 0, 1)).translate((0, 0, abs(length)))
    else:
        shape = m.Manifold.extrude(outline.section, abs(length))
    return Solid(shape).transformed(np.column_stack([outline.u, outline.v, outline.out]),
                                    shift=outline.out * (outline.level + min(length, 0)))


def _revolve(outline, axis="Z", angle=360, about=(0, 0, 0)) -> Solid:
    import manifold3d as m
    about, along = np.array(about, float), np.eye(3)["XYZ".index(str(axis))]
    away = np.cross(along, outline.out)             # in the plane, square to the axis
    loops = [p - about for p in outline.loops()]
    if sum((p @ away).sum() for p in loops) < 0:
        away = -away
    section = _section([np.column_stack([p @ away, p @ along]) for p in loops])
    shape = m.Manifold.revolve(section, SEGMENTS, abs(angle))
    return Solid(shape).transformed(np.column_stack([away, np.cross(along, away) * (1 if angle > 0 else -1), along]), shift=about)


def _torus(major, minor, center=(0, 0, 0)) -> Solid:
    return _revolve(_circle("XZ", r=minor, center=[major, 0])).moved(center)


def _hull(*pieces) -> Solid:
    import manifold3d as m
    return Solid(m.Manifold.batch_hull([p.shape for p in pieces]))


# ---- the words, each written here from its meaning in docs/user/LANGUAGE_REFERENCE.md ----------

def _box(**given) -> Solid:
    import manifold3d as m
    low, high = np.zeros(3), np.zeros(3)
    for axis, (lo, hi, size, centre) in enumerate((("left", "right", "width", "cx"), ("front", "back", "depth", "cy"),
                                                   ("bottom", "top", "height", "cz"))):
        a, b, s, c = (given.get(k) for k in (lo, hi, size, centre))
        if s is None:
            s = b - a if a is not None and b is not None else 2 * (c - a if a is not None else b - c)
        low[axis] = a if a is not None else b - s if b is not None else (c or 0) - s / 2
        high[axis] = low[axis] + s
    return Solid(m.Manifold.cube(tuple(high - low)).translate(tuple(low)))


def _inset(piece, wall, floor=None, roof=None, open=()) -> Solid:
    thick = dict.fromkeys(SIDES, wall)
    thick.update({k: v for k, v in (("bottom", floor), ("top", roof)) if v is not None})
    thick.update(dict.fromkeys(open, 0))
    return _box(**{word: float(Side(piece, word)) - SIDES[word][1] * t for word, t in thick.items()})


def _round(length, r1, r2, along="top", start=None, center=None) -> Solid:
    import manifold3d as m
    axis = _unit(along)
    begin = np.array(start, float) if start is not None else np.array(center or (0, 0, 0), float) - axis * length / 2
    if r1 == 0:         # manifold3d wants the point at the far end
        solid = Solid(m.Manifold.cylinder(length, r2, 0, SEGMENTS).mirror((0, 0, 1)).translate((0, 0, length)))
    else:
        solid = Solid(m.Manifold.cylinder(length, r1, r2, SEGMENTS))
    up = np.array([0, 0, 1.0])
    if along == "bottom":
        turn = _rotation(np.array([1.0, 0, 0]), 180)
    else:
        turn = np.eye(3) if along == "top" else _rotation(np.cross(up, axis), 90)
    return Solid(solid.transformed(turn, shift=begin).shape, {"start": begin, "end": begin + axis * length})


def _cylinder(length, d=None, r=None, **where) -> Solid:
    r = d / 2 if r is None else r
    return _round(length, r, r, **where)


def _cone(length, d1=None, d2=None, r1=None, r2=None, **where) -> Solid:
    return _round(length, d1 / 2 if r1 is None else r1, d2 / 2 if r2 is None else r2, **where)


def _sphere(d=None, r=None, center=(0, 0, 0)) -> Solid:
    import manifold3d as m
    return Solid(m.Manifold.sphere(d / 2 if r is None else r, SEGMENTS).translate(tuple(map(float, center))))


def _mark(piece, **points) -> Solid:
    return Solid(piece.shape, {**piece.marks, **{k: np.array(p, float) for k, p in points.items()}})


def _place(piece, on=None, **where) -> Solid:
    for name in where:
        if name in piece.marks:
            return piece.moved(np.array(where[name], float) - piece.marks[name])
    if on is not None:
        for words, centre in ((("left", "right", "cx"), "cx"), (("front", "back", "cy"), "cy")):
            if not set(words) & set(where):
                where[centre] = on.centre[CENTRES[centre]]
        where["bottom"] = on.high[2]
    shift = np.zeros(3)
    for word, target in where.items():
        if word in CENTRES:
            shift[CENTRES[word]] = target - piece.centre[CENTRES[word]]
        else:
            shift[SIDES[word][0]] = target - Side(piece, word)
    return piece.moved(shift)


def _move(piece, toward, by) -> Solid:
    return piece.moved(_unit(toward) * by)


def _lean(piece, moving: str, toward: str, by, about) -> Solid:
    """Rotate so the `moving` side goes toward another side."""
    return piece.transformed(_rotation(np.cross(_unit(moving), _unit(toward)), by), about=piece.centre if about is None else about)


def _tilt(piece, toward, by, about=None) -> Solid:
    return _lean(piece, "top", toward, by, about)


def _turn(piece, toward, by, about=None) -> Solid:
    return _lean(piece, "front", toward, by, about)


def _mirror(piece, x=None, y=None, z=None) -> Solid:
    axis, at = next((i, v) for i, v in enumerate((x, y, z)) if v is not None)
    flip, plane = np.eye(3), np.zeros(3)
    flip[axis, axis], plane[axis] = -1, at
    return piece.transformed(flip, about=plane)


def _together(pieces: Sequence[Solid]) -> Solid:
    shape = pieces[0].shape
    for piece in pieces[1:]:
        shape = shape + piece.shape
    return Solid(shape)


def _row(piece, count, spacing, toward="right") -> Solid:
    return _together([piece.moved(_unit(toward) * spacing * i) for i in range(int(count))])


def _ring(piece, count, center=(0, 0, 0), along="top") -> Solid:
    return _together([piece.transformed(_rotation(_unit(along), 360 * i / count), about=center) for i in range(int(count))])


def _copies(piece, offsets) -> Solid:
    return _together([piece.moved(offset) for offset in offsets])


def _drill(side, d, at=None, depth="through") -> Solid:
    axis, sign = SIDES[side.word]
    points = [side.center] if at is None else at if isinstance(at[0], (list, tuple, np.ndarray)) else [at]
    length = (side.piece.high - side.piece.low)[axis] if depth == "through" else depth
    inward = next(word for word, where in SIDES.items() if where == (axis, -sign))
    cutters = []
    for point in points:
        start = np.array(point, float)
        start[axis] = float(side)
        cutters.append(_cylinder(length, d=d, along=inward, start=start))
    return _together(cutters)


WORDS = {"box": _box, "inset": _inset, "cylinder": _cylinder, "cone": _cone, "sphere": _sphere, "mark": _mark,
         "place": _place, "move": _move, "tilt": _tilt, "turn": _turn, "mirror": _mirror, "row": _row, "ring": _ring,
         "copies": _copies, "drill": _drill, "torus": _torus, "hull": _hull,
         "polygon": _polygon, "rect": _rect, "circle": _circle, "ellipse": _ellipse, "ngon": _ngon, "slot": _slot, "path": _path,
         "line": lambda to: ("line", to), "arc": lambda through, to: ("arc", through, to), "extrude": _extrude, "revolve": _revolve}


# ---- walking a model --------------------------------------------------------------------------------

class Rebuild:
    """The pieces of one evaluated model, made again on request: Rebuild(path, env).piece("plate")."""

    def __init__(self, path: str, env: Dict[str, Any]):
        self.path, self.env = path, env
        self._made: Dict[str, Any] = {}
        self._line = math.inf       # of the statement being made: a name means what it meant there

    def piece_names(self) -> List[str]:
        return [name for name, value in self.env.items() if isinstance(value, Piece) and not name.startswith("__")]

    def piece(self, name: str) -> Solid:
        """The named piece; raises Unsupported, again on every call, when a word in it has no version here."""
        if name not in self._made:
            outer, self._line = self._line, self.env["__lines__"][name]
            try:
                self._made[name] = self._value(self.env["__nodes__"][name])
            except Unsupported as e:
                self._made[name] = e
            finally:
                self._line = outer
        if isinstance(self._made[name], Unsupported):
            raise self._made[name]
        return self._made[name]

    def _name(self, name: str):
        # A word of the language: a direction, a unit, pi. `top = move(p, toward=top, by=5)` still means the word.
        if name not in self.env or self.env["__lines__"][name] >= self._line:
            return name if name in SIDES or name in ("through", "X", "Y", "Z") else FIXED.get(name, name)
        value = self.env[name]
        if isinstance(value, Namespace):
            return Rebuild(used_file(value.path, self.path), value.env)
        if isinstance(value, (int, float, str)):
            return value
        return self.piece(name)         # a piece, an outline, or a list that may read a piece

    def _attribute(self, thing, word: str):
        if isinstance(thing, Rebuild):
            return thing._name(word)
        if isinstance(thing, Side):
            return thing.center
        if isinstance(thing, Solid):
            if word in SIDES:
                return Side(thing, word)
            if word in SIZES:
                return (thing.high - thing.low)[SIZES[word]]
            if word in CENTRES:
                return thing.centre[CENTRES[word]]
            return thing.centre if word == "center" else thing.marks[word]
        return thing["xyz".index(word)]

    def _value(self, node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return self._name(node.id)
        if isinstance(node, ast.List):
            return [self._value(e) for e in node.elts]
        if isinstance(node, ast.Attribute):
            return self._attribute(self._value(node.value), node.attr)
        if isinstance(node, ast.UnaryOp):
            value = self._value(node.operand)
            value = np.array(value, float) if isinstance(value, list) else value
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp):
            return self._joined(self._value(node.left), node.op, self._value(node.right))
        name = node.func.id
        if name not in WORDS and name not in MATH and name != "use":
            raise Unsupported(f"{name}() has no independent version")
        args = [self._value(a) for a in node.args]
        named = {k.arg: self._value(k.value) for k in node.keywords}
        if name == "use":
            target = used_file(args[0], self.path)
            return Rebuild(target, run(target, named)[0])
        if name == "point":
            return np.array(args, float)
        if name in MATH:
            return MATH[name](*args)
        return WORDS[name](*args, **named)

    @staticmethod
    def _joined(a, op, b):
        if isinstance(a, Outline):
            return a.joined(b, "+" if isinstance(op, ast.Add) else "-")
        if isinstance(a, Solid):
            # A join keeps the left piece's marks, as in the language.
            shape = {ast.Add: lambda: a.shape + b.shape, ast.Sub: lambda: a.shape - b.shape,
                     ast.BitAnd: lambda: a.shape ^ b.shape}[type(op)]()
            return Solid(shape, a.marks)
        a, b = (np.array(v, float) if isinstance(v, list) else v for v in (a, b))
        return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                ast.Div: lambda: a / b, ast.Pow: lambda: a ** b}[type(op)]()
