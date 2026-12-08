"""TiaCAD language, version 2 vocabulary: a prototype layered on tiacad_core/language/evaluator.py.

Geometry, profiles, relations and the statement grammar are the evaluator's; this file changes only
the vocabulary, to test whether it reads better and is harder to get wrong
(docs/architecture/TIACAD_LANGUAGE_V2.md). Nothing in a model is executed.

    env -u PYTHONPATH .venv/bin/python docs/architecture/language_prototype/v2/proto_v2.py [model.tiacad ...]
    env -u PYTHONPATH .venv/bin/python docs/architecture/language_prototype/v2/proto_v2.py --negative

With no arguments it builds every *.tiacad here and checks each file's expect(...) contracts.
--negative runs negative/*.tiacad, each of which must fail with a message naming the fix.
"""
import ast, difflib, glob, math, os, sys

import cadquery as cq

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..')))
from tiacad_core.language import evaluator as E                      # noqa: E402
from tiacad_core.language.evaluator import (ModelError, Point, Piece, Profile, Frame, Selector,  # noqa: E402
                                            Namespace, Relation)


# ---- directions: six side words, one meaning each, used as sides, directions and edge selectors ----

class Dir(E.Axis):
    def __init__(self, word, name, sign):
        super().__init__(name, sign); self.word = word
    def __repr__(self): return self.word
    def __pos__(self): return self
    def __neg__(self): return OPPOSITE[self.word]


top, bottom = Dir('top', 'Z', 1), Dir('bottom', 'Z', -1)
right, left = Dir('right', 'X', 1), Dir('left', 'X', -1)
back, front = Dir('back', 'Y', 1), Dir('front', 'Y', -1)          # front faces the viewer: -Y
DIRS = {d.word: d for d in (top, bottom, left, right, front, back)}
OPPOSITE = {'top': bottom, 'bottom': top, 'left': right, 'right': left, 'front': back, 'back': front}
THROUGH = object()

# Per axis: (low side, high side, size, centre), in the words used to read, place and build.
AXES = {'X': ('left', 'right', 'width', 'cx'), 'Y': ('front', 'back', 'depth', 'cy'),
        'Z': ('bottom', 'top', 'height', 'cz')}
BB = {'left': 'xmin', 'right': 'xmax', 'front': 'ymin', 'back': 'ymax', 'bottom': 'zmin', 'top': 'zmax',
      'width': 'xlen', 'depth': 'ylen', 'height': 'zlen'}
PIECE_ATTRS = list(BB) + ['cx', 'cy', 'cz', 'center']
RESERVED_MARKS = set(PIECE_ATTRS) | {'on'}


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
    if hi - lo <= 0:
        raise ModelError(f"{lo_k} {lo:g} must be below {hi_k} {hi:g}")
    return lo, hi


# ---- primitives ---------------------------------------------------------------------------------

def box(width=None, depth=None, height=None, left=None, right=None, front=None, back=None,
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
    sides = {}
    for o in open:
        _dir(o, 'open')
        sides[o.word] = 0
    if floor is not None and 'bottom' in sides: raise ModelError("inset(): bottom is open, so it has no floor")
    if roof is not None and 'top' in sides: raise ModelError("inset(): top is open, so it has no roof")
    t = {k: wall for k in DIRS}
    if floor is not None: t['bottom'] = floor
    if roof is not None: t['top'] = roof
    t.update(sides)
    b = piece.bb()
    return box(left=b.xmin + t['left'], right=b.xmax - t['right'], front=b.ymin + t['front'],
               back=b.ymax - t['back'], bottom=b.zmin + t['bottom'], top=b.zmax - t['top'])


def _start(length, along, start, center):
    if start is not None and center is not None: raise ModelError("give start= or center=, not both")
    if start is not None: return Point(start).vec()
    return Point(center or (0, 0, 0)).vec() - along.vec() * (length / 2)


def _ends(s, e): return {'start': cq.Vertex.makeVertex(*s.toTuple()), 'end': cq.Vertex.makeVertex(*e.toTuple())}


def cylinder(length, d=None, r=None, along=top, start=None, center=None):
    """Grows from `start` toward `along` (a side word). Marked `start` and `end`, the axis ends."""
    _dir(along, 'along')
    r = r if r is not None else d / 2
    s = _start(length, along, start, center); v = along.vec()
    return Piece(cq.Solid.makeCylinder(r, length, s, v), _ends(s, s + v * length))


def cone(length, d1=None, d2=None, r1=None, r2=None, along=top, start=None, center=None):
    _dir(along, 'along')
    r1 = r1 if r1 is not None else d1 / 2; r2 = r2 if r2 is not None else d2 / 2
    s = _start(length, along, start, center); v = along.vec()
    return Piece(cq.Solid.makeCone(r1, r2, length, s, v), _ends(s, s + v * length))


def mark(piece, **points):
    for k in points:
        if k in RESERVED_MARKS or k in DIRS:
            raise ModelError(f"'{k}' is a side or bound word, so it cannot be a mark name")
        if k in piece.marks: raise ModelError(f"the piece already has a mark '{k}'")
    out = Piece(piece.shape, piece.marks)
    out.marks.update({k: cq.Vertex.makeVertex(*Point(p)) for k, p in points.items()})
    return out


def _dir(d, kw, allowed=None):
    if not isinstance(d, Dir):
        raise ModelError(f"{kw}= needs a side word (top, bottom, left, right, front, back), got {_what(d)}")
    if allowed and d.word not in allowed:
        raise ModelError(f"{kw}= takes one of {allowed}, not {d.word}")
    return d


def _what(v):
    if isinstance(v, Piece): return "a piece (does a piece in this file use that name?)"
    return repr(v)


# ---- placement ----------------------------------------------------------------------------------

def place(piece, on=None, **where):
    """Move a piece so its named sides, centres or one mark land where given.
    place(p, bottom=base.top) · place(p, on=base) (bottom on top, centred) · place(p, foot=bin.slot1)"""
    marks = [k for k in where if k in piece.marks]
    bad = [k for k in where if k not in BB and k not in ('cx', 'cy', 'cz') and k not in piece.marks]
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
    return piece.moved(Point(tuple(_dir(toward, 'toward').vec().toTuple())) * by)


def _turn(piece, axis_vec, by, about):
    c = Point(about if about is not None else bound(piece, 'center')).vec()
    return piece.turned(c, axis_vec, by)


def tilt(piece, toward, by, about=None):
    """Lean the piece's top toward a side (front, back, left, right) by `by` degrees.
    tilt(p, toward=back, by=90) lays it on its back."""
    d = _dir(toward, 'toward', ['front', 'back', 'left', 'right'])
    return _turn(piece, top.vec().cross(d.vec()), by, about)


def turn(piece, toward, by, about=None):
    """Spin the piece about the vertical so its front turns toward left or right by `by` degrees."""
    d = _dir(toward, 'toward', ['left', 'right'])
    return _turn(piece, front.vec().cross(d.vec()), by, about)


def row(piece, count, spacing, toward=right):
    """`count` copies, each `spacing` further toward a side word."""
    step = Point(tuple(_dir(toward, 'toward').vec().toTuple())) * spacing
    return E.copies(piece, count=count, step=step)


def ring(piece, count, center=(0, 0, 0), axis=None):
    """`count` copies spaced evenly around a vertical axis through `center`."""
    return E.copies(piece, count=count, around=E.Z if axis is None else axis, center=center)


def copies(piece, offsets):
    """One copy of the piece moved by each offset point."""
    return E.copies(piece, at=offsets)


# ---- features: they return pieces, so + and - stay the only joins ---------------------------------

def _side(s, fn):
    """A side used as a surface must be a real flat face of the piece, not just its bounding box:
    on a tilted piece `top` is the box's top, and a feature there would be silently misplaced."""
    if not isinstance(s, Side):
        raise ModelError(f"{fn}() needs a side of a piece, such as plate.top; got {_what(s)}")
    n = s.dir.vec(); axis = 'XYZ'.index(s.dir.name)
    for f in s.piece.shape.Faces():
        if f.geomType() == 'PLANE' and f.normalAt().dot(n) > 0.9999 \
                and abs(f.Center().toTuple()[axis] - float(s)) < 1e-6:
            return s
    raise ModelError(f"{fn}(): this piece has no flat face on its {s.dir.word} side (is it tilted or "
                     f"rounded there?); make the feature before tilting, or place it with a mark")


def drill(side, d, at=None, depth=THROUGH):
    """A round cutter going into `side` (plate.top), at one world point or a list of points. The side
    sets the coordinate along its own axis; depth is a length or `through` (the whole piece)."""
    s = _side(side, 'drill'); n = s.dir; inward = -n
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


# ---- profiles: a side of a piece is a plane, and positions on it are world coordinates ------------

def _side_frame(s, origin=None):
    _side(s, 'a profile on a side')
    f = E.face(s.piece, E.Axis(s.dir.name, s.dir.sign))
    axis = 'XYZ'.index(s.dir.name)
    if origin is not None:
        if len(origin) != 3: raise ModelError(f"a position on a side is a point [x, y, z]; got {list(origin)}")
        if abs(float(origin[axis]) - float(s)) > 1e-6:
            raise ModelError(f"the point {[round(float(v), 4) for v in origin]} is not on this {s.dir.word} side "
                             f"({s.dir.name.lower()} = {float(s):g}); use the side itself as the "
                             f"{s.dir.name.lower()} coordinate (piece.{s.dir.word})")
    o = f.plane.origin if origin is None else cq.Vector(*origin)
    lvl = list(o.toTuple()); lvl[axis] = float(s)
    return Frame(tuple(lvl), f.plane.xDir.toTuple(), f.plane.zDir.toTuple(), f.out.toTuple())


def rect(plane, width=None, depth=None, height=None, left=None, right=None, front=None, back=None,
         bottom=None, top=None, cx=None, cy=None, cz=None, at=0):
    """A rectangle by the same side words as box(), for the two axes in its plane (world values)."""
    g = dict(width=width, depth=depth, height=height, left=left, right=right, front=front, back=back,
             bottom=bottom, top=top, cx=cx, cy=cy, cz=cz)
    if isinstance(plane, Side): normal, level, frame = plane.dir.name, float(plane), _side_frame(plane)
    else:
        normal = {'XY': 'Z', 'YZ': 'X', 'XZ': 'Y'}[plane]; level = at; frame = E.named_frame(plane, at)
    used = [k for k in AXES[normal] if g[k] is not None]
    if used: raise ModelError(f"rect(): {used[0]} is across the plane; a rectangle on it has no {used[0]}")
    ext = {a: _axis_extent(a, g) for a in 'XYZ' if a != normal}
    corners = []
    for i, j in ((0, 0), (1, 0), (1, 1), (0, 1)):
        p = {}; a, b = [a for a in 'XYZ' if a != normal]
        p[a] = ext[a][i]; p[b] = ext[b][j]; p[normal] = level
        corners.append(cq.Vector(p['X'], p['Y'], p['Z']))
    return Profile(frame, lambda: cq.Face.makeFromWires(cq.Wire.makePolygon(corners, close=True)))


def circle(plane, d=None, r=None, center=None, at=0):
    """On a side: center is a world point on that side (default the face centre). On XY/YZ/XZ: 2D."""
    if not isinstance(plane, Side): return E.circle(plane, d=d, r=r, center=center or (0, 0), at=at)
    f = _side_frame(plane, center); r = r if r is not None else d / 2
    return Profile(f, lambda: cq.Face.makeFromWires(cq.Wire.makeCircle(r, f.plane.origin, f.plane.zDir)))


def text(plane, s, size, center=None, at=0, font="Liberation Sans", style="regular"):
    """On a side: reads left to right seen from outside; center is a world point on that side
    (default the face centre). On XY/YZ/XZ: a 2D point, as in version 1."""
    if not isinstance(plane, Side): return E.text(plane, s, size, center=center or (0, 0), at=at, font=font, style=style)
    return Profile(_side_frame(plane, center), text=dict(s=str(s), size=size, center=(0, 0), font=font, style=style))


def shell(piece, t, open=()):
    for o in open: _dir(o, 'open')
    return E.shell(piece, t, open)


def _sel(s):
    if isinstance(s, (Selector, E.Axis)): return s
    raise ModelError(f"edges= needs an edge selector (top, vertical, circles, all, ...), got {_what(s)}")


def fillet(piece, r, edges=E.ALL): return E.fillet(piece, r, _sel(edges))
def chamfer(piece, d, edges=E.ALL): return E.chamfer(piece, d, _sel(edges))


# ---- relations (inside expect only) ---------------------------------------------------------------

def _axis_of(piece, fn):
    if 'start' not in piece.marks or 'end' not in piece.marks:
        raise ModelError(f"{fn}() needs pieces with an axis (marks start and end), such as cylinders")
    return piece.mark('start').vec(), (piece.mark('end') - piece.mark('start')).vec().normalized()


def coaxial(a, b):
    def m():
        pa, da = _axis_of(a, 'coaxial'); pb, db = _axis_of(b, 'coaxial')
        off = (pb - pa) - da * (pb - pa).dot(da)
        return max(off.Length, da.cross(db).Length)
    return Relation('coaxial', m)


def touching(a, b):
    """0 when the two solids touch; the gap between them otherwise."""
    return Relation('touching', lambda: a.shape.distance(b.shape))


FUNCS = {f.__name__: f for f in (
    box, inset, cylinder, cone, mark, place, move, tilt, turn, row, ring, copies, drill, rect, circle, text,
    shell, fillet, chamfer, coaxial, touching)}
FUNCS.update({k: E.FUNCS[k] for k in ('sphere', 'torus', 'mirror', 'polygon', 'ellipse', 'ngon', 'slot',
                                      'line', 'arc', 'path', 'extrude', 'revolve', 'sweep', 'loft', 'hull',
                                      'offset', 'clearance', 'no_overlap', 'parallel')})
RELATIONS = ('coaxial', 'clearance', 'no_overlap', 'touching')
FIXED = {'True': True, 'False': False, 'XY': 'XY', 'YZ': 'YZ', 'XZ': 'XZ', 'X': E.X, 'Y': E.Y, 'Z': E.Z,
         'pi': math.pi, **{f'_unit_{u}': v for u, v in E.UNITS.items()}}
# Words a model may reuse as its own names (a piece called `top` or `ring`); see run().
SHADOWABLE = {**DIRS, 'all': E.ALL, 'circles': Selector('%CIRCLE'), 'vertical': Selector('|Z'),
              'through': THROUGH}


# Words an agent brings from version 1, OpenSCAD or CadQuery, and what to write instead. Checked
# only after a name, keyword or attribute has already failed, so it costs nothing in a good model.
HINTS = {
    # functions
    'rotate': 'tilt(p, toward=back, by=10) leans the top; turn(p, toward=right, by=90) spins about the vertical',
    'translate': 'place(p, bottom=base.top) to put it against something, or move(p, toward=right, by=5)',
    'cube': 'box(width=, depth=, height=)', 'union': 'a + b', 'difference': 'a - b', 'intersection': 'a & b',
    'linear_extrude': 'extrude(profile, length)', 'rotate_extrude': 'revolve(profile, axis=Z)',
    'square': 'rect(plane, width=, depth=, ...)', 'face': 'a side of the piece: plate.top, outer.front',
    'hole': 'drill(plate.top, d=, at=...)', 'linear_pattern': 'row(p, count=, spacing=, toward=right)',
    'polar_pattern': 'ring(p, count=)', 'circular_pattern': 'ring(p, count=)',
    # keywords
    'size': 'width=, depth=, height= (left to right, front to back, bottom to top)',
    'min': 'the side words: left=, front=, bottom= (two per axis)', 'max': 'right=, back=, top=',
    'axis': 'along= with a side word (along=right)', 'base': 'start=', 'step': 'row(p, count=, spacing=, toward=)',
    'at': 'offsets= (copies() moves a copy by each point)', 'around': 'ring(p, count=)',
    **{f'inset.{k}': 'thicknesses: wall=, floor= (bottom), roof= (top), open=[top] for a side with none'
       for k in ('by', 'left', 'right', 'front', 'back', 'bottom', 'top')},
}
ATTR_HINTS = {
    'x0': '.left', 'x1': '.right', 'y0': '.front', 'y1': '.back', 'z0': '.bottom', 'z1': '.top',
    'w': '.width', 'l': '.depth', 'h': '.height', 'length': '.width, .depth or .height', 'min': '.left/.front/.bottom', 'max': '.right/.back/.top',
    'cz': '.cz (unchanged)', 'center': '.center (unchanged)',
}


def hint(word, table=None):
    table = HINTS if table is None else table
    return f"; write {table[word]}" if word in table else ""


# ---- the evaluator loop: version 1's, with the v2 tables and the shadowing rule ---------------------

def run(path, overrides=None):
    overrides = dict(overrides or {})
    src = E.UNIT_RE.sub(r'(\1*_unit_\2)', open(path).read())
    try:
        tree = ast.parse(src, path)
    except SyntaxError as e:
        raise ModelError(f"{path}:{e.lineno}: not valid TiaCAD syntax: {e.msg}")
    env, lines, exports, checks = {}, {}, [], []

    def fail(node, msg): raise ModelError(f"{os.path.basename(path)}:{node.lineno}: {msg}")

    def lookup(n, name, table, what):
        if name in table: return table[name]
        if name in HINTS: fail(n, f"unknown {what} '{name}'" + hint(name))
        near = difflib.get_close_matches(name, [k for k in table if not k.startswith('_')], 1)
        fail(n, f"unknown {what} '{name}'" + (f"; did you mean '{near[0]}'?" if near else ""))

    def check_kw(n, name, fn, kw):
        if fn.__code__.co_flags & 0x08: return
        for k in kw:
            if k not in E.signature(fn):
                if f"{name}.{k}" in HINTS: fail(n, f"{name}() has no '{k}'" + hint(f"{name}.{k}"))
                if k in HINTS: fail(n, f"{name}() has no '{k}'" + hint(k))
                near = difflib.get_close_matches(k, E.signature(fn), 1)
                fail(n, f"{name}() has no '{k}'" + (f"; did you mean '{near[0]}'?" if near else ""))

    def ev(n):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.List): return [ev(e) for e in n.elts]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            if isinstance(v, list): v = Point(v)
            return -v if isinstance(n.op, ast.USub) else +v
        if isinstance(n, ast.Name):
            if n.id in env: return env[n.id]
            return lookup(n, n.id, {**FIXED, **SHADOWABLE}, 'name')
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
                fail(n, f"a side has only '.center' (the centre of that face); '.{n.attr}' is not one")
            if isinstance(obj, (Point, list)) and n.attr in ('x', 'y', 'z'): return getattr(Point(obj), n.attr)
            fail(n, f"'.{n.attr}' needs a piece, a point or a use() namespace")
        if isinstance(n, ast.Subscript): fail(n, "indexing is not part of the language; use .x, .y or .z on a point")
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            ops = {ast.Add: lambda x, y: x + y, ast.Sub: lambda x, y: x - y, ast.Mult: lambda x, y: x * y,
                   ast.Div: lambda x, y: x / y, ast.BitAnd: lambda x, y: x & y, ast.Pow: lambda x, y: x ** y}
            if type(n.op) not in ops: fail(n, "operator not allowed")
            solid = (Piece, Profile)
            if isinstance(a, solid) != isinstance(b, solid): fail(n, "cannot mix a piece and a number")
            if isinstance(a, solid) and type(n.op) not in (ast.Add, ast.Sub, ast.BitAnd):
                fail(n, "pieces join with + (union), - (subtract) or & (intersect)")
            try: return E._vec_op(a, b, ops[type(n.op)])
            except ModelError as e: fail(n, str(e))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            name = n.func.id
            if name in ('export', 'expect'): fail(n, f"{name}() is a statement; write it on its own line")
            if name in env and name in FUNCS:
                fail(n, f"'{name}' is your name (line {lines[name]}), so the built-in {name}() can't be "
                        f"used in this file; rename yours")
            kw = {k.arg: ev(k.value) for k in n.keywords}
            args = [ev(a) for a in n.args]
            if name == 'use':
                sub_env, _ = run(os.path.join(os.path.dirname(path), args[0]), kw)
                return Namespace(args[0], sub_env)
            fn = FUNCS.get(name) or E.MATH.get(name) or lookup(n, name, {**FUNCS, **E.MATH}, 'function')
            if name in FUNCS: check_kw(n, name, fn, kw)
            try: return fn(*args, **kw)
            except ModelError as e: fail(n, str(e))
            except TypeError as e: fail(n, f"{name}(): {e}")
        fail(n, f"{type(n).__name__} is not part of the language")

    if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(tree.body[0].value, ast.Constant) \
            and isinstance(tree.body[0].value.value, str):
        env['__description__'] = tree.body.pop(0).value.value
    for st in tree.body:
        call = st.value if isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) else None
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            name = st.targets[0].id
            if name in env: fail(st, f"'{name}' is already defined (line {lines[name]})")
            if name in FIXED: fail(st, f"'{name}' is a fixed built-in name")
            env[name] = overrides.pop(name) if name in overrides else ev(st.value)
            if isinstance(env[name], Relation): fail(st, f"{env[name].kind}() is a check; use it inside expect(...)")
            lines[name] = st.lineno
        elif call is not None and getattr(call.func, 'id', '') == 'export':
            exports.extend((a.id if isinstance(a, ast.Name) else '?', ev(a), {}) for a in call.args)
        elif call is not None and getattr(call.func, 'id', '') == 'expect':
            target = call.args[0]
            label = target.id if isinstance(target, ast.Name) else ast.unparse(target)
            value, opts = ev(target), {k.arg: ev(k.value) for k in call.keywords}
            allowed = RELATION_KEYS if isinstance(value, Relation) else PIECE_KEYS
            bad = sorted(set(opts) - allowed)
            if bad:        # an unchecked key would pass silently, so it is an error
                near = {'components': 'solids', 'size': 'bbox', **V1_BOUNDS}
                tip = "".join(f"; did you mean '{near[b]}'?" for b in bad if b in near)
                fail(st, f"expect() has no {bad}{tip}; it takes {sorted(allowed)}")
            checks.append((st.lineno, label, value, opts))
        else:
            fail(st, f"{type(st).__name__} is not part of the language")
    if overrides: raise ModelError(f"{path}: no parameter named {sorted(overrides)} to override")
    env['__checks__'] = checks
    env['__lines__'] = lines
    return env, exports


# expect() keys. A side word checks where that side of the piece is, so a part turned the wrong way
# fails even when its size, volume and relations are all unchanged (a reversed tilt keeps its bbox).
SIDE_KEYS = {'left', 'right', 'front', 'back', 'bottom', 'top', 'cx', 'cy', 'cz'}
PIECE_KEYS = {'volume', 'bbox', 'solids', 'tol'} | SIDE_KEYS
RELATION_KEYS = {'min', 'max', 'tol'}
V1_BOUNDS = {'x0': 'left', 'x1': 'right', 'y0': 'front', 'y1': 'back', 'z0': 'bottom', 'z1': 'top'}


def _side_positions(bb):
    return {'left': bb.xmin, 'right': bb.xmax, 'front': bb.ymin, 'back': bb.ymax, 'bottom': bb.zmin,
            'top': bb.zmax, 'cx': bb.center.x, 'cy': bb.center.y, 'cz': bb.center.z}


def check(path):
    """Build a model and evaluate its expect(...) lines. Returns a list of (line, label, ok, detail)."""
    env, exports = run(path)
    out = []
    for line, label, target, opts in env['__checks__']:
        tol = opts.get('tol', 0.01)
        if isinstance(target, Relation):
            v = target.measure()
            lo, hi = opts.get('min'), opts.get('max')
            if target.kind in ('coaxial', 'no_overlap', 'touching') and lo is None and hi is None: lo = hi = 0
            ok = (lo is None or v >= lo - tol) and (hi is None or v <= hi + tol)
            out.append((line, label, ok, f"{v:.4f}"))
            continue
        s = target.shape; bb = s.BoundingBox(); res = []
        if 'volume' in opts: res.append(('volume', abs(s.Volume() - opts['volume']) <= max(tol, 0.5), f"{s.Volume():.3f}"))
        if 'bbox' in opts:
            got = [bb.xlen, bb.ylen, bb.zlen]
            res.append(('bbox', all(abs(g - w) <= tol for g, w in zip(got, opts['bbox'])), str([round(g, 3) for g in got])))
        if 'solids' in opts: res.append(('solids', len(s.Solids()) == opts['solids'], str(len(s.Solids()))))
        at = _side_positions(bb)
        for k in sorted(SIDE_KEYS & set(opts)):
            res.append((k, abs(at[k] - opts[k]) <= tol, f"{at[k]:.3f}"))
        for k, ok, got in res: out.append((line, f"{label} {k}", ok, got))
    return out


if __name__ == '__main__':
    here = os.path.dirname(os.path.abspath(__file__))
    if sys.argv[1:] == ['--negative']:   # every file in negative/ must fail: a build error or a failed expect
        bad = 0
        for f in sorted(glob.glob(os.path.join(here, 'negative', '*.tiacad'))):
            try:
                failed = [(line, label, got) for line, label, ok, got in check(f) if not ok]
            except ModelError as e:
                print(e); continue
            if failed:
                print('; '.join(f"{os.path.basename(f)}:{line}: expect {label} failed (got {got})"
                                for line, label, got in failed))
            else:
                bad += 1; print(f"PASSED (should fail) {os.path.basename(f)}")
        sys.exit(1 if bad else 0)
    files = sys.argv[1:] or sorted(glob.glob(os.path.join(here, '*.tiacad')))
    bad = 0
    for f in files:
        try:
            for line, label, ok, got in check(f):
                bad += not ok
                print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(f)}:{line} {label} = {got}")
        except ModelError as e:
            bad += 1; print(f"ERR  {e}")
    sys.exit(1 if bad else 0)
