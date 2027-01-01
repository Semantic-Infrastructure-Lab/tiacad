"""
A second interpretation of a TiaCAD language model, on the manifold3d kernel.

:mod:`differential` compares a model built by CadQuery/OpenCascade with the same model built by
manifold3d, a mesh kernel that shares no code with it. This module does the building for language
files: it walks each named piece's expression and makes the solid again, with its own code for every
word, so a mistake in how the language drives OpenCascade (a rotation the wrong way, a pattern about
the wrong axis, a cut the kernel drops) shows up as a difference.

Two things are taken from the first build rather than worked out again: the model has already been
read and checked, so nothing here reports a mistake in it; and a named *number* has the value it had
there, which is how `--set` and use(..., size=5) overrides reach this build. Positions read from
pieces inside an expression (`plate.top`) come from the manifold3d solid.

Words without an independent version (fillet, chamfer, shell, offset, sweep, loft, text, ...) raise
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
         "copies": _copies, "drill": _drill}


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
            return name if name in SIDES or name == "through" else FIXED.get(name, name)
        value = self.env[name]
        if isinstance(value, Namespace):
            return Rebuild(used_file(value.path, self.path), value.env)
        if isinstance(value, (int, float, str)):
            return value
        return self.piece(name)         # a piece, or a list that may read one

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
        args = [self._value(a) for a in node.args]
        named = {k.arg: self._value(k.value) for k in node.keywords}
        if name == "use":
            target = used_file(args[0], self.path)
            return Rebuild(target, run(target, named)[0])
        if name == "point":
            return np.array(args, float)
        if name in MATH:
            return MATH[name](*args)
        if name not in WORDS:
            raise Unsupported(f"{name}() has no independent version")
        return WORDS[name](*args, **named)

    @staticmethod
    def _joined(a, op, b):
        if isinstance(a, Solid):
            # A join keeps the left piece's marks, as in the language.
            shape = {ast.Add: lambda: a.shape + b.shape, ast.Sub: lambda: a.shape - b.shape,
                     ast.BitAnd: lambda: a.shape ^ b.shape}[type(op)]()
            return Solid(shape, a.marks)
        a, b = (np.array(v, float) if isinstance(v, list) else v for v in (a, b))
        return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                ast.Div: lambda: a / b, ast.Pow: lambda: a ** b}[type(op)]()
