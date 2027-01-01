"""Evaluate a TiaCAD language file into named pieces (docs/architecture/TIACAD_LANGUAGE_SPEC.md).

The file is parsed with Python's `ast` and walked here; nothing in it is executed. Every name,
function and keyword is checked against the tables below, with the line number and a did-you-mean
hint on error. The vocabulary is version 2 (docs/architecture/TIACAD_LANGUAGE_V2.md): six side words
with one meaning each (front faces the viewer, -Y), sizes labelled by axis word, placement by sides,
`on=` and marks, rotation by what moves (`tilt`, `turn`), and features that return pieces (`drill`).
docs/architecture/language_prototype/v2/proto_v2.py is the frozen prototype it was ported from.
"""
import ast, difflib, functools, inspect, math, os, re
import cadquery as cq

from ..utils.exceptions import TiaCADParserError
from ..utils.geometry import exact_bounding_box


class ModelError(TiaCADParserError):
    """A model that does not check or build; the message starts with file:line."""


# ---- values -------------------------------------------------------------------------------

class Point(tuple):
    """A 3D point or offset: [x, y, z] lists are accepted anywhere a Point is."""
    def __new__(cls, v):
        v = tuple(float(c) for c in v)
        if len(v) != 3: raise ModelError(f"a point needs 3 numbers, got {len(v)}")
        return super().__new__(cls, v)
    x = property(lambda s: s[0]); y = property(lambda s: s[1]); z = property(lambda s: s[2])
    def __add__(s, o): return Point(a + b for a, b in zip(s, Point(o)))
    __radd__ = __add__
    def __sub__(s, o): return Point(a - b for a, b in zip(s, Point(o)))
    def __rsub__(s, o): return Point(o) - s
    def __mul__(s, k): return Point(a * k for a in s)
    __rmul__ = __mul__
    def __truediv__(s, k): return Point(a / k for a in s)
    def __neg__(s): return Point(-a for a in s)
    def vec(s): return cq.Vector(*s)


class Selector:
    """Edge selector; combine with & (both must hold). `expr` is a CadQuery string selector (None:
    every edge); `filters` are further tests on each edge, such as where(a, b)."""
    def __init__(self, expr, filters=(), label=None):
        self.expr, self.filters, self.label = expr, tuple(filters), label or expr
    def __and__(self, o):
        o = _sel(o)
        expr = self.expr if o.expr is None else o.expr if self.expr is None else f"({self.expr}) and ({o.expr})"
        return Selector(expr, self.filters + o.filters, f"{self.label} & {o.label}")
    def __rand__(self, o): return _sel(o) & self


class Axis:
    """A world axis (X, Y, Z) for revolve() and parallel(); the side words below are signed axes."""
    def __init__(self, name, sign=1): self.name, self.sign = name, sign
    def __pos__(self): return self
    def __neg__(self): return Axis(self.name, -self.sign)
    def vec(self): return cq.Vector(*[self.sign if a == self.name else 0 for a in 'XYZ'])
    def __and__(self, o): return _sel(self) & o
    def __repr__(self): return ('' if self.sign > 0 else '-') + self.name


class Dir(Axis):
    """One of the six side words: a side of a piece, a direction and a set of edges."""
    def __init__(self, word, name, sign):
        super().__init__(name, sign); self.word = word
    def __repr__(self): return self.word
    def __neg__(self): return OPPOSITE[self.word]


X, Y, Z = Axis('X'), Axis('Y'), Axis('Z')
top, bottom = Dir('top', 'Z', 1), Dir('bottom', 'Z', -1)
right, left = Dir('right', 'X', 1), Dir('left', 'X', -1)
back, front = Dir('back', 'Y', 1), Dir('front', 'Y', -1)          # front faces the viewer: -Y
DIRS = {d.word: d for d in (top, bottom, left, right, front, back)}
OPPOSITE = {'top': bottom, 'bottom': top, 'left': right, 'right': left, 'front': back, 'back': front}
THROUGH = object()
ALL = Selector(None)

# Per axis: (low side, high side, size, centre), in the words used to read, place and build.
AXES = {'X': ('left', 'right', 'width', 'cx'), 'Y': ('front', 'back', 'depth', 'cy'),
        'Z': ('bottom', 'top', 'height', 'cz')}
BB = {'left': 'xmin', 'right': 'xmax', 'front': 'ymin', 'back': 'ymax', 'bottom': 'zmin', 'top': 'zmax',
      'width': 'xlen', 'depth': 'ylen', 'height': 'zlen'}
PIECE_ATTRS = list(BB) + ['cx', 'cy', 'cz', 'center']
RESERVED_MARKS = set(PIECE_ATTRS) | {'on'}


def _sel(s):
    if isinstance(s, Selector): return s
    if isinstance(s, Axis): return Selector(('>' if s.sign > 0 else '<') + s.name, label=repr(s))
    if isinstance(s, Side): raise ModelError(f"edges= takes the side word alone: edges={s.dir.word}")
    if isinstance(s, (list, tuple)) and s:
        raise ModelError("edges= takes one selector (combine two with & to mean both at once). To finish several sets of "
                         "edges, do one after the other: b = fillet(a, r=1, edges=top), then c = fillet(b, r=1, edges=bottom)")
    if isinstance(s, str) and s in SHADOWABLE: raise ModelError(f"edges= takes the word itself, without quotes: edges={s}")
    raise ModelError(f"edges= needs an edge selector (top, vertical, circles, all, ...), got {_what(s)}")


def _what(v):
    if isinstance(v, Piece): return "a piece (does a piece in this file use that name?)"
    if isinstance(v, Profile): return "a profile"
    if isinstance(v, Namespace): return "a model read by use()"
    if isinstance(v, Selector): return f"the edges {v.label}"
    if isinstance(v, Segment): return f"{v.kind}(...)"
    if isinstance(v, list): return "[" + ", ".join("a piece" if isinstance(e, Piece) else _what(e) for e in v) + "]"
    return "`through`" if v is THROUGH else repr(v)


def _dir(d, kw, allowed=None):
    if isinstance(d, str) and d in DIRS: raise ModelError(f"{kw}= takes the word itself, without quotes: {kw}={d}")
    if not isinstance(d, Dir):
        raise ModelError(f"{kw}= needs a side word (top, bottom, left, right, front, back), got {_what(d)}")
    if allowed and d.word not in allowed:
        raise ModelError(f"{kw}= takes {' or '.join([', '.join(allowed[:-1]), allowed[-1]])} here, not {d.word}")
    return d


class Piece:
    """A solid plus its marks: named points that move, rotate and mirror with it.
    A join keeps the left operand's marks (the result is a changed `a`); copies() keeps none."""
    def __init__(self, shape, marks=None):
        if isinstance(shape, cq.Workplane):
            vals = shape.vals()
            shape = vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
        self.shape = shape
        self.marks = dict(marks or {})          # name -> cq.Vertex, transformed with the shape
        self._bb = None

    def bb(self):
        if self._bb is None: self._bb = exact_bounding_box(self.shape)
        return self._bb
    def wp(self): return cq.Workplane().add(self.shape)
    def __add__(self, o): return Piece(self.wp().union(o.wp()), self.marks)
    def __sub__(self, o): return _not_empty(Piece(self.wp().cut(o.wp()), self.marks), "removes all of the left piece")
    def __and__(self, o): return _not_empty(Piece(self.wp().intersect(o.wp()), self.marks),
                                            "is empty: the two pieces share no volume")
    def moved(self, v):
        t = Point(v).vec()
        return Piece(self.shape.translate(t), {k: m.translate(t) for k, m in self.marks.items()})
    def turned(self, c, axis, angle):
        return Piece(self.shape.rotate(c, c + axis, angle),
                     {k: m.rotate(c, c + axis, angle) for k, m in self.marks.items()})
    def mark(self, name):
        v = self.marks[name].Center()
        return Point((v.x, v.y, v.z))


def _not_empty(piece, why):
    """An empty piece has no sides or size, so every later use of it would fail far from the cause."""
    if not piece.shape.Solids():
        raise ModelError(f"the result {why}")
    return piece


class Side(float):
    """A piece's side: a number (its position on that axis) that also knows its piece, so it can be
    the surface a feature or profile is made on (`plate.top`). Arithmetic gives plain numbers."""
    def __new__(cls, value, piece, d):
        s = super().__new__(cls, value); s.piece, s.dir = piece, d; return s
    def __repr__(self): return f"{self.dir.word} side ({float(self):g})"


def bound(piece, name):
    b = piece.bb()
    if name in DIRS: return Side(getattr(b, BB[name]), piece, DIRS[name])
    if name in BB: return getattr(b, BB[name])
    if name in ('cx', 'cy', 'cz'): return getattr(b.center, name[1])
    if name == 'center': return Point((b.center.x, b.center.y, b.center.z))
    if name in piece.marks: return piece.mark(name)
    raise KeyError(name)


def side_center(s):
    """The centre of a side's face of the bounding box: plate.top.center."""
    c = list(s.piece.bb().center.toTuple()); c['XYZ'.index(s.dir.name)] = float(s)
    return Point(c)


class Namespace:
    def __init__(self, path, env): self.path, self.env = path, env


class Frame:
    """A sketch plane: origin, in-plane x axis, normal for building faces, and the
    direction a positive extrude goes (`out`)."""
    def __init__(self, origin, xdir, normal, out):
        self.plane = cq.Plane(cq.Vector(*origin), cq.Vector(*xdir), cq.Vector(*normal))
        self.out = cq.Vector(*out)

    def world(self, p):
        return self.plane.toWorldCoords((p[0], p[1]))


# Named planes: sketch x/y map to the first two letters; a positive extrude goes toward the
# positive third axis, for every plane (XZ included).
def named_frame(name, at):
    if name == 'XY': return Frame((0, 0, at), (1, 0, 0), (0, 0, 1), (0, 0, 1))
    if name == 'YZ': return Frame((at, 0, 0), (0, 1, 0), (1, 0, 0), (1, 0, 0))
    if name == 'XZ': return Frame((0, at, 0), (1, 0, 0), (0, -1, 0), (0, 1, 0))
    raise ModelError(f"unknown plane {name!r}; use XY, XZ, YZ or a side of a piece (plate.top)")


def _face_frame(piece, d):
    """The bounding-box face of `piece` on side `d`, centred on it. Sketch x reads left to right seen
    from outside; sketch y is up, or toward the back on a top or bottom face."""
    b = piece.bb(); n = d.vec()
    c = cq.Vector(b.center.x, b.center.y, b.center.z)
    half = cq.Vector(b.xlen / 2 * n.x, b.ylen / 2 * n.y, b.zlen / 2 * n.z)
    up = cq.Vector(0, 1, 0) if d.name == 'Z' else cq.Vector(0, 0, 1)
    return Frame((c + half).toTuple(), up.cross(n).toTuple(), n.toTuple(), n.toTuple())


def _real_side(s, fn):
    """A side used as a surface must be a real flat face of the piece, not just its bounding box:
    on a tilted piece `top` is the box's top, and a feature there would be silently misplaced."""
    if isinstance(s, Piece): raise ModelError(f"{fn}() needs to know which side of the piece: write its name and the side, such as plate.top")
    if not isinstance(s, Side):
        raise ModelError(f"{fn}() needs a side of a piece, such as plate.top; got {_what(s)}")
    n = s.dir.vec(); axis = 'XYZ'.index(s.dir.name)
    for f in s.piece.shape.Faces():
        if f.geomType() == 'PLANE' and f.normalAt().dot(n) > 0.9999 \
                and abs(f.Center().toTuple()[axis] - float(s)) < 1e-6:
            return s
    raise ModelError(f"{fn}(): this piece has no flat face on its {s.dir.word} side (is it tilted or "
                     f"rounded there?); make the feature before tilting, or place it with a mark")


def _check_on_side(s, p):
    if not isinstance(p, (list, tuple)) or len(p) != 3:
        raise ModelError(f"a position on a side is a point [x, y, z] on it, in the model's own coordinates; got {_what(p)}")
    if abs(float(p['XYZ'.index(s.dir.name)]) - float(s)) > 1e-6:
        raise ModelError(f"the point {[round(float(v), 4) for v in p]} is not on this {s.dir.word} side "
                         f"({s.dir.name.lower()} = {float(s):g}); use the side itself as the "
                         f"{s.dir.name.lower()} coordinate (piece.{s.dir.word})")


def _side_frame(s, origin=None):
    """A side as a sketch plane. Positions on it are world points, and a point must lie on the side:
    its coordinate on the side's axis is checked, not ignored."""
    _real_side(s, 'a profile on a side')
    f = _face_frame(s.piece, s.dir)
    axis = 'XYZ'.index(s.dir.name)
    if origin is not None: _check_on_side(s, origin)
    o = f.plane.origin if origin is None else cq.Vector(*origin)
    lvl = list(o.toTuple()); lvl[axis] = float(s)
    return Frame(tuple(lvl), f.plane.xDir.toTuple(), f.plane.zDir.toTuple(), f.out.toTuple())


def _frame(plane, at, origin=None):
    if isinstance(plane, Side):
        if at: raise ModelError(f"at= places XY, YZ or XZ; a profile on a side is already at that side ({_what(plane)}), so leave it out")
        return _side_frame(plane, origin)
    return named_frame(plane, at)


def _spot(fn, plane, f, p):
    """One position of an outline, in its frame's own 2D. It is written in the model's coordinates: [x, y, z]
    on a side, or the named plane's two axes. Never relative to the face, which would mirror on the back."""
    if isinstance(plane, Side):
        _check_on_side(plane, p)
        q = f.plane.toLocalCoords(cq.Vector(*p))
        return (q.x, q.y)
    if not isinstance(p, (list, tuple)) or len(p) != 2:
        raise ModelError(f"{fn}(): a point on {plane} is [{plane[0].lower()}, {plane[1].lower()}]; got {_what(p)}")
    return tuple(p)


class Profile:
    """A 2D region on a frame. Profiles join with + and - like pieces."""
    def __init__(self, frame, make=None, text=None):
        self.frame, self.make, self.text = frame, make, text

    def face(self):
        if self.text: raise ModelError("text can only be extruded")
        return self.make()

    def _join(self, o, op):
        a, b = self, o
        na, nb = a.frame.plane.zDir, b.frame.plane.zDir
        if abs(na.dot(nb)) < 1 - 1e-9 or abs((b.frame.plane.origin - a.frame.plane.origin).dot(na)) > 1e-6:
            raise ModelError("two profiles join only on one plane, and these are on different ones; give both the same plane "
                             "and at=, or make a piece of each and join those")
        def make():
            r = getattr(a.face(), op)(b.face())
            faces = r.Faces()
            if len(faces) != 1:
                raise ModelError(f"joining these profiles leaves {len(faces) or 'no'} separate shapes, and a profile is one; "
                                 "make a piece of each and join those")
            if op == 'cut' and abs(faces[0].Area() - a.face().Area()) < 1e-9:
                raise ModelError("the profile taken away misses the other one, so it removes nothing")
            return faces[0]
        return Profile(self.frame, make)

    def __add__(self, o): return self._join(o, 'fuse')
    def __sub__(self, o): return self._join(o, 'cut')


def _crossing(pts, shown):
    """The first two sides of a closed outline that cross, as text (with the points as written), or None."""
    n = len(pts)
    def side(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def name(i): return f"side {i + 1} ({list(shown[i])} to {list(shown[(i + 1) % n])})"
    for i in range(n):
        for j in range(i + 2, n - (i == 0)):
            a, b, c, d = pts[i], pts[i + 1], pts[j], pts[(j + 1) % n]
            if side(a, b, c) * side(a, b, d) < -1e-12 and side(c, d, a) * side(c, d, b) < -1e-12:
                return name(i), name(j)
    return None


def _face_from_points(frame, pts):
    return cq.Face.makeFromWires(cq.Wire.makePolygon([frame.world(p) for p in pts], close=True))


def _axis_extent(axis, given):
    """Two of (low, high, size, centre) fix an axis; a size alone is centred on 0."""
    lo_k, hi_k, size_k, c_k = AXES[axis]
    lo, hi, size, c = (given.get(k) for k in AXES[axis])
    have = [k for k in AXES[axis] if given.get(k) is not None]
    if len(have) > 2:
        raise ModelError(f"give two of {list(AXES[axis])} for {axis}, not {have}")
    if have == [size_k]: lo = -size / 2; hi = size / 2
    elif len(have) < 2:
        raise ModelError(f"say where it is {({'X': 'left to right', 'Y': 'front to back', 'Z': 'bottom to top'})[axis]}: "
                         f"give two of {', '.join(AXES[axis])}"
                         + (f" (only {have[0]} given)" if have else ""))
    elif lo is not None and hi is not None: pass
    elif lo is not None: hi = lo + size if size is not None else 2 * c - lo
    elif hi is not None: lo = hi - size if size is not None else 2 * c - hi
    else: lo, hi = c - size / 2, c + size / 2
    if size is not None and size <= 0: raise ModelError(f"{size_k}={size:g} must be above 0")
    if hi - lo <= 0:
        raise ModelError(f"{lo_k} {lo:g} must be below {hi_k} {hi:g}")
    return lo, hi


# ---- the function table (keyword names are checked against these signatures) ---------------

def box(*, width=None, depth=None, height=None, left=None, right=None, front=None, back=None,
        bottom=None, top=None, cx=None, cy=None, cz=None):
    """Every axis by its own words: two of low side, high side, size, centre. Nothing positional."""
    g = dict(width=width, depth=depth, height=height, left=left, right=right, front=front, back=back,
             bottom=bottom, top=top, cx=cx, cy=cy, cz=cz)
    (x0, x1), (y0, y1), (z0, z1) = (_axis_extent(a, g) for a in 'XYZ')
    return Piece(cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0)))


def inset(piece, wall, floor=None, roof=None, open=()):
    """The space inside a piece's bounding box: `wall` thick on every side, `floor` thick at the
    bottom and `roof` thick at the top (both default to `wall`), and nothing on the `open` sides,
    which reach the outside. inset(outer, wall=1, floor=2, open=[top]) is a tray's cavity.
    Every argument is a thickness, never a position."""
    for k, v in (('wall', wall), ('floor', floor), ('roof', roof)):
        if v is not None and v < 0: raise ModelError(f"inset(): {k}={v:g} is a thickness, so it cannot be below 0")
    t = {k: wall for k in DIRS}
    if floor is not None: t['bottom'] = floor
    if roof is not None: t['top'] = roof
    for o in open:
        _dir(o, 'open')
        if o.word == 'bottom' and floor is not None: raise ModelError("inset(): bottom is open, so it has no floor")
        if o.word == 'top' and roof is not None: raise ModelError("inset(): top is open, so it has no roof")
        t[o.word] = 0
    b = piece.bb()
    return box(left=b.xmin + t['left'], right=b.xmax - t['right'], front=b.ymin + t['front'],
               back=b.ymax - t['back'], bottom=b.zmin + t['bottom'], top=b.zmax - t['top'])


def _radius(fn, d, r, names=('d', 'r')):
    """A round size is given once, as a diameter or as a radius."""
    if (d is None) == (r is None):
        raise ModelError(f"{fn}() needs {names[0]}= or {names[1]}=" + (", not both" if d is not None else ""))
    return r if r is not None else d / 2


def _start(length, along, start, center):
    if start is not None and center is not None: raise ModelError("give start= or center=, not both")
    if start is not None: return Point(start).vec()
    return Point(center or (0, 0, 0)).vec() - along.vec() * (length / 2)


def _ends(s, e):
    """Cylinders and cones are marked at the centres of both end faces: `start` and `end`."""
    return {'start': cq.Vertex.makeVertex(*s.toTuple()), 'end': cq.Vertex.makeVertex(*e.toTuple())}


def cylinder(length, *, d=None, r=None, along=top, start=None, center=None):
    """Grows from `start` toward `along` (a side word). Marked `start` and `end`, the axis ends."""
    _dir(along, 'along')
    r = _radius('cylinder', d, r)
    s = _start(length, along, start, center); v = along.vec()
    return Piece(cq.Solid.makeCylinder(r, length, s, v), _ends(s, s + v * length))


def cone(length, *, d1=None, d2=None, r1=None, r2=None, along=top, start=None, center=None):
    """d2=0 (or r2=0) gives a point. Marked start and end like a cylinder."""
    _dir(along, 'along')
    r1, r2 = _radius('cone', d1, r1, ('d1', 'r1')), _radius('cone', d2, r2, ('d2', 'r2'))
    if r1 == r2: raise ModelError("cone(): both ends are the same size; that is a cylinder()")
    s = _start(length, along, start, center); v = along.vec()
    return Piece(cq.Solid.makeCone(r1, r2, length, s, v), _ends(s, s + v * length))


def torus(major, minor, center=(0, 0, 0)):
    """A ring lying flat: `major` is the radius to the tube's centre, `minor` the tube's radius."""
    if minor >= major: raise ModelError(f"torus minor {minor} must be smaller than major {major}")
    return Piece(cq.Solid.makeTorus(major, minor, Point(center).vec(), cq.Vector(0, 0, 1)))


def sphere(*, d=None, r=None, center=(0, 0, 0)):
    """A ball around `center`."""
    r = _radius('sphere', d, r)
    return Piece(cq.Solid.makeSphere(r, Point(center).vec(), angleDegrees1=-90))


def mark(piece, **points):
    """Name points on a piece. They follow it through move, place, tilt, turn, mirror and features."""
    if not points: raise ModelError("mark() names no point; write mark(p, hole_top=[x, y, z])")
    for k in points:
        if k in RESERVED_MARKS:
            raise ModelError(f"'{k}' is a side or bound word, so it cannot be a mark name")
        if k in piece.marks: raise ModelError(f"the piece already has a mark '{k}'")
    new = {k: cq.Vertex.makeVertex(*Point(v)) for k, v in points.items()}
    return Piece(piece.shape, {**piece.marks, **new})


# ---- placement ------------------------------------------------------------------------------

def place(piece, on=None, **where):
    """Move a piece so its named sides, centres or one mark land where given.
    place(p, bottom=base.top) · place(p, on=base) (bottom on top, centred) · place(p, foot=bin.slot1)"""
    if on is None and not where: raise ModelError("place() is not told where; give on=, a side such as left=, or a mark")
    marks = [k for k in where if k in piece.marks]
    bad = [k for k in where if k not in BB and k not in ('cx', 'cy', 'cz') and k not in piece.marks]
    if bad and bad[0] in V1_BOUNDS:
        raise ModelError(f"place() has no '{bad[0]}'; write {V1_BOUNDS[bad[0]]}=")
    if bad and bad[0] in ('at', 'center', 'position', 'pos', 'to', 'x', 'y', 'z'):
        raise ModelError(f"place() has no '{bad[0]}'; write where its sides or middle go: cx=, cy=, cz=, left=, bottom=, ...")
    if bad:
        options = list(DIRS) + ['cx', 'cy', 'cz'] + sorted(piece.marks)
        near = difflib.get_close_matches(bad[0], options, 1)
        raise ModelError(f"place(): '{bad[0]}' is not a side, centre or mark of this piece"
                         + (f"; did you mean '{near[0]}'?" if near else "")
                         + (f" (its marks: {', '.join(sorted(piece.marks))})" if piece.marks else " (it has no marks)"))
    sizes = [k for k in where if k in ('width', 'depth', 'height')]
    if sizes: raise ModelError(f"place() moves a piece; it cannot set its {sizes[0]}")
    if marks:
        if len(where) > 1 or on is not None:
            raise ModelError(f"place(): a mark ({marks[0]}) fixes all three axes; give it alone")
        return piece.moved(Point(where[marks[0]]) - piece.mark(marks[0]))
    if on is not None:
        if isinstance(on, Side): raise ModelError(f"on= takes the piece itself and means its top: place(p, on=plate), not on=plate.{on.dir.word}")
        if not isinstance(on, Piece): raise ModelError(f"on= needs a piece, got {_what(on)}")
        if 'bottom' in where or 'top' in where or 'cz' in where:
            raise ModelError("on= already sets the bottom; leave out bottom/top/cz")
        centre = {}
        for axis in 'XY':                       # centred on `on`, unless this axis is given
            lo_k, hi_k, _, c_k = AXES[axis]
            if not any(k in where for k in (lo_k, hi_k, c_k)): centre[c_k] = bound(on, c_k)
        where = {'bottom': bound(on, 'top'), **centre, **where}
    shift = []
    for axis in 'XYZ':
        lo_k, hi_k, _, c_k = AXES[axis]
        given = [k for k in (lo_k, hi_k, c_k) if k in where]
        if len(given) > 1: raise ModelError(f"place(): give one of {lo_k}/{hi_k}/{c_k}, not {given}")
        shift.append(float(where[given[0]]) - bound(piece, given[0]) if given else 0)
    return piece.moved(shift)


def move(piece, toward, by):
    """Move a piece `by` toward a side word: move(clip, toward=top, by=1)."""
    return piece.moved(Point(_dir(toward, 'toward').vec().toTuple()) * by)


def _turn(piece, axis_vec, by, about):
    c = Point(about if about is not None else bound(piece, 'center')).vec()
    return piece.turned(c, axis_vec, by)


def tilt(piece, toward, by, about=None):
    """Lean the piece's top toward a side (front, back, left, right) by `by` degrees.
    tilt(p, toward=back, by=90) lays it on its back; on a part lying flat, toward=back lifts its front."""
    d = _dir(toward, 'toward', ['front', 'back', 'left', 'right'])
    return _turn(piece, top.vec().cross(d.vec()), by, about)


def turn(piece, toward, by, about=None):
    """Spin the piece about the vertical so its front turns toward left or right by `by` degrees."""
    if isinstance(toward, Dir) and toward.name != 'X':
        raise ModelError(f"turn() spins a piece about the vertical, so toward= is left or right, not {toward.word}; to lean it, write tilt(p, toward={toward.word if toward.name == 'Y' else 'back'}, by=)")
    d = _dir(toward, 'toward', ['left', 'right'])
    return _turn(piece, front.vec().cross(d.vec()), by, about)


def mirror(piece, x=None, y=None, z=None):
    """Mirror across the plane x = value (or y =, z =)."""
    given = [(p, v) for p, v in (('YZ', x), ('XZ', y), ('XY', z)) if v is not None]
    if len(given) != 1: raise ModelError("mirror() takes exactly one of x=, y=, z= (the plane's position)")
    [(plane, at)] = given
    base = [0, 0, 0]; base['YZ XZ XY'.split().index(plane)] = at
    return Piece(piece.wp().mirror(plane, tuple(base)),
                 {k: m.mirror(plane, tuple(base)) for k, m in piece.marks.items()})


# ---- patterns -------------------------------------------------------------------------------

def _join_all(shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = out + s
    return Piece(out.shape)          # each copy would carry the same mark names, so keep none


def row(piece, count, spacing, toward=right):
    """`count` copies, each `spacing` further toward a side word."""
    step = Point(_dir(toward, 'toward').vec().toTuple()) * spacing
    return _join_all([piece.moved(step * i) for i in range(int(count))])


def ring(piece, count, center=(0, 0, 0), along=top):
    """`count` copies spaced evenly around an axis through `center` that points toward a side word:
    the default `along=top` is vertical; a wheel whose axle runs front to back is `along=back`."""
    c = Point(center).vec(); axis = _dir(along, 'along').vec()
    out = _join_all([Piece(piece.shape.rotate(c, c + axis, 360.0 * i / count)) for i in range(int(count))])
    if count > 1 and abs(out.shape.Volume() - piece.shape.Volume()) < 1e-6:
        raise ModelError(f"ring(): all {int(count)} copies land in the same place, because the piece sits on the axis; move it out to "
                         "where the first copy belongs, or give center=")
    return out


def copies(piece, offsets):
    """One copy of the piece moved by each offset point."""
    if not offsets: raise ModelError("copies(): offsets is empty, so there is nothing to make")
    if not all(isinstance(o, (list, tuple)) and len(o) == 3 for o in offsets):
        raise ModelError(f"copies(): offsets is a list of points, one for each copy: [[0, 0, 0], [10, 0, 0]]; got {_what(offsets)}")
    return _join_all([piece.moved(v) for v in offsets])


# ---- features: they return pieces, so + and - stay the only joins ---------------------------

def drill(side, d, at=None, depth=THROUGH):
    """A round cutter going into `side` (plate.top), at one world point or a list of points. The side
    sets the coordinate along its own axis; depth is a length or `through` (the whole piece)."""
    s = _real_side(side, 'drill'); n = s.dir; inward = -n
    if depth is not THROUGH and _kind_problem(SIZE, depth): raise ModelError(f"drill(): depth needs a length above 0, or `through`; got {_what(depth)}")
    axis = 'XYZ'.index(n.name)
    pts = [s.piece.bb().center.toTuple()] if at is None else (at if at and isinstance(at[0], (list, tuple)) else [at])
    length = getattr(s.piece.bb(), BB[AXES[n.name][2]]) if depth is THROUGH else depth
    out = None
    for p in pts:
        if len(p) != 3: raise ModelError(f"drill at= takes points [x, y, z]; the side sets {n.name.lower()}")
        q = list(p); q[axis] = float(s)
        c = cylinder(length, d=d, along=inward, start=q)
        out = c if out is None else out + c
    return out


def _edges(piece, edges):
    s = _sel(edges)
    wp = piece.wp().edges(s.expr) if s.expr else piece.wp().edges()
    found = [e for e in wp.vals() if all(f(e) for f in s.filters)]
    if not found:
        why = "; do the two pieces meet in this one? (`tiacad describe` shows what touches)" if s.filters else ""
        raise ModelError(f"no edges match {s.label}{why}")
    return cq.Workplane().add(piece.shape).newObject(found)


_SURFACE_TOL = 1e-4      # mm: a point this close to a face lies on it


def _near(pt, shapes):
    """Is the point within _SURFACE_TOL of any of these faces or edges (bounding boxes first)?"""
    v = cq.Vertex.makeVertex(pt.x, pt.y, pt.z)
    for s, bb in shapes:
        if (bb.xmin - _SURFACE_TOL <= pt.x <= bb.xmax + _SURFACE_TOL and
                bb.ymin - _SURFACE_TOL <= pt.y <= bb.ymax + _SURFACE_TOL and
                bb.zmin - _SURFACE_TOL <= pt.z <= bb.zmax + _SURFACE_TOL and
                v.distance(s) < _SURFACE_TOL):
            return True
    return False


_PROBE = 0.01            # mm: how far from an edge where() looks at which piece is there


def _around(edge, t):
    """Eight points _PROBE from the edge at parameter t, in the plane across the edge; the angles
    are offset from the axes so no point lands exactly on an axis-aligned face."""
    p, d = edge.positionAt(t), edge.tangentAt(t).normalized()
    u = d.cross(cq.Vector(0, 0, 1) if abs(d.z) < 0.9 else cq.Vector(1, 0, 0)).normalized()
    w = d.cross(u)
    return [p + (u * math.cos(a) + w * math.sin(a)) * _PROBE
            for a in (math.radians(22.5 + 45 * k) for k in range(8))]


def _inside(shape):
    """A point-in-solid test that builds OpenCascade's classifier once, not on every call."""
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_IN
    from OCP.gp import gp_Pnt
    c = BRepClass3d_SolidClassifier(shape.wrapped)
    def test(p):
        c.Perform(gp_Pnt(p.x, p.y, p.z), _SURFACE_TOL)
        return c.State() == TopAbs_IN
    return test


def where(a, b):
    """The edges where two pieces meet in the piece being finished: fillet(part, r=3,
    edges=where(hub, plate)) rounds only the seam between hub and plate. For `bored = body - bore`,
    where(bore, body) and where(bore, bored) are both the bore's rim where it opens through the
    body's faces; add `& top` for one end.

    An edge is a seam when, just around it, the inside of `a` and the inside of `b` both change and
    do not coincide. That leaves out edges the two share, such as a flush outer corner or anything
    drawn on a face they have in common (a label on a flush shelf)."""
    for p, kw in ((a, 'first'), (b, 'second')):
        if not isinstance(p, Piece):
            raise ModelError(f"where() takes two pieces; the {kw} is {_what(p)}")
    faces = [[(f, f.BoundingBox()) for f in p.shape.Faces()] for p in (a, b)]
    inside_a, inside_b = _inside(a.shape), _inside(b.shape)

    def meets(edge):
        mid = edge.positionAt(0.5)
        if not (_near(mid, faces[0]) and _near(mid, faces[1])):      # cheap test first
            return False
        for t in (0.5, 0.25, 0.75):
            pts = _around(edge, t)
            ina, inb = [inside_a(q) for q in pts], [inside_b(q) for q in pts]
            if len(set(ina)) < 2 or len(set(inb)) < 2 or ina == inb:
                return False
        return True
    return Selector(None, [meets], label="where(...)")


def shell(piece, t, open=()):
    """Hollow to wall t, inward from the outside, leaving the listed sides open (open=[top])."""
    for o in open: _dir(o, 'open')
    if open:
        sel = " or ".join(_sel(a).expr for a in open)
        result = piece.wp().faces(sel).shell(-t)
    else:
        result = piece.wp().shell(-t)
    out = Piece(result, piece.marks)
    if piece.shape.Volume() - out.shape.Volume() < 1e-6:        # the kernel hands the solid back unchanged
        raise ModelError(f"shell(): a wall of t={t:g} leaves no hollow in this piece ({piece.bb().xlen:g} wide, "
                         f"{piece.bb().ylen:g} deep, {piece.bb().zlen:g} high); use a thinner wall")
    return out


def offset(piece, d):
    """Grow every surface by d (negative shrinks); convex edges round off, as a true offset does."""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffsetShape
    from OCP.BRepOffset import BRepOffset_Skin
    from OCP.GeomAbs import GeomAbs_Arc
    if d == 0: raise ModelError("offset(): d is 0, which changes nothing")
    mk = BRepOffsetAPI_MakeOffsetShape()
    mk.PerformByJoin(piece.shape.wrapped, d, 1e-4, BRepOffset_Skin, False, False, GeomAbs_Arc)
    if not mk.IsDone(): raise ModelError(f"offset by {d} failed")
    out = cq.Shape.cast(mk.Shape())
    if not isinstance(out, cq.Solid):
        solids = out.Solids() if hasattr(out, 'Solids') else []
        out = solids[0] if len(solids) == 1 else cq.Solid.makeSolid(cq.Shell(mk.Shape()))
    return Piece(out, piece.marks)


def _largest_that_fits(make, asked):
    """The largest size below `asked` the kernel can make, rounded down to 0.01; None when even a small one fails."""
    low, high = 0.0, asked
    for _ in range(8):
        middle = (low + high) / 2
        try:
            fits = make(middle).val().isValid()
        except Exception:
            fits = False
        low, high = (middle, high) if fits else (low, middle)
    return math.floor(low * 100) / 100 or None


def _finish_edges(piece, edges, word, size):
    """fillet or chamfer; when the kernel gives up, say which size would have worked."""
    make = getattr(_edges(piece, edges), word)
    try:
        return Piece(make(size), piece.marks)
    except Exception as e:
        if not _is_kernel_error(e): raise
        name = {'fillet': 'r', 'chamfer': 'd'}[word]
        fits = _largest_that_fits(make, size)
        if fits is None: raise ModelError(kernel_message(word, e))
        raise ModelError(f"{word}: {name}={size:g} is too large for these edges; the largest that works here is about "
                         f"{name}={fits:g}. Use that or less, or fewer edges (edges=where(a, b), edges=top)")


def fillet(piece, r, edges=ALL):
    """Round edges to radius r."""
    return _finish_edges(piece, edges, 'fillet', r)


def chamfer(piece, d, edges=ALL):
    """Bevel edges at 45 degrees, d along each face."""
    return _finish_edges(piece, edges, 'chamfer', d)


# ---- relations: only inside expect(...) ------------------------------------------------------

class Relation:
    def __init__(self, kind, measure, where=None):
        self.kind, self.measure = kind, measure
        self.where = where          # for a failure message: the box of what is wrong, as text


def _axis_of(piece, fn):
    if 'start' not in piece.marks or 'end' not in piece.marks:
        raise ModelError(f"{fn}() needs pieces with an axis (marks start and end), such as cylinders")
    return piece.mark('start').vec(), (piece.mark('end') - piece.mark('start')).vec().normalized()


def coaxial(a, b):
    """Measures how far b's axis is from a's: 0 when the axes are the same line."""
    def m():
        pa, da = _axis_of(a, 'coaxial'); pb, db = _axis_of(b, 'coaxial')
        off = (pb - pa) - da * (pb - pa).dot(da)
        return max(off.Length, da.cross(db).Length)
    return Relation('coaxial', m)


def touching(a, b):
    """0 when the two solids touch; the gap between them otherwise."""
    return Relation('touching', lambda: a.shape.distance(b.shape))


def clearance(a, b):
    """The smallest distance between the two solids."""
    return Relation('clearance', lambda: a.shape.distance(b.shape))


def no_overlap(a, b):
    """The volume the two solids share."""
    def where():
        box = exact_bounding_box(a.shape.intersect(b.shape))
        return ', '.join(f"{axis} {getattr(box, axis + 'min'):.2f} to {getattr(box, axis + 'max'):.2f}" for axis in 'xyz')
    return Relation('no_overlap', lambda: a.shape.intersect(b.shape).Volume(), where)


def holes_in(piece, d, count=None, at=None, through=None, depth=None, along=None, open=None, tol=0.1):
    """Checks the holes of diameter d in the finished piece, found from its geometry (not from how
    it was built): how many (`count`), where their axes pass (`at`, points; the coordinate along the
    axis is ignored, as for drill), `through=True`/`False`, `depth` of a blind hole, and the axis as
    a side word (`along=top` for holes running bottom to top), and `open=top` for a blind hole cut
    from the top (a counterbore from the wrong face fails). With no count or at, at least one is expected.
    Only valid inside expect()."""
    from .features import check_holes
    if not isinstance(piece, Piece):
        raise ModelError(f"holes_in() checks a piece; got {_what(piece)}")
    axis = _dir(along, 'along').name if along is not None else None
    opens = _dir(open, 'open').word if open is not None else None
    pts = None
    if at is not None:
        pts = at if at and isinstance(at[0], (list, tuple)) else [at]
        if any(len(p) != 3 for p in pts): raise ModelError("holes_in at= takes points [x, y, z]")
    return Relation('holes_in', lambda: check_holes(piece.shape, d, count=count, at=pts, through=through,
                                                 depth=depth, axis=axis, opens=opens, tol=tol))


def cylinders_in(piece, d, count=None, length=None, at=None, along=None, tol=0.1):
    """Checks the outward cylinders of diameter d in the finished piece (a pin's or shaft's sections,
    a hub, a disc's rim; holes are holes_in): how many, how long, where their axes pass, and which
    way they run. With no count or at, exactly one is expected. Only valid inside expect()."""
    from .features import check_cylinders
    if not isinstance(piece, Piece):
        raise ModelError(f"cylinders_in() checks a piece; got {_what(piece)}")
    axis = _dir(along, 'along').name if along is not None else None
    pts = None
    if at is not None:
        pts = at if at and isinstance(at[0], (list, tuple)) else [at]
        if any(len(p) != 3 for p in pts): raise ModelError("cylinders_in at= takes points [x, y, z]")
    return Relation('cylinders_in', lambda: check_cylinders(piece.shape, d, count=count, length=length,
                                                            at=pts, axis=axis, tol=tol))


def parallel(axis):
    """The edges that run along a world axis: parallel(X)."""
    if not isinstance(axis, Axis): raise ModelError(f"parallel() takes a world axis X, Y or Z, got {_what(axis)}")
    return Selector('|' + axis.name, label=f"parallel({axis.name})")


# ---- profiles: on a named plane (XY, YZ, XZ) or on a side of a piece -------------------------

def polygon(plane, *points, at=0):
    """A closed outline through points: [x, y] in the plane's two world axes, or [x, y, z] on a side."""
    if len(points) == 1 and isinstance(points[0], list) and points[0] and isinstance(points[0][0], (list, tuple)):
        raise ModelError("polygon() takes its points one after another, without the outer [ ]: polygon(XY, [0, 0], [10, 0], [0, 10])")
    if len(points) < 3: raise ModelError(f"polygon() needs at least 3 points, got {len(points)}")
    f = _frame(plane, at)
    flat = [_spot('polygon', plane, f, p) for p in points]
    crossing = _crossing(flat, points)
    if crossing: raise ModelError(f"polygon(): the outline crosses itself between {crossing[0]} and {crossing[1]}; "
                                  f"list the points in order around it")
    return Profile(f, lambda: _face_from_points(f, flat))


def rect(plane, *, width=None, depth=None, height=None, left=None, right=None, front=None, back=None,
         bottom=None, top=None, cx=None, cy=None, cz=None, at=0):
    """A rectangle by the same side words as box(), for the two axes in its plane (world values)."""
    g = dict(width=width, depth=depth, height=height, left=left, right=right, front=front, back=back,
             bottom=bottom, top=top, cx=cx, cy=cy, cz=cz)
    if isinstance(plane, Side): normal, level, frame = plane.dir.name, float(plane), _frame(plane, at)
    elif plane in ('XY', 'YZ', 'XZ'):
        normal = {'XY': 'Z', 'YZ': 'X', 'XZ': 'Y'}[plane]; level = at; frame = named_frame(plane, at)
    else: raise ModelError(f"rect() needs a plane (XY, YZ, XZ) or a side of a piece, got {_what(plane)}")
    used = [k for k in AXES[normal] if g[k] is not None]
    if used: raise ModelError(f"rect(): {used[0]} is across the plane; a rectangle on it has no {used[0]}")
    ext = {a: _axis_extent(a, g) for a in 'XYZ' if a != normal}
    a, b = [a for a in 'XYZ' if a != normal]
    corners = []
    for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
        p = {a: ext[a][i], b: ext[b][j], normal: level}
        corners.append(cq.Vector(p['X'], p['Y'], p['Z']))
    return Profile(frame, lambda: cq.Face.makeFromWires(cq.Wire.makePolygon(corners, close=True)))


def circle(plane, *, d=None, r=None, center=None, at=0):
    """On a side: center is a world point on that side (default the face centre). On XY/YZ/XZ: 2D."""
    r = _radius('circle', d, r)
    if isinstance(plane, Side):
        f = _frame(plane, at, center)
        return Profile(f, lambda: cq.Face.makeFromWires(cq.Wire.makeCircle(r, f.plane.origin, f.plane.zDir)))
    f = named_frame(plane, at); c = (0, 0) if center is None else _spot('circle', plane, f, center)
    return Profile(f, lambda: cq.Face.makeFromWires(cq.Wire.makeCircle(r, f.world(c), f.plane.zDir)))


def ellipse(plane, rx, ry, center=None, rotation=0, at=0):
    """An ellipse: rx and ry are its half-widths along the plane's two axes, turned by `rotation` degrees."""
    f = _frame(plane, at)
    c = (0, 0) if center is None else _spot('ellipse', plane, f, center)
    return Profile(f, lambda: cq.Face.makeFromWires(cq.Wire.makeEllipse(
        rx, ry, f.world(c), f.plane.zDir, f.plane.xDir, rotation_angle=rotation)))


def ngon(plane, sides, d, center=None, at=0):
    """Regular polygon, `d` across corners, first corner on the profile's +x side."""
    if sides < 3: raise ModelError("ngon needs at least 3 sides")
    f = _frame(plane, at)
    cx, cy = (0, 0) if center is None else _spot('ngon', plane, f, center)
    pts = [(cx + d / 2 * math.cos(2 * math.pi * i / sides),
            cy + d / 2 * math.sin(2 * math.pi * i / sides)) for i in range(int(sides))]
    return Profile(f, lambda: _face_from_points(f, pts))


def slot(plane, start, end, d, at=0):
    """A stadium: half-circles of diameter d at start and end, joined by straight sides."""
    f = _frame(plane, at)
    (x0, y0), (x1, y1) = _spot('slot', plane, f, start), _spot('slot', plane, f, end)
    L = math.hypot(x1 - x0, y1 - y0)
    if L == 0: return circle(plane, d=d, center=start, at=at)
    nx, ny = -(y1 - y0) / L * d / 2, (x1 - x0) / L * d / 2       # half-width normal
    def make():
        a = cq.Vector(*f.world((x0 + nx, y0 + ny)).toTuple()); b = f.world((x1 + nx, y1 + ny))
        c = f.world((x1 - nx, y1 - ny)); e = f.world((x0 - nx, y0 - ny))
        tip1 = f.world((x1 + (x1 - x0) / L * d / 2, y1 + (y1 - y0) / L * d / 2))
        tip0 = f.world((x0 - (x1 - x0) / L * d / 2, y0 - (y1 - y0) / L * d / 2))
        edges = [cq.Edge.makeLine(a, b), cq.Edge.makeThreePointArc(b, tip1, c),
                 cq.Edge.makeLine(c, e), cq.Edge.makeThreePointArc(e, tip0, a)]
        return cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))
    return Profile(f, make)


class Segment:
    def __init__(self, kind, *pts): self.kind, self.pts = kind, pts


def line(to):
    """A straight segment of a path(), to a point written as the path's start is."""
    return Segment('line', to)


def arc(through, to):
    """A circular segment of a path(), passing `through` one point and ending at `to`."""
    return Segment('arc', through, to)


def path(plane, start, *segments, at=0):
    """A closed profile of lines and arcs from `start`; it closes back to start with a line."""
    f = _frame(plane, at)
    for sg in segments:
        if not isinstance(sg, Segment): raise ModelError("path() takes line(to) and arc(through, to) after start")
    if not segments: raise ModelError("path() needs line(to) and arc(through, to) after its start")
    first = _spot('path', plane, f, start)
    steps = [[_spot('path', plane, f, p) for p in sg.pts] for sg in segments]
    def make():
        edges, here = [], first
        for pts in steps:                       # one point: a line to it; two: an arc through the first
            if len(pts) == 1: edges.append(cq.Edge.makeLine(f.world(here), f.world(pts[0])))
            else: edges.append(cq.Edge.makeThreePointArc(f.world(here), f.world(pts[0]), f.world(pts[1])))
            here = pts[-1]
        if math.dist(here, first) > 1e-9: edges.append(cq.Edge.makeLine(f.world(here), f.world(first)))
        return cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))
    return Profile(f, make)


TEXT_FONT = "Liberation Sans"


@functools.lru_cache(maxsize=None)
def _fonts():
    """Fonts the kernel can see. It draws an unknown one in some other font without saying so."""
    from OCP.Font import Font_FontMgr
    from OCP.TColStd import TColStd_SequenceOfHAsciiString
    names = TColStd_SequenceOfHAsciiString()
    Font_FontMgr.GetInstance_s().GetAvailableFontsNames(names)
    return sorted({n.ToCString() for n in names})


def text(plane, s, size, center=None, at=0, font=TEXT_FONT, style="regular"):
    """On a side: reads left to right seen from outside; center is a world point on that side
    (default the face centre). On XY/YZ/XZ: a 2D point."""
    if not str(s).strip(): raise ModelError("text() has nothing to draw")
    if style not in ('regular', 'bold', 'italic'): raise ModelError(f'text(): style is "regular", "bold" or "italic", not {style!r}')
    if font != TEXT_FONT and font not in _fonts():
        near = difflib.get_close_matches(font, _fonts(), 3)
        raise ModelError(f"text(): no font {font!r} on this computer" + (f"; did you mean {', '.join(near)}?" if near else ""))
    if isinstance(plane, Side):
        return Profile(_frame(plane, at, center), text=dict(s=str(s), size=size, center=(0, 0), font=font, style=style))
    return Profile(named_frame(plane, at), text=dict(s=str(s), size=size, center=center or (0, 0), font=font, style=style))


def _solid(shape, why):
    """The kernel calls a flat result valid; a piece with no volume is a mistake in how it was asked for."""
    if abs(shape.Volume()) < 1e-6: raise ModelError(f"the result has no volume: {why}")
    return Piece(shape)


def extrude(profile, length, taper=0):
    """Positive length grows along the frame's `out` direction (out of a side); negative goes in."""
    f = profile.frame
    if length == 0: raise ModelError("extrude(): the length is 0; give a positive one (out of a side) or a negative one (into it)")
    if profile.text:
        if taper: raise ModelError("extrude(): text cannot be tapered; leave out taper=")
        t = profile.text
        sign = 1 if f.out.dot(f.plane.zDir) > 0 else -1
        wp = cq.Workplane(f.plane).center(*t['center'])
        return Piece(wp.text(t['s'], t['size'], sign * length, font=t['font'], kind=t['style'],
                             halign='center', valign='center', combine=False))
    piece = _solid(cq.Solid.extrudeLinear(profile.face(), f.out * length, taper=taper), "the outline encloses no area")
    if not piece.shape.isValid(): raise ModelError("extrude(): the outline crosses itself; list its points in order around it")
    if taper:
        b, out = piece.bb(), f.out
        reached = abs(b.xlen * out.x) + abs(b.ylen * out.y) + abs(b.zlen * out.z)
        if reached < abs(length) - 1e-3:
            raise ModelError(f"extrude(): with taper={taper:g} the shape closes to an edge at {reached:.2f}, before its length "
                             f"{abs(length):g}; use a smaller taper or a shorter length")
    return piece


def revolve(profile, axis=Z, angle=360, about=(0, 0, 0)):
    """Spin a profile around a world axis through `about`. The profile must stay on one side of the axis."""
    if isinstance(axis, Dir): raise ModelError(f"revolve() axis= is a world axis; for {axis.word}, write axis={axis.name}")
    if not isinstance(axis, Axis): raise ModelError(f"revolve() axis= is a world axis X, Y or Z, got {_what(axis)}")
    if not 0 < abs(angle) <= 360: raise ModelError(f"revolve(): angle={angle:g} must be between 0 and 360 degrees")
    o = Point(about).vec()
    plane = profile.frame.plane
    off = (plane.origin - o).dot(plane.zDir)
    if abs(axis.vec().dot(plane.zDir)) < 1e-9 and abs(off) > 1e-6:      # it would build, with every radius wrong
        raise ModelError(f"revolve(): the profile is drawn {abs(off):g} mm to one side of the axis, so its distances from the axis are not the "
                         f"ones drawn; draw it on the plane through the axis (at=), or move the axis with about=")
    return _solid(cq.Solid.revolve(profile.face(), angle, o, o + axis.vec()),
                  f"the profile spins in its own plane; for axis={axis.name} draw it on a plane that contains {axis.name}, "
                  f"such as {'XZ' if axis.name != 'Y' else 'YZ'}")


def sweep(profile, path):
    """Carry a profile along a list of points; corners are mitred."""
    if not isinstance(path, (list, tuple)) or len(path) < 2:
        raise ModelError("sweep() path= needs a list of at least 2 points [x, y, z] to run along"
                         + ("; path(...) draws a flat outline to extrude, not a route" if isinstance(path, Profile) else ""))
    w = cq.Wire.makePolygon([Point(p).vec() for p in path])
    f = profile.face()
    start = [round(v, 4) for v in Point(path[0])]
    if cq.Vertex.makeVertex(*Point(path[0])).distance(cq.Face.makeFromWires(f.outerWire())) > 1e-4:
        c = f.outerWire().BoundingBox().center
        raise ModelError(f"sweep(): the path starts at {start}, but the profile is drawn around "
                         f"{[round(v, 4) + 0.0 for v in c.toTuple()]}; draw it at the path's first point (center= and at=)")
    first = (Point(path[1]) - path[0]).vec()
    if first.Length < 1e-9: raise ModelError("sweep(): the path's first two points are the same")
    if abs(first.normalized().dot(profile.frame.plane.zDir)) < 0.02:
        raise ModelError("sweep(): the path leaves along the profile's own plane, so nothing is swept out; draw the profile on the "
                         "plane the path goes through: XY for a path going up, YZ for right, XZ for back")
    return Piece(cq.Solid.sweep(f.outerWire(), f.innerWires(), w, makeSolid=True, transitionMode='right'))


def loft(*profiles, ruled=False):
    """Blend between profiles on parallel planes; ruled=True joins them with straight lines."""
    if len(profiles) < 2: raise ModelError(f"loft() needs at least 2 profiles, got {len(profiles)}")
    faces = [p.face() for p in profiles]
    if any(f.innerWires() for f in faces):
        raise ModelError("loft() blends outlines, so a hole in a profile would be filled; loft the outside and the inside "
                         "separately, then subtract")
    return _solid(cq.Solid.makeLoft([f.outerWire() for f in faces], ruled), "the profiles lie on one plane; set them apart with at=")


def hull(*pieces):
    """Convex hull of the pieces' tessellated vertices."""
    if not pieces: raise ModelError("hull() needs at least one piece")
    import numpy as np
    from scipy.spatial import ConvexHull
    pts = np.array([v.toTuple() for p in pieces for v in p.shape.tessellate(0.01)[0]])
    h = ConvexHull(pts)
    faces = [cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*pts[i]) for i in s], close=True))
             for s in h.simplices]
    return Piece(cq.Solid.makeSolid(cq.Shell.makeShell(faces)).fix())


FUNCS = {f.__name__: f for f in (
    box, inset, cylinder, cone, sphere, torus, mark, place, move, tilt, turn, mirror, row, ring, copies,
    drill, shell, offset, fillet, chamfer, where, coaxial, touching, clearance, no_overlap, holes_in, cylinders_in, parallel,
    polygon, rect, circle, ellipse, ngon, slot, line, arc, path, text, extrude, revolve, sweep, loft, hull)}
RELATIONS = ('coaxial', 'touching', 'clearance', 'no_overlap', 'holes_in', 'cylinders_in')

# What each argument must be, by name; "function.argument" where a word means something else there.
# run() checks every call against this before anything is built, and `tiacad help` prints it.
NUMBER, SIZE, COUNT, TALLY, PIECE, PROFILE, LIST, POINT = 'number', 'size', 'count', 'tally', 'piece', 'profile', 'list', 'point'
KIND_TEXT = {NUMBER: 'a number', SIZE: 'a number above 0', COUNT: 'a whole number, 1 or more',
             TALLY: 'a whole number (0: there must be none)', PIECE: 'a piece',
             PROFILE: 'a profile, such as rect(...) or circle(...)', LIST: 'a list', POINT: 'a point [x, y, z]'}
ARG_KINDS = {
    **{k: NUMBER for k in ('left right front back bottom top cx cy cz by spacing x y z at length taper angle rotation '
                           'tol wall floor roof').split()},
    **{k: SIZE for k in 'width depth height d r t size major minor rx ry'.split()},
    'count': COUNT, 'sides': COUNT, 'piece': PIECE, 'a': PIECE, 'b': PIECE, 'pieces': PIECE,
    'profile': PROFILE, 'profiles': PROFILE, 'offsets': LIST, 'about': POINT,
    **{f'{f}.length': SIZE for f in ('cylinder', 'cone', 'cylinders_in')},
    **{f'cone.{k}': NUMBER for k in ('d1', 'd2', 'r1', 'r2')},           # 0 is a point
    **{f'{f}.center': POINT for f in ('cylinder', 'cone', 'sphere', 'torus', 'ring')},
    **{f'{f}.start': POINT for f in ('cylinder', 'cone')},
    **{f'{f}.open': LIST for f in ('inset', 'shell')},
    'holes_in.count': TALLY, 'cylinders_in.count': TALLY, 'offset.d': NUMBER, 'drill.depth': None, 'drill.at': None, 'holes_in.at': None, 'cylinders_in.at': None,
}


def _kind_problem(kind, v):
    """Why `v` is not this kind of value, or None."""
    number = isinstance(v, (int, float)) and not isinstance(v, bool)
    fits = {NUMBER: number, SIZE: number and v > 0, COUNT: number and v >= 1 and v == int(v), TALLY: number and v >= 0 and v == int(v),
            PIECE: isinstance(v, Piece), PROFILE: isinstance(v, Profile), LIST: isinstance(v, (list, tuple)),
            POINT: isinstance(v, (list, tuple)) and len(v) == 3}[kind]
    if fits: return None
    got = ('a piece' if isinstance(v, Piece) else 'a profile (extrude it first)' if isinstance(v, Profile) and kind == PIECE
           else 'a profile' if isinstance(v, Profile) else 'a model read by use(); name the piece in it, such as part.body'
           if isinstance(v, Namespace) else _what(v))
    fix = (f"; write [{v!r}]" if kind == LIST and isinstance(v, Dir)
           else f"; {v!r} is a direction, and this is a position such as 0" if kind == NUMBER and isinstance(v, Axis)
           else f"; for the middle of that side write name.{v.dir.word}.center" if kind == POINT and isinstance(v, Side)
           else f"; name the piece, and choose its edges with edges={v.dir.word}" if kind == PIECE and isinstance(v, Side)
           else "; list them one after another, without [ ]" if kind in (PIECE, PROFILE) and isinstance(v, list) else '')
    return f"needs {KIND_TEXT[kind]}, got {got}{fix}"


def _check_args(name, fn, args, kw):
    """Missing, extra and wrong-kind arguments, in this language's words instead of Python's."""
    sig = inspect.signature(fn)
    takes = ', '.join(p.name for p in sig.parameters.values() if p.kind is not p.VAR_KEYWORD)
    try:
        given = sig.bind(*args, **kw)
    except TypeError:
        missing = [p.name for p in list(sig.parameters.values())[len(args):]
                   if p.default is p.empty and p.kind is p.POSITIONAL_OR_KEYWORD and p.name not in kw]
        first = list(sig.parameters)[0]
        if first == 'plane' and not (args and (isinstance(args[0], Side) or args[0] in ('XY', 'YZ', 'XZ'))):
            raise ModelError(f"{name}() starts with what to draw on: XY, XZ, YZ or a side of a piece, such as {name}(plate.top, ...) (tiacad help {name})")
        if missing: raise ModelError(f"{name}() needs {' and '.join(k + '=' for k in missing)}; it takes {takes} (tiacad help {name})")
        twice = [k for k in list(sig.parameters)[:len(args)] if k in kw]
        if twice: raise ModelError(f"{name}() is given {twice[0]} twice")
        plain = [p.name for p in sig.parameters.values() if p.kind is p.POSITIONAL_OR_KEYWORD]
        if 'r' in sig.parameters and len(args) == len(plain) + 1:
            raise ModelError(f"{name}(): write d={args[-1]} or r={args[-1]}; a round size always says whether it is the diameter or the radius")
        raise ModelError(f"{name}() has {len(args)} values without a label, but takes "
                         + (f"at most {len(plain)} ({', '.join(plain)})" if plain else "none") + f"; label them: {takes} (tiacad help {name})")
    for p in sig.parameters.values():
        kind = ARG_KINDS.get(f'{name}.{p.name}', ARG_KINDS.get(p.name))
        if kind is None or p.name not in given.arguments: continue
        value = given.arguments[p.name]
        for v in value if p.kind is p.VAR_POSITIONAL else [value]:
            why = None if v is None and p.default is None else _kind_problem(kind, v)
            if why and p.name == 'at' and isinstance(v, (list, tuple)):
                why = ("is how far XY, XZ or YZ is from 0, one number; " + ("the position is center=" if 'center' in sig.parameters else
                       "the position is part of the shape's own points or sides"))
            if why and p.name == 'spacing' and isinstance(v, (list, tuple)): why += "; the distance is one number, and toward= says which way"
            if why: raise ModelError(f"{name}(): {p.name} {why}")


# Python the language leaves out, and what to write instead (spec section 15).
NOT_IN_LANGUAGE = {
    **dict.fromkeys(('For', 'While', 'ListComp', 'GeneratorExp'), 'repeat a piece with row(), ring() or copies()'),
    **dict.fromkeys(('If', 'IfExp', 'Compare', 'BoolOp'), 'a model has no conditions; use a parameter, or a second file with use()'),
    **dict.fromkeys(('FunctionDef', 'Lambda', 'ClassDef'), 'put the reusable part in its own file and read it with use("./part.tiacad", size=5)'),
    **dict.fromkeys(('Import', 'ImportFrom'), 'read another model with use("./part.tiacad")'),
    'AugAssign': 'a name is given once; use a new name for the changed value',
    'Assert': 'write expect(plate, top=6) or expect(clearance(a, b), min=1)', 'AnnAssign': 'write name = value', 'Dict': 'give each number its own name',
    'JoinedStr': 'text() takes a number as it is: text(plate.top, number, size=6)',
}


def not_in_language(node):
    kind = type(node).__name__
    if isinstance(node, ast.Assign): return "write one name per line: name = value"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        word = node.func.attr
        if word in PIECE_ATTRS: return f"write it without the ( ): {ast.unparse(node.func)}"
        return (f"there are no methods; write {word}({ast.unparse(node.func.value)}, ...)" if word in FUNCS
                else f"there are no methods, so '.{word}(...)' has no meaning") + (hint(word) if word not in FUNCS else "")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        word = node.func.id
        near = difflib.get_close_matches(word, STATEMENTS, 1)
        return (f"{word}() makes something, so give it a name: part = {word}(...)" if word in FUNCS or word == 'use' else
                "nothing is printed from a model; `tiacad describe` tells you about its pieces" if word == 'print' else
                f"unknown statement {word}()" + (f"; did you mean {near[0]}()?" if near else "; a line is name = value, expect(...) or export(...)"))
    advice = NOT_IN_LANGUAGE.get(kind)
    word = {'For': "'for'", 'While': "'while'", 'If': "'if'", 'IfExp': "'if'", 'Compare': 'a comparison', 'BoolOp': "'and'/'or'",
            'ListComp': 'a list comprehension', 'GeneratorExp': 'a generator', 'FunctionDef': "'def'", 'Lambda': "'lambda'",
            'ClassDef': "'class'", 'Import': "'import'", 'ImportFrom': "'import'", 'AugAssign': "changing a name ('+=')",
            'AnnAssign': 'name: value', 'Dict': 'a dictionary', 'JoinedStr': 'an f-string', 'Assert': "'assert'"}.get(kind, kind)
    return f"{word} is not part of the language" + (f"; {advice}" if advice else "")


MATH = {'tan': lambda a: math.tan(math.radians(a)), 'sin': lambda a: math.sin(math.radians(a)),
        'cos': lambda a: math.cos(math.radians(a)), 'atan': lambda v: math.degrees(math.atan(v)),
        'sqrt': math.sqrt, 'min': min, 'max': max, 'abs': abs, 'round': round,
        'point': lambda x, y, z: Point((x, y, z))}
UNITS = {'mm': 1.0, 'cm': 10.0, 'in': 25.4, 'ft': 304.8}
# Names a model can never reuse: values, planes and world axes.
FIXED = {'True': True, 'False': False, 'XY': 'XY', 'YZ': 'YZ', 'XZ': 'XZ', 'X': X, 'Y': Y, 'Z': Z,
         'pi': math.pi, **{f'_unit_{u}': v for u, v in UNITS.items()}}
# Words a model may reuse as its own names (a piece called `top` or `ring`); see run().
SHADOWABLE = {**DIRS, 'all': ALL, 'circles': Selector('%CIRCLE', label='circles'), 'vertical': Selector('|Z', label='vertical'),
              'through': THROUGH}
# 3/8in is three eighths of an inch, as it is written on a drawing, and not 3 divided by 8 inches.
UNIT_RE = re.compile(r'(?<![\w./])(\d+\s*/\s*\d+|\d+(?:\.\d+)?)(mm|cm|in|ft)\b|(?<=/)(\d+(?:\.\d+)?)(mm|cm|in|ft)\b')


_TEXT_RE = re.compile(r'("""(?:[^\\]|\\.)*?"""|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|#[^\n]*)', re.S)


def with_units(src):
    """The model's text with each length in millimetres, 2.91in -> (2.91*_unit_in). Quoted text and comments stay as written."""
    return "".join(part if i % 2 else UNIT_RE.sub(lambda m: f"({m[1] or m[3]}*_unit_{m[2] or m[4]})", part)
                   for i, part in enumerate(_TEXT_RE.split(src)))


STATEMENTS = ('export', 'expect')

# Words an agent brings from version 1, OpenSCAD or CadQuery, and what to write instead. Checked
# only after a name, keyword or attribute has already failed, so it costs nothing in a good model.
HINTS = {
    # functions
    'rotate': 'tilt(p, toward=back, by=10) leans the top; turn(p, toward=right, by=90) spins about the vertical',
    'translate': 'place(p, bottom=base.top) to put it against something, or move(p, toward=right, by=5)',
    'cube': 'box(width=, depth=, height=)', 'union': 'a + b', 'difference': 'a - b', 'intersection': 'a & b',
    'linear_extrude': 'extrude(profile, length)', 'rotate_extrude': 'revolve(profile, axis=Z)',
    'square': 'rect(plane, width=, depth=, ...)', 'face': 'a side of the piece: plate.top, outer.front',
    'flush': 'touching(a, b)', 'hole': 'drill(plate.top, d=, at=...) to make one; expect(holes_in(p, d=, count=)) to check them',
    'linear_pattern': 'row(p, count=, spacing=, toward=right)',
    'polar_pattern': 'ring(p, count=)', 'circular_pattern': 'ring(p, count=)',
    **dict.fromkeys(('grid', 'array'), 'row(row(p, count=4, spacing=10), count=3, spacing=10, toward=back)'),
    **dict.fromkeys(('fuse', 'join', 'combine', 'add'), 'a + b'), **dict.fromkeys(('cut', 'subtract'), 'a - b'),
    'intersect': 'a & b', 'scale': 'the size you want into its own dimensions; a finished piece is not stretched',
    'up': 'top', 'down': 'bottom', 'forward': 'front', 'backward': 'back',
    'minkowski': 'offset(p, d=) to grow it, or fillet(p, r=) to round it',
    'countersink': 'cone(d1=9, d2=4.5, length=2.25, along=bottom, start=[x, y, plate.top]) and subtract it with the drill()',
    'counterbore': 'drill(plate.top, d=4.5) + drill(plate.top, d=9, depth=3), and subtract both',
    'pocket': 'plate - extrude(rect(plate.top, cx=, width=, cy=, depth=), -3)',
    'thread': 'a plain hole: 2.8 lets an M3 screw cut its own thread, 3.4 lets it pass. Threads are not modelled',
    **dict.fromkeys(('hexagon', 'hex', 'nut'), 'extrude(ngon(plane, sides=6, d=1.1547 * across_flats), length)'),
    **dict.fromkeys(('prism', 'wedge'), 'extrude(polygon(YZ, [0, 0], [20, 0], [20, 10]), length)'),
    'tube': 'cylinder(d=20, length=30) - cylinder(d=16, length=30)', 'pipe': 'sweep(circle(XY, d=8) - circle(XY, d=6), path=[...])',
    'rounded': 'fillet(p, r=, edges=)', 'bevel': 'chamfer(p, d=, edges=)',
    'spline': 'path(plane, start, arc(through, to), ...); curves are arcs', 'triangle': 'polygon(plane, [0, 0], [10, 0], [0, 10])',
    # keywords
    'radius': 'r=', 'diameter': 'd=', 'thickness': 't=', 'distance': 'by=', 'degrees': 'by=', 'direction': 'toward=', 'n': 'count=',
    'shell.wall': 't= (one thickness everywhere; for a different floor subtract inset(p, wall=, floor=, open=[top]))',
    **{f'torus.{k}': 'major= (radius to the middle of the tube) and minor= (radius of the tube)' for k in ('d', 'r', 'd1', 'd2')},
    **{f'ngon.{k}': 'd=, across the corners; for a hexagon that is 1.1547 times its size across the flats' for k in ('flats', 'width', 'size')},
    'ring.spacing': 'count= alone; the copies are spaced evenly around the full circle',
    **{f'extrude.{k}': 'the length by position: extrude(profile, 5)' for k in ('height', 'depth', 'distance', 'by')},
    **{f'mirror.{k}': 'x=, y= or z=, where the mirror stands: mirror(p, x=0) swaps left and right, y= front and back, z= top and bottom'
       for k in ('across', 'plane', 'axis', 'about', 'toward', *DIRS)},
    **{f'{f}.{k}': f'start=[x, y, z] (the middle of its first end) or center=; to put it against something, place({f}(...), on=plate)'
       for f in ('cylinder', 'cone') for k in ('at', 'position', 'on', 'bottom', 'top', 'left', 'right', 'front', 'back', 'cx', 'cy', 'cz')},
    **{f'sphere.{k}': 'center=[x, y, z]' for k in ('at', 'position', 'cx', 'cy', 'cz')},
    'box.on': 'place(box(...), on=plate)', 'box.at': 'left=, front=, bottom= (or cx=, cy=, cz= for its middle)',
    'box.center': 'cx=, cy=, cz=, one for each direction', 'box.position': 'left=, front=, bottom= (or cx=, cy=, cz= for its middle)',
    **{f'cone.{k}': 'd1= and d2=, the sizes of its two ends (d2=0 for a point)' for k in ('d', 'r')},
    'drill.r': 'd=, the diameter', 'drill.through': 'nothing for that: a drill goes right through unless depth= is given',
    'drill.count': 'at=[[10, 10, plate.top], [20, 10, plate.top]], one point for each hole',
    'holes_in.r': 'd=, the diameter', 'cylinders_in.r': 'd=, the diameter', 'chamfer.r': 'd= (fillet() takes r=)', 'fillet.d': 'r= (chamfer() takes d=)',
    'ring.r': 'the distance into the piece itself, by placing it first: ring(place(p, cx=20), count=6)',
    **{f'ring.{k}': 'count= alone; a ring always goes the whole way round' for k in ('angle', 'start', 'end')},
    'slot.length': 'start= and end=, the centres of its two round ends',
    'color': 'the color where the piece is exported: export(p, color="red")',
    'size': 'width=, depth=, height= (left to right, front to back, bottom to top)',
    'min': 'the side words: left=, front=, bottom= (two per axis)', 'max': 'right=, back=, top=',
    'axis': 'along= with a side word (along=right)', 'base': 'start=', 'step': 'row(p, count=, spacing=, toward=)',
    'at': 'offsets= (copies() moves a copy by each point)', 'around': 'ring(p, count=)',
    **{f'inset.{k}': 'thicknesses: wall=, floor= (bottom), roof= (top), open=[top] for a side with none'
       for k in ('by', 'left', 'right', 'front', 'back', 'bottom', 'top')},
    **{f'move.{k}': 'move(p, toward=right, by=5)' for k in ('x', 'y', 'z')},
    **{f'{f}.height': 'length= (and along= for its direction, along=top by default)' for f in ('cylinder', 'cone')},
    **{f'{f}.axis': 'toward= with a side word (toward=back)' for f in ('row', 'move')},
}
V1_BOUNDS = {'x0': 'left', 'x1': 'right', 'y0': 'front', 'y1': 'back', 'z0': 'bottom', 'z1': 'top'}
ATTR_HINTS = {
    **{k: f'.{v}' for k, v in V1_BOUNDS.items()},
    'size': '.width, .depth or .height', 'position': '.center, or a side such as .left', 'w': '.width', 'l': '.depth', 'h': '.height', 'length': '.width, .depth or .height',
    'min': '.left/.front/.bottom', 'max': '.right/.back/.top', 'base': '.start',
}


def hint(word, table=None):
    table = HINTS if table is None else table
    return f"; write {table[word]}" if word in table else ""


def _keyword_hint_fits(word, fn):
    """A keyword hint that names a keyword ('axis' -> 'along= ...') only helps if this function takes
    that keyword; otherwise it sends the writer to a second error (ring(axis=) -> along= -> no along)."""
    m = re.match(r'(\w+)=', HINTS[word])
    return m is None or m.group(1) in signature(fn)


# What usually makes the geometry kernel give up, per function, and what to try. The kernel's own
# message ('BRep_API: command not done') names no cause.
KERNEL_ADVICE = {
    'fillet': "r may be larger than a face next to one of these edges allows, or the edges meet at a "
              "corner it cannot blend; try a smaller r, or fewer edges (edges=where(a, b), edges=top)",
    'chamfer': "d may be larger than a face next to one of these edges allows, or the edges meet at a "
               "corner it cannot bevel; try a smaller d, or fewer edges (edges=where(a, b), edges=top)",
    'shell': "t may be thicker than a part of the piece, or a rounded face cannot be offset by it; "
             "try a smaller t, or build the hollow with inset() or a subtract",
    'offset': "d may be larger than a concave corner or a small feature allows; try a smaller d",
    'loft': "the profiles may have different numbers of edges or be twisted relative to each other",
    'sweep': "the profile may meet itself at a sharp corner of the path; widen the corner or shrink the profile",
    'revolve': "the profile may cross the axis; keep it on one side of the axis",
}


def _is_kernel_error(e):
    """Failures raised by OpenCascade itself (StdFail_NotDone, Standard_Failure, ...), not our code."""
    return type(e).__module__.startswith('OCP') or type(e).__name__.startswith(('Standard_', 'StdFail_')) \
        or 'TopoDS' in str(e)


def kernel_message(what, e):
    if not _is_kernel_error(e): return f"{what}(): {e or type(e).__name__}"
    advice = KERNEL_ADVICE.get(what)
    return (f"{what}: the geometry kernel could not do this ({e})"
            + (f"; {advice}" if advice else "; check that the pieces overlap or touch as intended"))


def signature(fn):
    code = fn.__code__
    return code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]


def _vec_op(a, b, op):
    """Lists of three numbers are points: + and - work elementwise, * and / by a number."""
    if isinstance(a, list) and len(a) == 3: a = Point(a)
    if isinstance(b, list) and len(b) == 3: b = Point(b)
    return op(a, b)


def _check_label(node):
    """How a failed check names itself: the call without list arguments (a long at=[...] list adds
    nothing, since the message names the point that failed)."""
    if isinstance(node, ast.Call):
        node = ast.Call(func=node.func, args=node.args,
                        keywords=[k for k in node.keywords if not isinstance(k.value, ast.List)])
    return ast.unparse(node)


def _input_names(node):
    """Names an expression builds from. `a.top` or `a.hole_top` only reads `a` (a reference), so a
    name seen only as the object of an attribute is not an input; `a` on its own, or `a + b`, is."""
    names = set()
    def walk(n):
        if isinstance(n, ast.Attribute):
            if not isinstance(n.value, ast.Name):
                walk(n.value)
            return
        if isinstance(n, ast.Name):
            names.add(n.id)
        for child in ast.iter_child_nodes(n):
            walk(child)
    walk(node)
    return names


STD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'stdlib')


def used_file(spec, path):
    """The file use(spec) reads in the model at `path`: std/... is the library that ships with TiaCAD."""
    return os.path.join(STD, *spec.split('/')[1:]) if spec.startswith('std/') else os.path.join(os.path.dirname(path), spec)


def _library():
    return sorted('std/' + os.path.relpath(os.path.join(d, f), STD).replace(os.sep, '/')
                  for d, _, files in os.walk(STD) for f in files if f.endswith('.tiacad'))


def _parameters(path):
    """The names a model file gives a plain value: what use() and --set can change."""
    try:
        tree = ast.parse(with_units(open(path).read()))
    except SyntaxError:
        return []           # run() reports it, with its line
    makes_piece = lambda v: any(isinstance(n, ast.Call) and getattr(n.func, 'id', '') not in MATH for n in ast.walk(v)) \
        or isinstance(v, ast.List)
    return [st.targets[0].id for st in tree.body if isinstance(st, ast.Assign) and isinstance(st.targets[0], ast.Name)
            and not makes_piece(st.value)]


def run(path, overrides=None):
    overrides = dict(overrides or {})
    src = with_units(open(path).read())
    try:
        tree = ast.parse(src, path)
    except SyntaxError as e:
        line = (e.text or '') if e.lineno else ''
        spaced = re.search(r'(\d+(?:\.\d+)?)\s+(mm|cm|in|ft)\b', line)
        tip = ("; ${...} is the YAML format's template: write the expression plainly (width=w)" if '${' in line
               else f"; a unit joins its number with no space: {spaced[1]}{spaced[2]}" if spaced else '')
        raise ModelError(f"{path}:{e.lineno}: not valid TiaCAD syntax: {e.msg}{tip}")
    env, lines, exports, checks, deps, nodes = {}, {}, [], [], {}, {}
    export_lines, check_reads = {}, {}
    later = {t.id: st.lineno for st in reversed(tree.body) if isinstance(st, ast.Assign)
             for t in st.targets if isinstance(t, ast.Name)}

    def fail(node, msg):
        raise ModelError(f"{path}:{node.lineno}: {msg}")

    def lookup(n, name, table, what):
        if name in table: return table[name]
        if what == 'name' and name in later:
            fail(n, f"'{name}' is defined on line {later[name]}; a name has to be defined before it is used")
        near = difflib.get_close_matches(name, [k for k in table if not k.startswith('_')], 1)
        # A name nobody defined is more likely a typing slip than another tool's word: a hint that is a keyword cannot help it
        if name in HINTS and (what == 'function' or not near and not re.match(r'\w+=', HINTS[name])):
            fail(n, f"unknown {what} '{name}'" + (" (no line above defines it)" if what == 'name' else "") + hint(name))
        quotes = f'; text is written in quotes: "{name}"' if what == 'name' else ""
        fail(n, f"unknown {what} '{name}'" + (f"; did you mean '{near[0]}'?" if near else quotes))

    def check_kw(n, name, fn, kw):
        if fn.__code__.co_flags & 0x08: return        # **names: mark() and place() take mark names
        for k in kw:
            if k not in signature(fn):
                if f"{name}.{k}" in HINTS: fail(n, f"{name}() has no '{k}'" + hint(f"{name}.{k}"))
                if k in HINTS and _keyword_hint_fits(k, fn): fail(n, f"{name}() has no '{k}'" + hint(k))
                near = difflib.get_close_matches(k, signature(fn), 1)
                fail(n, f"{name}() has no '{k}'" + (f"; did you mean '{near[0]}'?" if near else f"; it takes {', '.join(signature(fn))}"))

    def ev(n):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.List): return [ev(e) for e in n.elts]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            if isinstance(v, (Piece, Profile)): fail(n, "a piece has no negative; subtract it from another piece: a - b")
            if isinstance(v, list): v = Point(v)
            return -v if isinstance(n.op, ast.USub) else +v
        if isinstance(n, ast.Name):
            if n.id in env: return env[n.id]
            return lookup(n, n.id, {**env, **FIXED, **SHADOWABLE}, 'name')
        if isinstance(n, ast.Attribute):
            obj = ev(n.value)
            if isinstance(obj, Namespace):
                if n.attr.startswith('_'): fail(n, f"'{n.attr}' is private to {obj.path}")
                return lookup(n, n.attr, obj.env, f"name in {obj.path}")
            if isinstance(obj, Piece):
                try: return bound(obj, n.attr)
                except KeyError:
                    if n.attr in ATTR_HINTS: fail(n, f"a piece has no '.{n.attr}'" + hint(n.attr, ATTR_HINTS))
                    near = difflib.get_close_matches(n.attr, PIECE_ATTRS + sorted(obj.marks), 1)
                    fail(n, f"a piece has no '.{n.attr}'" + (f"; did you mean '.{near[0]}'?" if near else "")
                         + f" (sides: {', '.join(DIRS)}; sizes: width, depth, height"
                         + (f"; marks: {', '.join(sorted(obj.marks))})" if obj.marks else ")"))
            if isinstance(obj, Side):
                if n.attr == 'center': return side_center(obj)
                fail(n, f"a side has only '.center' (the centre of that face); '.{n.attr}' is not one"
                     + (f". The side by itself is its {n.attr}" if n.attr == obj.dir.name.lower() else ""))
            if isinstance(obj, (Point, list)) and n.attr in ('x', 'y', 'z'): return getattr(Point(obj), n.attr)
            fail(n, f"'.{n.attr}' needs a piece, a point or a use() namespace")
        if isinstance(n, ast.Subscript):
            fail(n, "indexing is not part of the language; use .x, .y or .z on a point")
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            ops = {ast.Add: lambda x, y: x + y, ast.Sub: lambda x, y: x - y, ast.Mult: lambda x, y: x * y,
                   ast.Div: lambda x, y: x / y, ast.BitAnd: lambda x, y: x & y, ast.Pow: lambda x, y: x ** y}
            if type(n.op) not in ops: fail(n, "the operators are + - * / ** and & (pieces: + - &)")
            solid = (Piece, Profile)
            if isinstance(a, solid) != isinstance(b, solid):
                other = b if isinstance(a, solid) else a
                fail(n, "cannot mix a piece and " + ("a list; join pieces one by one: a + b + c" if isinstance(other, list) else
                                                     "text; draw it with extrude(text(...), 1) first" if isinstance(other, str) else
                                                     "a number (to repeat a piece, use row(), ring() or copies())"))
            if isinstance(a, solid) and type(n.op) not in (ast.Add, ast.Sub, ast.BitAnd):
                fail(n, "pieces join with + (union), - (subtract) or & (intersect)")
            try:
                return _vec_op(a, b, ops[type(n.op)])
            except ModelError as e:
                fail(n, f"{e}, in {ast.unparse(n)}")
            except ZeroDivisionError:
                fail(n, f"division by zero, in {ast.unparse(n)}")
            except Exception as e:
                if isinstance(a, str) != isinstance(b, str):
                    fail(n, f"text and a number do not join, in {ast.unparse(n)}; make it one text, or draw two text()s")
                if isinstance(a, (Point, list)) != isinstance(b, (Point, list)):
                    fail(n, f"a point and a number do not join, in {ast.unparse(n)}; read one number of the point with .x, .y or .z")
                if not isinstance(a, solid): fail(n, f"cannot work out {ast.unparse(n)}: {e}")
                join = {ast.Add: 'a join (+)', ast.Sub: 'a subtract (-)', ast.BitAnd: 'an intersect (&)'}
                fail(n, kernel_message(join.get(type(n.op), 'this join'), e))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            name = n.func.id
            if name in STATEMENTS: fail(n, f"{name}() is a statement; write it on its own line")
            if name in env and (name in FUNCS or name in MATH or name == 'use'):
                fail(n, f"'{name}' is your name (line {lines[name]}), so the built-in {name}() can't be "
                        f"used in this file; rename yours")
            kw = keywords(n, name)
            args = [ev(a) for a in n.args]
            if name == 'use':
                if len(args) != 1 or not isinstance(args[0], str):
                    fail(n, 'use() takes one file name and that model\'s parameters: use("./part.tiacad", size=5)')
                target = used_file(args[0], path)
                if not os.path.isfile(target) and args[0].startswith('std/'):
                    near = difflib.get_close_matches(args[0], _library(), 1)
                    fail(n, f"use(): the library has no {args[0]!r}" + (f"; did you mean {near[0]!r}?" if near else f"; it has {', '.join(_library())}"))
                if not os.path.isfile(target):
                    stem = os.path.splitext(os.path.basename(args[0]))[0]
                    known = [f for f in _library() if os.path.splitext(os.path.basename(f))[0] == stem]
                    fail(n, f"use(): no file {args[0]!r} next to this model (looked for {target})"
                            + (f"; the one that comes with TiaCAD is {known[0]!r}" if known else ""))
                unknown = [k for k in kw if k not in _parameters(target)]
                if unknown:
                    has = _parameters(target)
                    fail(n, f"use(): {args[0]} has no parameter {unknown[0]!r}; it has {', '.join(has) or 'none'}")
                sub_env, _ = run(target, kw)
                return Namespace(args[0], sub_env)
            fn = FUNCS.get(name) or MATH.get(name) or lookup(n, name, {**FUNCS, **MATH}, 'function')
            if name in FUNCS: check_kw(n, name, fn, kw)
            try:
                if name in FUNCS: _check_args(name, fn, args, kw)
                return fn(*args, **kw)
            except ModelError as e:
                fail(n, str(e))
            except TypeError as e:
                fail(n, f"{name}(): {e}")
            except Exception as e:
                fail(n, kernel_message(name, e))
        fail(n, not_in_language(n))

    def keywords(call, name):
        given = [k.arg for k in call.keywords]
        if None in given: fail(call, f"{name}(): ** is not part of the language")
        twice = [k for k in given if given.count(k) > 1]
        if twice: fail(call, f"{name}() is given {twice[0]}= twice")
        return {k.arg: ev(k.value) for k in call.keywords}

    if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) \
            and isinstance(tree.body[0].value.value, str):
        env['__description__'] = tree.body.pop(0).value.value      # first-line string: description
    for st in tree.body:
        call = st.value if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) else None
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            name = st.targets[0].id
            if name in env: fail(st, f"'{name}' is already defined (line {lines[name]})")
            if name in FIXED: fail(st, f"'{name}' is a fixed built-in name")
            deps[name] = sorted(n for n in _input_names(st.value) if isinstance(env.get(n), (Piece, Namespace)))
            value = ev(st.value)
            if name in overrides:
                if not isinstance(value, (int, float, str)):
                    fail(st, f"'{name}' is {'a piece' if isinstance(value, Piece) else type(value).__name__}, "
                             f"not a parameter (a number or text), so --set cannot replace it")
                value = overrides.pop(name)
            env[name] = value
            if isinstance(env[name], Relation): fail(st, f"{env[name].kind}() is a check; use it inside expect(...)")
            lines[name] = st.lineno
            nodes[name] = st.value
        elif call is not None and getattr(call.func, 'id', '') == 'export':
            opts = keywords(call, 'export')
            if not call.args: fail(st, "export() needs a piece: export(plate)")
            for a in call.args:
                piece = ev(a)
                if not isinstance(piece, Piece):
                    fail(st, f"export() takes pieces; {ast.unparse(a)} is not one"
                             + (" (write the name without quotes)" if isinstance(piece, str)
                                else " (it is a profile: extrude it first)" if isinstance(piece, Profile)
                         else f" (it is a model; name the piece in it: {ast.unparse(a)}.part)" if isinstance(piece, Namespace)
                         else f" (it is the number {piece:g})" if isinstance(piece, (int, float))
                         else " (write them without the [ ]: export(a, b))" if isinstance(piece, list) else ""))
                if not isinstance(a, ast.Name):
                    fail(st, f"export() takes piece names, so each exported piece has a name; write part = {ast.unparse(a)}, then export(part)")
                if any(a.id == name for name, _, _ in exports): fail(st, f"'{a.id}' is exported twice")
                exports.append((a.id, piece, opts))
                export_lines[a.id] = st.lineno
        elif call is not None and getattr(call.func, 'id', '') == 'expect':
            compared = next((a for a in call.args if isinstance(a, ast.Compare)), None)
            if compared is not None:
                fail(st, f"expect() takes labelled numbers, not {ast.unparse(compared)}; write expect(plate, top=6), or expect(clearance(a, b), min=1)")
            if len(call.args) != 1:
                fail(st, "expect() takes one piece or relation, then labelled checks: expect(plate, bbox=[80, 60, 6])")
            target = call.args[0]
            label = target.id if isinstance(target, ast.Name) else _check_label(target)
            checks.append((st.lineno, label, ev(target), keywords(call, 'expect')))
            check_reads[st.lineno] = sorted({n.id for k in call.keywords for n in ast.walk(k.value) if isinstance(n, ast.Name)
                                             and not isinstance(env.get(n.id), Piece) and n.id in env})
        else:
            fail(st, not_in_language(st.value if isinstance(st, ast.Expr) else st))
    if overrides:
        raise ModelError(f"{path}: no parameter named {sorted(overrides)} to override")
    env['__checks__'] = checks
    env['__deps__'] = deps
    env['__lines__'] = lines
    env['__export_lines__'] = export_lines
    env['__check_reads__'] = check_reads        # line -> parameters an expect() takes its numbers from
    env['__read__'] = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    env['__nodes__'] = nodes        # name -> its expression, for describe (language/describe.py)
    env['__eval__'] = ev            # evaluates an expression node against the finished names
    return env, exports
