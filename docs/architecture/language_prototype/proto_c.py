"""Throwaway prototype: evaluate the candidate text syntax (a Python subset) into CadQuery solids.

Only ast.parse is used from Python; nothing is exec'd. Proves the syntax can be checked
(unknown names/keywords with line numbers) and compiles to the same geometry as the YAML models.

    env -u PYTHONPATH .venv/bin/python docs/architecture/language_prototype/proto_c.py FILE.tcad ...
"""
import ast, difflib, math, os, re, sys
import cadquery as cq


class ModelError(Exception):
    pass


class Axis:
    def __init__(self, name, sign=1):
        self.name, self.sign = name, sign

    def __pos__(self): return self
    def __neg__(self): return Axis(self.name, -self.sign)
    def vec(self): return cq.Vector(*[self.sign if a == self.name else 0 for a in 'XYZ'])
    def selector(self): return ('>' if self.sign > 0 else '<') + self.name
    def __repr__(self): return ('+' if self.sign > 0 else '-') + self.name


X, Y, Z = Axis('X'), Axis('Y'), Axis('Z')


class Piece:
    def __init__(self, shape):
        if isinstance(shape, cq.Workplane):
            vals = shape.vals()
            shape = vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
        self.shape = shape

    def bb(self): return self.shape.BoundingBox()
    def wp(self): return cq.Workplane().add(self.shape)
    def __add__(self, o): return Piece(self.wp().union(o.wp()))
    def __sub__(self, o): return Piece(self.wp().cut(o.wp()))
    def __and__(self, o): return Piece(self.wp().intersect(o.wp()))
    def moved(self, v): return Piece(self.shape.translate(cq.Vector(*v)))


BOUNDS = {'x0': 'xmin', 'x1': 'xmax', 'y0': 'ymin', 'y1': 'ymax', 'z0': 'zmin', 'z1': 'zmax',
          'w': 'xlen', 'l': 'ylen', 'h': 'zlen'}


def bound(piece, name):
    b = piece.bb()
    if name in BOUNDS: return getattr(b, BOUNDS[name])
    if name in ('cx', 'cy', 'cz'): return getattr(b.center, name[1])
    if name == 'center': return [b.center.x, b.center.y, b.center.z]
    raise KeyError(name)


class Namespace:
    def __init__(self, path, env):
        self.path, self.env = path, env


class Profile:
    def __init__(self, plane, at, draw=None, text=None):
        self.plane, self.at, self.draw, self.text = plane, at, draw, text

    def wp(self):
        return cq.Workplane(self.plane).workplane(offset=self.at)


def _axis(a):
    return a if isinstance(a, Axis) else Axis(str(a))


# ---- the function table (keyword names are checked against these signatures) ----

def box(min=None, max=None, size=None, center=(0, 0, 0)):
    if size is not None:
        min = [center[i] - size[i] / 2 for i in range(3)]
        max = [center[i] + size[i] / 2 for i in range(3)]
    lo, hi = cq.Vector(*min), cq.Vector(*max)
    d = hi - lo
    if d.x <= 0 or d.y <= 0 or d.z <= 0:
        raise ModelError(f"box min {list(min)} must be below max {list(max)} on every axis")
    return Piece(cq.Solid.makeBox(d.x, d.y, d.z, lo))


def cylinder(length, d=None, r=None, axis=Z, center=None, base=None):
    r = r if r is not None else d / 2
    ax = _axis(axis).vec()
    start = cq.Vector(*base) if base is not None else cq.Vector(*(center or (0, 0, 0))) - ax * (length / 2)
    return Piece(cq.Solid.makeCylinder(r, length, start, ax))


def copies(piece, count=None, step=None, around=None, center=(0, 0, 0), at=None):
    if at is not None:
        shapes = [piece.moved(v) for v in at]
    elif step is not None:
        shapes = [piece.moved([s * i for s in step]) for i in range(int(count))]
    else:
        c = cq.Vector(*center)
        shapes = [Piece(piece.shape.rotate(c, c + _axis(around).vec(), 360.0 * i / count)) for i in range(int(count))]
    out = shapes[0]
    for s in shapes[1:]:
        out = out + s
    return out


def mirror(piece, x=None, y=None, z=None):
    [(plane, at)] = [(p, v) for p, v in (('YZ', x), ('XZ', y), ('XY', z)) if v is not None]
    base = [0, 0, 0]; base['YZ XZ XY'.split().index(plane)] = at
    return Piece(piece.wp().mirror(plane, tuple(base)))


def move(piece, x=0, y=0, z=0):
    return piece.moved([x, y, z])


def place(piece, x0=None, x1=None, cx=None, y0=None, y1=None, cy=None, z0=None, z1=None, cz=None):
    """Move a piece so the named bounds land on the given values (at most one per axis)."""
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
    c = cq.Vector(*(about if about is not None else bound(piece, 'center')))
    return Piece(piece.shape.rotate(c, c + axis.vec(), angle))


def fillet(piece, r, edges):
    return Piece(piece.wp().edges(edges.selector()).fillet(r))


def chamfer(piece, d, edges):
    return Piece(piece.wp().edges(edges.selector()).chamfer(d))


def polygon(plane, *points, at=0):
    return Profile(plane, at, lambda wp: wp.polyline([tuple(p) for p in points]).close())


def rect(plane, min=None, max=None, center=None, size=None, at=0):
    if center is None:
        center = [(min[0] + max[0]) / 2, (min[1] + max[1]) / 2]
        size = [max[0] - min[0], max[1] - min[1]]
    return Profile(plane, at, lambda wp: wp.pushPoints([tuple(center)]).rect(*size))


def text(plane, s, size, center=(0, 0), at=0, font="Liberation Sans", style="regular"):
    return Profile(plane, at, text=dict(s=str(s), size=size, center=center, font=font, style=style))


def extrude(profile, length, taper=0):
    wp = profile.wp()
    if profile.text:
        t = profile.text
        return Piece(wp.center(*t['center']).text(t['s'], t['size'], length, font=t['font'], kind=t['style'],
                                                  halign='center', valign='center', combine=False))
    return Piece(profile.draw(wp).extrude(length, taper=taper))


LOCAL_AXIS = {('XZ', 'X'): (1, 0), ('XZ', 'Z'): (0, 1), ('YZ', 'Y'): (1, 0), ('YZ', 'Z'): (0, 1),
              ('XY', 'X'): (1, 0), ('XY', 'Y'): (0, 1)}


def revolve(profile, axis=Z, angle=360):
    key = (profile.plane, _axis(axis).name)
    if key not in LOCAL_AXIS:
        raise ModelError(f"revolve(): axis {axis} does not lie in plane {profile.plane}")
    return Piece(profile.draw(profile.wp()).revolve(angle, (0, 0, 0), (*LOCAL_AXIS[key], 0)))


FUNCS = {f.__name__: f for f in (box, cylinder, copies, mirror, move, place, rotate, fillet, chamfer,
                                 polygon, rect, text, extrude, revolve)}
MATH = {'tan': lambda a: math.tan(math.radians(a)), 'sin': lambda a: math.sin(math.radians(a)),
        'cos': lambda a: math.cos(math.radians(a)), 'sqrt': math.sqrt, 'min': min, 'max': max}
UNITS = {'mm': 1.0, 'cm': 10.0, 'in': 25.4, 'ft': 304.8}
CONST = {'XY': 'XY', 'YZ': 'YZ', 'XZ': 'XZ', 'X': X, 'Y': Y, 'Z': Z, 'pi': math.pi,
         **{f'_unit_{u}': v for u, v in UNITS.items()}}
UNIT_RE = re.compile(r'(?<![\w.])(\d+(?:\.\d+)?)(mm|cm|in|ft)\b')


def signature(fn):
    code = fn.__code__
    return code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]


def run(path, overrides=None):
    overrides = dict(overrides or {})
    src = UNIT_RE.sub(r'(\1*_unit_\2)', open(path).read())   # 2.91in -> (2.91*_unit_in)
    try:
        tree = ast.parse(src, path)
    except SyntaxError as e:
        raise ModelError(f"{path}:{e.lineno}: not valid TiaCAD syntax: {e.msg}")
    env, exports, checks = {}, [], []
    lines = {}

    def fail(node, msg):
        raise ModelError(f"{path}:{node.lineno}: {msg}")

    def lookup(n, name, table, what):
        if name in table: return table[name]
        near = difflib.get_close_matches(name, [k for k in table if not k.startswith('_')], 1)
        fail(n, f"unknown {what} '{name}'" + (f"; did you mean '{near[0]}'?" if near else ""))

    def ev(n):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.List): return [ev(e) for e in n.elts]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand); return -v if isinstance(n.op, ast.USub) else +v
        if isinstance(n, ast.Name):
            return env[n.id] if n.id in env else lookup(n, n.id, {**env, **CONST}, 'name')
        if isinstance(n, ast.Attribute):
            obj = ev(n.value)
            if isinstance(obj, Namespace):
                return lookup(n, n.attr, obj.env, f"name in {obj.path}")
            if isinstance(obj, Piece):
                try: return bound(obj, n.attr)
                except KeyError: fail(n, f"a piece has no '.{n.attr}'; use one of {sorted(BOUNDS) + ['cx', 'cy', 'cz', 'center']}")
            fail(n, f"'.{n.attr}' needs a piece or a use() namespace")
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            ops = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                   ast.Div: lambda: a / b, ast.BitAnd: lambda: a & b, ast.Pow: lambda: a ** b}
            if type(n.op) not in ops: fail(n, "operator not allowed")
            if isinstance(a, Piece) != isinstance(b, Piece): fail(n, "cannot mix a piece and a number")
            if isinstance(a, Piece) and type(n.op) not in (ast.Add, ast.Sub, ast.BitAnd):
                fail(n, "pieces join with + (union), - (subtract) or & (intersect)")
            return ops[type(n.op)]()
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            name = n.func.id
            kw = {k.arg: ev(k.value) for k in n.keywords}
            args = [ev(a) for a in n.args]
            if name == 'use':
                target = os.path.join(os.path.dirname(path), args[0])
                sub_env, _ = run(target, kw)
                return Namespace(args[0], sub_env)
            fn = FUNCS.get(name) or MATH.get(name)
            if fn is None: lookup(n, name, {**FUNCS, **MATH}, 'function')
            if name in FUNCS:
                for k in kw:
                    if k not in signature(fn):
                        near = difflib.get_close_matches(k, signature(fn), 1)
                        fail(n, f"{name}() has no '{k}'" + (f"; did you mean '{near[0]}'?" if near else ""))
            try:
                return fn(*args, **kw)
            except ModelError as e:
                fail(n, str(e))
        fail(n, f"{type(n).__name__} is not part of the language")

    for st in tree.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            name = st.targets[0].id
            if name in env: fail(st, f"'{name}' is already defined (line {lines[name]})")
            env[name] = overrides.pop(name) if name in overrides else ev(st.value)
            lines[name] = st.lineno
        elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and getattr(st.value.func, 'id', '') == 'export':
            exports.extend((a.id if isinstance(a, ast.Name) else '?', ev(a)) for a in st.value.args)
        elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and getattr(st.value.func, 'id', '') == 'expect':
            c = st.value
            checks.append((st.lineno, c.args[0].id, ev(c.args[0]), {k.arg: ev(k.value) for k in c.keywords}))
        else:
            fail(st, f"{type(st).__name__} is not part of the language")
    if overrides:
        raise ModelError(f"{path}: no parameter named {sorted(overrides)} to override")
    env['__exports__'], env['__checks__'] = exports, checks
    return env, exports


def report(path):
    env, exports = run(path)
    for name, p in exports:
        bb = p.bb()
        print(f"  {name}: volume {p.shape.Volume():.3f}  bbox [{bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f}]"
              f"  z {bb.zmin:.2f}..{bb.zmax:.2f}  solids {len(p.shape.Solids())}  valid {p.shape.isValid()}")
    for line, name, p, want in env['__checks__']:
        problems = []
        if 'volume' in want and abs(p.shape.Volume() - want['volume']) > 0.01 * max(1, want['volume']) / 100:
            problems.append(f"volume {p.shape.Volume():.3f} != {want['volume']}")
        if 'bbox' in want:
            bb = p.bb(); got = [bb.xlen, bb.ylen, bb.zlen]
            if any(abs(g - w) > 0.01 for g, w in zip(got, want['bbox'])):
                problems.append(f"bbox {[round(g, 2) for g in got]} != {want['bbox']}")
        if 'solids' in want and len(p.shape.Solids()) != want['solids']:
            problems.append(f"solids {len(p.shape.Solids())} != {want['solids']}")
        print(f"  expect line {line} ({name}): " + ("PASS" if not problems else "FAIL " + "; ".join(problems)))
    if len(exports) > 1:   # an assembly: every piece should touch another, and none should overlap
        for i, (na, a) in enumerate(exports):
            gaps = [a.shape.distance(b.shape) for j, (_, b) in enumerate(exports) if j != i]
            if min(gaps) > 1e-6:
                print(f"  assembly: '{na}' touches nothing (nearest piece {min(gaps):.2f} mm away)")
            for nb, b in exports[i + 1:]:
                overlap = a.shape.intersect(b.shape).Volume()
                if overlap > 1e-3:
                    print(f"  assembly: '{na}' and '{nb}' overlap by {overlap:.1f} mm3")


if __name__ == '__main__':
    for path in sys.argv[1:]:
        print(path)
        try:
            report(path)
        except ModelError as e:
            print(f"  ERROR {e}")
