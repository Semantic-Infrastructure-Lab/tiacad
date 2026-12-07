"""Throwaway prototype: evaluate the candidate text syntax (a Python subset) into CadQuery solids.

Only ast.parse is used from Python; nothing is exec'd. Proves the syntax can be checked
(unknown names/keywords with line numbers) and compiles to the same geometry.
"""
import ast, difflib, math, sys
import cadquery as cq


class ModelError(Exception):
    pass


class Piece:
    def __init__(self, wp):
        self.wp = wp if isinstance(wp, cq.Workplane) else cq.Workplane().add(wp)

    def solid(self):
        return self.wp.val() if len(self.wp.vals()) == 1 else cq.Compound.makeCompound(self.wp.vals())

    def bounds(self):
        return self.solid().BoundingBox()

    def __add__(self, o): return Piece(self.wp.union(o.wp))
    def __sub__(self, o): return Piece(self.wp.cut(o.wp))
    def __and__(self, o): return Piece(self.wp.intersect(o.wp))


class Profile:
    def __init__(self, plane, at, draw, text=None):
        self.plane, self.at, self.draw, self.text = plane, at, draw, text

    def wp(self):
        return cq.Workplane(self.plane).workplane(offset=self.at)


BOUNDS = {'x0': 'xmin', 'x1': 'xmax', 'y0': 'ymin', 'y1': 'ymax', 'z0': 'zmin', 'z1': 'zmax',
          'w': 'xlen', 'l': 'ylen', 'h': 'zlen'}
AXES = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}


def box(min=None, max=None, size=None, center=None):
    if size is not None:
        c = center or [0, 0, 0]
        min = [c[i] - size[i] / 2 for i in range(3)]
        max = [c[i] + size[i] / 2 for i in range(3)]
    lo, hi = cq.Vector(*min), cq.Vector(*max)
    d = hi - lo
    if d.x <= 0 or d.y <= 0 or d.z <= 0:
        raise ModelError(f"box min {min} must be below max {max} on every axis")
    return Piece(cq.Solid.makeBox(d.x, d.y, d.z, lo))


def cylinder(length, d=None, r=None, axis='Z', center=(0, 0, 0)):
    r = r if r is not None else d / 2
    ax = cq.Vector(*AXES[axis])
    base = cq.Vector(*center) - ax * (length / 2)
    return Piece(cq.Solid.makeCylinder(r, length, base, ax))


def copies(piece, count, step=None, around=None, center=(0, 0, 0)):
    out = piece
    for i in range(1, int(count)):
        if step is not None:
            moved = piece.solid().translate(cq.Vector(*step) * i)
        else:
            moved = piece.solid().rotate(cq.Vector(*center), cq.Vector(*center) + cq.Vector(*AXES[around]),
                                         360.0 * i / count)
        out = out + Piece(moved)
    return out


def mirror(piece, x=None, y=None, z=None):
    [(plane, at)] = [(p, v) for p, v in (('YZ', x), ('XZ', y), ('XY', z)) if v is not None]
    base = [0, 0, 0]; base['YZ XZ XY'.split().index(plane)] = at
    return Piece(piece.wp.mirror(plane, tuple(base)))


def polygon(plane, *points, at=0):
    return Profile(plane, at, lambda wp: wp.polyline([tuple(p) for p in points]).close())


def rect(plane, min, max, at=0):
    cx, cy = (min[0] + max[0]) / 2, (min[1] + max[1]) / 2
    return Profile(plane, at, lambda wp: wp.center(cx, cy).rect(max[0] - min[0], max[1] - min[1]))


def text(plane, s, size, center=(0, 0), at=0, font="Liberation Sans", style="regular"):
    return Profile(plane, at, None, text=dict(s=str(s), size=size, center=center, font=font, style=style))


def extrude(profile, length, taper=0):
    wp = profile.wp()
    if profile.text:
        t = profile.text
        return Piece(wp.center(*t['center']).text(t['s'], t['size'], length, font=t['font'], kind=t['style'],
                                                  halign='center', valign='center', combine=False))
    return Piece(profile.draw(wp).extrude(length, taper=taper))


FUNCS = {f.__name__: f for f in (box, cylinder, copies, mirror, polygon, rect, text, extrude)}
MATH = {'tan': lambda a: math.tan(math.radians(a)), 'sin': lambda a: math.sin(math.radians(a)),
        'cos': lambda a: math.cos(math.radians(a)), 'sqrt': math.sqrt, 'min': min, 'max': max}
CONST = {'XY': 'XY', 'YZ': 'YZ', 'XZ': 'XZ', 'X': 'X', 'Y': 'Y', 'Z': 'Z', 'pi': math.pi}


def run(path):
    src = open(path).read()
    tree = ast.parse(src, path)
    env, exports = {}, []

    def fail(node, msg):
        raise ModelError(f"{path}:{node.lineno}: {msg}")

    def ev(n):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.List): return [ev(e) for e in n.elts]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub): return -ev(n.operand)
        if isinstance(n, ast.Name):
            for table in (env, CONST):
                if n.id in table: return table[n.id]
            near = difflib.get_close_matches(n.id, list(env) + list(CONST), 1)
            fail(n, f"unknown name '{n.id}'" + (f"; did you mean '{near[0]}'?" if near else ""))
        if isinstance(n, ast.Attribute):
            p = ev(n.value)
            if not isinstance(p, Piece) or n.attr not in BOUNDS:
                fail(n, f"'.{n.attr}' needs a piece and one of {sorted(BOUNDS)}")
            return getattr(p.bounds(), BOUNDS[n.attr])
        if isinstance(n, ast.BinOp):
            a, b = ev(n.left), ev(n.right)
            ops = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                   ast.Div: lambda: a / b, ast.BitAnd: lambda: a & b, ast.Pow: lambda: a ** b}
            if type(n.op) not in ops: fail(n, "operator not allowed")
            if isinstance(a, Piece) != isinstance(b, Piece): fail(n, "cannot mix a piece and a number")
            return ops[type(n.op)]()
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
            name = n.func.id
            fn = FUNCS.get(name) or MATH.get(name)
            if fn is None: fail(n, f"unknown function '{name}'")
            kw = {k.arg: ev(k.value) for k in n.keywords}
            if name in FUNCS:
                allowed = fn.__code__.co_varnames[:fn.__code__.co_argcount + fn.__code__.co_kwonlyargcount]
                for k in kw:
                    if k not in allowed:
                        near = difflib.get_close_matches(k, allowed, 1)
                        fail(n, f"{name}() has no '{k}'" + (f"; did you mean '{near[0]}'?" if near else ""))
            return fn(*[ev(a) for a in n.args], **kw)
        fail(n, f"{type(n).__name__} is not part of the language")

    for st in tree.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name):
            name = st.targets[0].id
            if name in env: fail(st, f"'{name}' is already defined (line {env['__line_' + name]})")
            env[name] = ev(st.value); env['__line_' + name] = st.lineno
        elif isinstance(st, ast.Expr) and isinstance(st.value, ast.Call) and getattr(st.value.func, 'id', '') == 'export':
            exports.append(ev(st.value.args[0]))
        else:
            fail(st, f"{type(st).__name__} is not part of the language")
    return env, exports


if __name__ == '__main__':
    for path in sys.argv[1:]:
        try:
            env, exports = run(path)
            s = exports[0].solid()
            bb = s.BoundingBox()
            print(f"{path}: volume {s.Volume():.3f}  bbox [{bb.xlen:.2f}, {bb.ylen:.2f}, {bb.zlen:.2f}]  "
                  f"solids {len(exports[0].wp.solids().vals())}  valid {s.isValid()}")
        except ModelError as e:
            print(f"ERROR {e}")
