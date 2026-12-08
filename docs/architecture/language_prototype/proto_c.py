"""Throwaway prototype: evaluate the candidate TiaCAD text language into CadQuery solids.

Only ast.parse is used from Python; nothing is exec'd. Proves the syntax can be checked
(unknown names and keywords, with line numbers) and compiles to the same geometry as the
YAML models. Pieces carry marks (named points that follow transforms), and expect() takes
relation checks (coaxial, clearance, no_overlap, flush). See ../TIACAD_LANGUAGE_SPEC.md for the
language this approximates.

    env -u PYTHONPATH .venv/bin/python docs/architecture/language_prototype/proto_c.py FILE.tcad ...
"""
import ast, difflib, math, os, re, sys
import cadquery as cq


class ModelError(Exception):
    pass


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
    """Edge selector; combine with & (both must hold)."""
    def __init__(self, expr): self.expr = expr
    def __and__(self, o): return Selector(f"({self.expr}) and ({_sel(o).expr})")
    def __rand__(self, o): return _sel(o) & self


class Axis:
    def __init__(self, name, sign=1): self.name, self.sign = name, sign
    def __pos__(self): return self
    def __neg__(self): return Axis(self.name, -self.sign)
    def vec(self): return cq.Vector(*[self.sign if a == self.name else 0 for a in 'XYZ'])
    def __and__(self, o): return _sel(self) & o
    def __repr__(self): return ('+' if self.sign > 0 else '-') + self.name


def _sel(s):
    if isinstance(s, Selector): return s
    if isinstance(s, Axis): return Selector(('>' if s.sign > 0 else '<') + s.name)
    raise ModelError(f"not an edge selector: {s!r}")


X, Y, Z = Axis('X'), Axis('Y'), Axis('Z')
ALL = Selector(None)


class Piece:
    """A solid plus its marks: named points that move, rotate and mirror with it.
    A join keeps the left operand's marks (the result is a changed `a`); copies() keeps none."""
    def __init__(self, shape, marks=None):
        if isinstance(shape, cq.Workplane):
            vals = shape.vals()
            shape = vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
        self.shape = shape
        self.marks = dict(marks or {})          # name -> cq.Vertex, transformed with the shape

    def bb(self): return self.shape.BoundingBox()
    def wp(self): return cq.Workplane().add(self.shape)
    def __add__(self, o): return Piece(self.wp().union(o.wp()), self.marks)
    def __sub__(self, o): return Piece(self.wp().cut(o.wp()), self.marks)
    def __and__(self, o): return Piece(self.wp().intersect(o.wp()), self.marks)
    def moved(self, v):
        t = Point(v).vec()
        return Piece(self.shape.translate(t), {k: m.translate(t) for k, m in self.marks.items()})
    def turned(self, c, axis, angle):
        return Piece(self.shape.rotate(c, c + axis, angle),
                     {k: m.rotate(c, c + axis, angle) for k, m in self.marks.items()})
    def mark(self, name):
        v = self.marks[name].Center()
        return Point((v.x, v.y, v.z))


BOUNDS = {'x0': 'xmin', 'x1': 'xmax', 'y0': 'ymin', 'y1': 'ymax', 'z0': 'zmin', 'z1': 'zmax',
          'w': 'xlen', 'l': 'ylen', 'h': 'zlen'}
PIECE_ATTRS = sorted(BOUNDS) + ['cx', 'cy', 'cz', 'center', 'min', 'max']


def bound(piece, name):
    b = piece.bb()
    if name in BOUNDS: return getattr(b, BOUNDS[name])
    if name in ('cx', 'cy', 'cz'): return getattr(b.center, name[1])
    if name == 'center': return Point((b.center.x, b.center.y, b.center.z))
    if name == 'min': return Point((b.xmin, b.ymin, b.zmin))
    if name == 'max': return Point((b.xmax, b.ymax, b.zmax))
    if name in piece.marks: return piece.mark(name)
    raise KeyError(name)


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
    raise ModelError(f"unknown plane {name!r}; use XY, XZ, YZ or face(piece, side)")


def face(piece, side):
    """The bounding-box face of `piece` on `side` (+Z, -Y, ...), as a sketch plane centred on it.
    Sketch x reads left to right seen from outside; sketch y is up (+Z), or +Y on top/bottom faces."""
    b = piece.bb(); n = side.vec()
    c = cq.Vector(b.center.x, b.center.y, b.center.z)
    half = cq.Vector(b.xlen / 2 * n.x, b.ylen / 2 * n.y, b.zlen / 2 * n.z)
    up = cq.Vector(0, 1, 0) if side.name == 'Z' else cq.Vector(0, 0, 1)
    return Frame((c + half).toTuple(), up.cross(n).toTuple(), n.toTuple(), n.toTuple())


def _frame(plane, at):
    return plane if isinstance(plane, Frame) else named_frame(plane, at)


class Profile:
    """A 2D region on a frame. Profiles join with + and - like pieces."""
    def __init__(self, frame, make=None, text=None):
        self.frame, self.make, self.text = frame, make, text

    def face(self):
        if self.text: raise ModelError("text can only be extruded")
        return self.make()

    def _join(self, o, op):
        a, b = self, o
        def make():
            r = getattr(a.face(), op)(b.face())
            faces = r.Faces()
            if len(faces) != 1: raise ModelError("a profile join must leave one region")
            return faces[0]
        return Profile(self.frame, make)

    def __add__(self, o): return self._join(o, 'fuse')
    def __sub__(self, o): return self._join(o, 'cut')


def _face_from_points(frame, pts):
    return cq.Face.makeFromWires(cq.Wire.makePolygon([frame.world(p) for p in pts], close=True))


# ---- the function table (keyword names are checked against these signatures) ---------------

def box(min=None, max=None, size=None, center=(0, 0, 0)):
    if size is not None:
        if not isinstance(size, (list, tuple)): size = [size] * 3
        min = Point(center) - Point(size) / 2; max = Point(center) + Point(size) / 2
    lo, hi = Point(min), Point(max)
    d = hi - lo
    if d.x <= 0 or d.y <= 0 or d.z <= 0:
        raise ModelError(f"box min {list(lo)} must be below max {list(hi)} on every axis")
    return Piece(cq.Solid.makeBox(d.x, d.y, d.z, lo.vec()))


def cylinder(length, d=None, r=None, axis=Z, center=None, base=None):
    r = r if r is not None else d / 2
    ax = axis.vec()
    start = Point(base).vec() if base is not None else Point(center or (0, 0, 0)).vec() - ax * (length / 2)
    return Piece(cq.Solid.makeCylinder(r, length, start, ax), _axis_marks(start, start + ax * length))


def _axis_marks(start, end):
    """Cylinders and cones are marked at the centres of both end faces: `base` and `top`."""
    return {'base': cq.Vertex.makeVertex(*start.toTuple()), 'top': cq.Vertex.makeVertex(*end.toTuple())}


def mark(piece, **points):
    """Name points on a piece. They follow it through move, place, rotate, mirror and features."""
    for k in points:
        if k in BOUNDS or k in ('cx', 'cy', 'cz', 'center', 'min', 'max'):
            raise ModelError(f"'{k}' is a bound name; pick another mark name")
        if k in piece.marks: raise ModelError(f"the piece already has a mark '{k}'")
    new = {k: cq.Vertex.makeVertex(*Point(v)) for k, v in points.items()}
    return Piece(piece.shape, {**piece.marks, **new})


def cone(length, d1=None, d2=None, r1=None, r2=None, axis=Z, base=None, center=None):
    """d2=0 (or r2=0) gives a point. Marked base and top like a cylinder."""
    r1 = r1 if r1 is not None else d1 / 2
    r2 = r2 if r2 is not None else d2 / 2
    ax = axis.vec()
    start = Point(base).vec() if base is not None else Point(center or (0, 0, 0)).vec() - ax * (length / 2)
    return Piece(cq.Solid.makeCone(r1, r2, length, start, ax), _axis_marks(start, start + ax * length))


def torus(major, minor, center=(0, 0, 0)):
    """A ring lying in XY: `major` is the radius to the tube's centre, `minor` the tube's radius."""
    if minor >= major: raise ModelError(f"torus minor {minor} must be smaller than major {major}")
    return Piece(cq.Solid.makeTorus(major, minor, Point(center).vec(), cq.Vector(0, 0, 1)))


def sphere(d=None, r=None, center=(0, 0, 0)):
    r = r if r is not None else d / 2
    return Piece(cq.Solid.makeSphere(r, Point(center).vec(), angleDegrees1=-90))


def copies(piece, count=None, step=None, around=None, center=(0, 0, 0), at=None):
    if at is not None:
        shapes = [piece.moved(v) for v in at]
    elif step is not None:
        shapes = [piece.moved(Point(step) * i) for i in range(int(count))]
    else:
        c = Point(center).vec()
        shapes = [Piece(piece.shape.rotate(c, c + around.vec(), 360.0 * i / count)) for i in range(int(count))]
    out = shapes[0]
    for s in shapes[1:]:
        out = out + s
    return Piece(out.shape)          # each copy would carry the same mark names, so keep none


def mirror(piece, x=None, y=None, z=None):
    [(plane, at)] = [(p, v) for p, v in (('YZ', x), ('XZ', y), ('XY', z)) if v is not None]
    base = [0, 0, 0]; base['YZ XZ XY'.split().index(plane)] = at
    return Piece(piece.wp().mirror(plane, tuple(base)),
                 {k: m.mirror(plane, tuple(base)) for k, m in piece.marks.items()})


def move(piece, x=0, y=0, z=0, by=None):
    return piece.moved(by if by is not None else (x, y, z))


def place(piece, point=None, to=None, x0=None, x1=None, cx=None, y0=None, y1=None, cy=None, z0=None, z1=None, cz=None):
    """Move a piece so the named bounds land on the given values (at most one per axis),
    or so `point` (usually one of its marks) lands on `to`."""
    if (point is None) != (to is None): raise ModelError("place(): give a point and to= together")
    if point is not None:
        if any(v is not None for v in (x0, x1, cx, y0, y1, cy, z0, z1, cz)):
            raise ModelError("place(): use either point/to or bounds, not both")
        return piece.moved(Point(to) - Point(point))
    shift = []
    for axis, opts in (('x', (('x0', x0), ('x1', x1), ('cx', cx))), ('y', (('y0', y0), ('y1', y1), ('cy', cy))),
                       ('z', (('z0', z0), ('z1', z1), ('cz', cz)))):
        given = [(k, v) for k, v in opts if v is not None]
        if len(given) > 1:
            raise ModelError(f"place(): give one of {[k for k, _ in opts]} for {axis}, not {[k for k, _ in given]}")
        shift.append(given[0][1] - bound(piece, given[0][0]) if given else 0)
    return piece.moved(shift)


def rotate(piece, x=None, y=None, z=None, about=None):
    [(axis, angle)] = [(a, v) for a, v in ((X, x), (Y, y), (Z, z)) if v is not None]
    c = Point(about if about is not None else bound(piece, 'center')).vec()
    return piece.turned(c, axis.vec(), angle)


def _edges(piece, edges):
    sel = _sel(edges).expr
    wp = piece.wp().edges(sel) if sel else piece.wp().edges()
    if not wp.vals(): raise ModelError(f"no edges match {sel}")
    return wp


def shell(piece, t, open=()):
    """Hollow to wall t, inward from the outside, leaving the listed sides open (+Z, -Y, ...)."""
    if open:
        sel = " or ".join(_sel(a).expr for a in open)
        result = piece.wp().faces(sel).shell(-t)
    else:
        result = piece.wp().shell(-t)
    return Piece(result, piece.marks)


def offset(piece, d):
    """Grow every surface by d (negative shrinks); convex edges round off, as a true offset does."""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffsetShape
    from OCP.BRepOffset import BRepOffset_Skin
    from OCP.GeomAbs import GeomAbs_Arc
    mk = BRepOffsetAPI_MakeOffsetShape()
    mk.PerformByJoin(piece.shape.wrapped, d, 1e-4, BRepOffset_Skin, False, False, GeomAbs_Arc)
    if not mk.IsDone(): raise ModelError(f"offset by {d} failed")
    out = cq.Shape.cast(mk.Shape())
    if not isinstance(out, cq.Solid):
        solids = out.Solids() if hasattr(out, 'Solids') else []
        out = solids[0] if len(solids) == 1 else cq.Solid.makeSolid(cq.Shell(mk.Shape()))
    return Piece(out, piece.marks)


def fillet(piece, r, edges=ALL): return Piece(_edges(piece, edges).fillet(r), piece.marks)
def chamfer(piece, d, edges=ALL): return Piece(_edges(piece, edges).chamfer(d), piece.marks)


# ---- relations: only inside expect(...) ------------------------------------------------------

class Relation:
    def __init__(self, kind, measure): self.kind, self.measure = kind, measure


def _axis(piece, fn):
    if 'base' not in piece.marks or 'top' not in piece.marks:
        raise ModelError(f"{fn}() needs pieces with an axis (marks 'base' and 'top'), such as cylinders")
    return piece.mark('base').vec(), (piece.mark('top') - piece.mark('base')).vec().normalized()


def coaxial(a, b):
    """Measures how far b's axis is from a's: 0 when the axes are the same line."""
    def m():
        pa, da = _axis(a, 'coaxial'); pb, db = _axis(b, 'coaxial')
        off = (pb - pa) - da * (pb - pa).dot(da)
        return max(off.Length, da.cross(db).Length)
    return Relation('coaxial', m)


def clearance(a, b):
    """The smallest distance between the two solids."""
    return Relation('clearance', lambda: a.shape.distance(b.shape))


def no_overlap(a, b):
    """The volume the two solids share."""
    return Relation('no_overlap', lambda: a.shape.intersect(b.shape).Volume())


def flush(f, g, gap=0):
    """Two faces face each other `gap` apart: gives how far they are from that."""
    def m():
        if f.out.dot(g.out) > -0.999: return float('inf')     # not facing each other
        dist = (g.plane.origin - f.plane.origin).dot(f.out)
        return abs(dist - gap)
    return Relation('flush', m)
def parallel(axis): return Selector('|' + axis.name)


def polygon(plane, *points, at=0):
    f = _frame(plane, at)
    return Profile(f, lambda: _face_from_points(f, points))


def rect(plane, min=None, max=None, center=None, size=None, at=0):
    f = _frame(plane, at)
    if center is not None:
        min = [center[0] - size[0] / 2, center[1] - size[1] / 2]
        max = [center[0] + size[0] / 2, center[1] + size[1] / 2]
    pts = [(min[0], min[1]), (max[0], min[1]), (max[0], max[1]), (min[0], max[1])]
    return Profile(f, lambda: _face_from_points(f, pts))


def circle(plane, d=None, r=None, center=(0, 0), at=0):
    f = _frame(plane, at); r = r if r is not None else d / 2
    return Profile(f, lambda: cq.Face.makeFromWires(cq.Wire.makeCircle(r, f.world(center), f.plane.zDir)))


def ellipse(plane, rx, ry, center=(0, 0), rotation=0, at=0):
    f = _frame(plane, at)
    return Profile(f, lambda: cq.Face.makeFromWires(cq.Wire.makeEllipse(
        rx, ry, f.world(center), f.plane.zDir, f.plane.xDir, rotation_angle=rotation)))


def ngon(plane, sides, d, center=(0, 0), at=0):
    """Regular polygon, `d` across corners, first corner on the profile's +x side."""
    if sides < 3: raise ModelError("ngon needs at least 3 sides")
    pts = [(center[0] + d / 2 * math.cos(2 * math.pi * i / sides),
            center[1] + d / 2 * math.sin(2 * math.pi * i / sides)) for i in range(int(sides))]
    return polygon(plane, *pts, at=at)


def slot(plane, start, end, d, at=0):
    """A stadium: half-circles of diameter d at start and end, joined by straight sides."""
    f = _frame(plane, at)
    (x0, y0), (x1, y1) = start, end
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


def line(to): return Segment('line', to)
def arc(through, to): return Segment('arc', through, to)


def path(plane, start, *segments, at=0):
    """A closed profile of lines and arcs from `start`; it closes back to start with a line."""
    f = _frame(plane, at)
    for sg in segments:
        if not isinstance(sg, Segment): raise ModelError("path() takes line(to) and arc(through, to) after start")
    def make():
        edges, here = [], start
        for sg in segments:
            if sg.kind == 'line':
                edges.append(cq.Edge.makeLine(f.world(here), f.world(sg.pts[0]))); here = sg.pts[0]
            else:
                edges.append(cq.Edge.makeThreePointArc(f.world(here), f.world(sg.pts[0]), f.world(sg.pts[1])))
                here = sg.pts[1]
        if tuple(here) != tuple(start): edges.append(cq.Edge.makeLine(f.world(here), f.world(start)))
        return cq.Face.makeFromWires(cq.Wire.assembleEdges(edges))
    return Profile(f, make)


def text(plane, s, size, center=(0, 0), at=0, font="Liberation Sans", style="regular"):
    return Profile(_frame(plane, at), text=dict(s=str(s), size=size, center=center, font=font, style=style))


def extrude(profile, length, taper=0):
    """Positive length grows along the frame's `out` direction; negative grows the other way."""
    f = profile.frame
    if profile.text:
        t = profile.text
        sign = 1 if f.out.dot(f.plane.zDir) > 0 else -1
        wp = cq.Workplane(f.plane).center(*t['center'])
        return Piece(wp.text(t['s'], t['size'], sign * length, font=t['font'], kind=t['style'],
                             halign='center', valign='center', combine=False))
    return Piece(cq.Solid.extrudeLinear(profile.face(), f.out * length, taper=taper))


def revolve(profile, axis=Z, angle=360, about=(0, 0, 0)):
    o = Point(about).vec()
    return Piece(cq.Solid.revolve(profile.face(), angle, o, o + axis.vec()))


def sweep(profile, path):
    w = cq.Wire.makePolygon([Point(p).vec() for p in path])
    f = profile.face()
    return Piece(cq.Solid.sweep(f.outerWire(), f.innerWires(), w, makeSolid=True, transitionMode='right'))


def loft(*profiles, ruled=False):
    return Piece(cq.Solid.makeLoft([p.face().outerWire() for p in profiles], ruled))


def hull(*pieces):
    """Convex hull of the pieces' tessellated vertices."""
    import numpy as np
    from scipy.spatial import ConvexHull
    pts = np.array([v.toTuple() for p in pieces for v in p.shape.tessellate(0.01)[0]])
    h = ConvexHull(pts)
    faces = [cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*pts[i]) for i in s], close=True))
             for s in h.simplices]
    return Piece(cq.Solid.makeSolid(cq.Shell.makeShell(faces)).fix())


FUNCS = {f.__name__: f for f in (box, cylinder, sphere, copies, mirror, move, place, rotate, fillet, chamfer,
                                 parallel, polygon, rect, circle, text, extrude, revolve, sweep, loft, hull, face,
                                 mark, coaxial, clearance, no_overlap, flush, cone, torus, ellipse, ngon,
                                 slot, line, arc, path, shell, offset)}
RELATIONS = ('coaxial', 'clearance', 'no_overlap', 'flush')
MATH = {'tan': lambda a: math.tan(math.radians(a)), 'sin': lambda a: math.sin(math.radians(a)),
        'cos': lambda a: math.cos(math.radians(a)), 'atan': lambda v: math.degrees(math.atan(v)),
        'sqrt': math.sqrt, 'min': min, 'max': max, 'abs': abs, 'round': round,
        'point': lambda x, y, z: Point((x, y, z))}
UNITS = {'mm': 1.0, 'cm': 10.0, 'in': 25.4, 'ft': 304.8}
CONST = {'True': True, 'False': False, 'XY': 'XY', 'YZ': 'YZ', 'XZ': 'XZ', 'X': X, 'Y': Y, 'Z': Z, 'pi': math.pi,
         'all': ALL, 'circles': Selector('%CIRCLE'), **{f'_unit_{u}': v for u, v in UNITS.items()}}
UNIT_RE = re.compile(r'(?<![\w.])(\d+(?:\.\d+)?)(mm|cm|in|ft)\b')
STATEMENTS = ('export', 'expect')


def signature(fn):
    code = fn.__code__
    return code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]


def _vec_op(a, b, op):
    """Lists of three numbers are points: + and - work elementwise, * and / by a number."""
    if isinstance(a, list) and len(a) == 3: a = Point(a)
    if isinstance(b, list) and len(b) == 3: b = Point(b)
    return op(a, b)


def run(path, overrides=None):
    overrides = dict(overrides or {})
    src = UNIT_RE.sub(r'(\1*_unit_\2)', open(path).read())   # 2.91in -> (2.91*_unit_in)
    try:
        tree = ast.parse(src, path)
    except SyntaxError as e:
        raise ModelError(f"{path}:{e.lineno}: not valid TiaCAD syntax: {e.msg}")
    env, lines, exports, checks = {}, {}, [], []

    def fail(node, msg):
        raise ModelError(f"{path}:{node.lineno}: {msg}")

    def lookup(n, name, table, what):
        if name in table: return table[name]
        near = difflib.get_close_matches(name, [k for k in table if not k.startswith('_')], 1)
        fail(n, f"unknown {what} '{name}'" + (f"; did you mean '{near[0]}'?" if near else ""))

    def check_kw(n, name, fn, kw):
        if fn.__code__.co_flags & 0x08: return        # **names: mark() takes any mark name
        for k in kw:
            if k not in signature(fn):
                near = difflib.get_close_matches(k, signature(fn), 1)
                fail(n, f"{name}() has no '{k}'" + (f"; did you mean '{near[0]}'?" if near else ""))

    def ev(n):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.List): return [ev(e) for e in n.elts]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            if isinstance(v, list): v = Point(v)
            return -v if isinstance(n.op, ast.USub) else +v
        if isinstance(n, ast.Name):
            return env[n.id] if n.id in env else lookup(n, n.id, {**env, **CONST}, 'name')
        if isinstance(n, ast.Attribute):
            obj = ev(n.value)
            if isinstance(obj, Namespace): return lookup(n, n.attr, obj.env, f"name in {obj.path}")
            if isinstance(obj, Piece):
                try: return bound(obj, n.attr)
                except KeyError: fail(n, f"a piece has no '.{n.attr}'; use one of {PIECE_ATTRS}")
            if isinstance(obj, (Point, list)) and n.attr in ('x', 'y', 'z'): return getattr(Point(obj), n.attr)
            fail(n, f"'.{n.attr}' needs a piece, a point or a use() namespace")
        if isinstance(n, ast.Subscript):
            fail(n, "indexing is not part of the language; use .x, .y or .z on a point")
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            ops = {ast.Add: lambda x, y: x + y, ast.Sub: lambda x, y: x - y, ast.Mult: lambda x, y: x * y,
                   ast.Div: lambda x, y: x / y, ast.BitAnd: lambda x, y: x & y, ast.Pow: lambda x, y: x ** y}
            if type(n.op) not in ops: fail(n, "operator not allowed")
            solid = (Piece, Profile)
            if isinstance(a, solid) != isinstance(b, solid): fail(n, "cannot mix a piece and a number")
            if isinstance(a, solid) and type(n.op) not in (ast.Add, ast.Sub, ast.BitAnd):
                fail(n, "pieces join with + (union), - (subtract) or & (intersect)")
            try:
                return _vec_op(a, b, ops[type(n.op)])
            except ModelError as e:
                fail(n, str(e))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            name = n.func.id
            if name in STATEMENTS: fail(n, f"{name}() is a statement; write it on its own line")
            kw = {k.arg: ev(k.value) for k in n.keywords}
            args = [ev(a) for a in n.args]
            if name == 'use':
                sub_env, _ = run(os.path.join(os.path.dirname(path), args[0]), kw)
                return Namespace(args[0], sub_env)
            fn = FUNCS.get(name) or MATH.get(name) or lookup(n, name, {**FUNCS, **MATH}, 'function')
            if name in FUNCS: check_kw(n, name, fn, kw)
            try:
                return fn(*args, **kw)
            except ModelError as e:
                fail(n, str(e))
            except TypeError as e:
                fail(n, f"{name}(): {e}")
        fail(n, f"{type(n).__name__} is not part of the language")

    if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) \
            and isinstance(tree.body[0].value.value, str):
        env['__description__'] = tree.body.pop(0).value.value      # first-line string: description
    for st in tree.body:
        call = st.value if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) else None
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            name = st.targets[0].id
            if name in env: fail(st, f"'{name}' is already defined (line {lines[name]})")
            if name in CONST or name in FUNCS: fail(st, f"'{name}' is a built-in name")
            env[name] = overrides.pop(name) if name in overrides else ev(st.value)
            if isinstance(env[name], Relation): fail(st, f"{env[name].kind}() is a check; use it inside expect(...)")
            lines[name] = st.lineno
        elif call is not None and getattr(call.func, 'id', '') == 'export':
            opts = {k.arg: ev(k.value) for k in call.keywords}
            exports.extend((a.id if isinstance(a, ast.Name) else '?', ev(a), opts) for a in call.args)
        elif call is not None and getattr(call.func, 'id', '') == 'expect':
            target = call.args[0]
            label = target.id if isinstance(target, ast.Name) else ast.unparse(target)
            checks.append((st.lineno, label, ev(target), {k.arg: ev(k.value) for k in call.keywords}))
        else:
            fail(st, f"{type(st).__name__} is not part of the language")
    if overrides:
        raise ModelError(f"{path}: no parameter named {sorted(overrides)} to override")
    env['__checks__'] = checks
    return env, exports


def report(path):
    env, exports = run(path)
    for name, p, opts in exports:
        bb = p.bb()
        extra = f"  {opts}" if opts else ""
        print(f"  {name}: volume {p.shape.Volume():.3f}  bbox [{bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f}]"
              f"  z {bb.zmin:.2f}..{bb.zmax:.2f}  solids {len(p.shape.Solids())}  valid {p.shape.isValid()}{extra}")
    for line, name, p, want in env['__checks__']:
        problems = []
        if isinstance(p, Relation):
            got = p.measure()
            if p.kind == 'clearance':
                if 'min' not in want and 'max' not in want: problems.append("clearance needs min= and/or max=")
                tol = want.get('tol', 0.01)
                if 'min' in want and got < want['min'] - tol: problems.append(f"clearance {got:.3f} < min {want['min']}")
                if 'max' in want and got > want['max'] + tol: problems.append(f"clearance {got:.3f} > max {want['max']}")
            else:
                tol = want.get('tol', 0.5 if p.kind == 'no_overlap' else 0.01)
                if got > tol: problems.append(f"{p.kind} off by {got:.3f}")
            print(f"  expect line {line} ({name}): " + ("PASS" if not problems else "FAIL " + "; ".join(problems)))
            continue
        if 'volume' in want and abs(p.shape.Volume() - want['volume']) > 0.0001 * max(1, want['volume']):
            problems.append(f"volume {p.shape.Volume():.3f} != {want['volume']}")
        if 'bbox' in want:
            bb = p.bb(); got = [bb.xlen, bb.ylen, bb.zlen]
            if any(abs(g - w) > 0.01 for g, w in zip(got, want['bbox'])):
                problems.append(f"bbox {[round(g, 2) for g in got]} != {want['bbox']}")
        if 'solids' in want and len(p.shape.Solids()) != want['solids']:
            problems.append(f"solids {len(p.shape.Solids())} != {want['solids']}")
        print(f"  expect line {line} ({name}): " + ("PASS" if not problems else "FAIL " + "; ".join(problems)))
    if len(exports) > 1:   # an assembly: every piece should touch another, and none should overlap
        allowed = {frozenset(pair) for _, _, o in exports for pair in o.get('may_overlap', [])}
        for i, (na, a, _) in enumerate(exports):
            gaps = [a.shape.distance(b.shape) for j, (_, b, _) in enumerate(exports) if j != i]
            if min(gaps) > 1e-6:
                print(f"  assembly: '{na}' touches nothing (nearest piece {min(gaps):.2f} mm away)")
            for nb, b, _ in exports[i + 1:]:
                overlap = a.shape.intersect(b.shape).Volume()
                if overlap > 1e-3 and frozenset((na, nb)) not in allowed:
                    print(f"  assembly: '{na}' and '{nb}' overlap by {overlap:.1f} mm3")


if __name__ == '__main__':
    for path in sys.argv[1:]:
        print(path)
        try:
            report(path)
        except ModelError as e:
            print(f"  ERROR {e}")
