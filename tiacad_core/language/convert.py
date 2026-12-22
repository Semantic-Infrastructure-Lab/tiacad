"""Convert a YAML model to the TiaCAD language (TCAD-38 phase 5, TCAD-44).

Reads the YAML as data, not through the parser, and writes language source that keeps every part
and operation name, so `-p NAME`, contracts and scripts/compare_models.py line up. Mapping and plan:
docs/architecture/LANGUAGE_MIGRATION.md.

Anything the converter does not handle raises Unsupported naming the construct, so a batch run
measures coverage instead of producing a model that is quietly wrong. Every converted file is still
only accepted once compare_models.py shows the same solids.

Version 0 covers: parameters and `${...}` expressions; box, cylinder, cone, sphere and torus with
every origin mode, sizes from `size:` or `parameters:`, and a part-level vector translate folded
into the primitive's position; transform operations with vector translates and rotations about X,
Y or Z around a given point; boolean difference, union and intersection; export's default part;
and the expect: keys final, volume, bbox, components, watertight and tol.
"""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from .evaluator import FIXED, FUNCS, MATH, STATEMENTS

EXPR = re.compile(r"^\$\{(.*)\}$", re.S)
RESERVED = set(FIXED) | set(FUNCS) | set(MATH) | set(STATEMENTS) | {"use", "nothing"}
AXIS_WORD = {"X": "right", "Y": "back", "Z": "top"}
MOVE_WORDS = (("right", "left"), ("back", "front"), ("top", "bottom"))


class Unsupported(Exception):
    """A YAML construct version 0 of the converter does not translate."""


# ---- values -------------------------------------------------------------------------------------

class Expr(str):
    """Language source for a value (a number, a name or an expression)."""


def _num(v) -> Optional[float]:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else repr(round(x, 10))


def value(v, where: str) -> Expr:
    """A YAML scalar as language source."""
    if isinstance(v, bool):
        return Expr("True" if v else "False")
    if isinstance(v, (int, float)):
        return Expr(_fmt(v))
    if isinstance(v, str):
        m = EXPR.match(v.strip())
        if m:
            inner = m.group(1).strip()
            if "${" in inner:
                raise Unsupported(f"{where}: nested ${{...}}")
            return Expr(inner if re.fullmatch(r"[\w.]+", inner) else f"({inner})")
        if "${" in v:
            raise Unsupported(f"{where}: text with an embedded ${{...}} ({v!r})")
        if re.fullmatch(r"\d+(\.\d+)?(mm|cm|in|ft)", v.strip()):
            return Expr(v.strip())
        return Expr(repr(v))
    raise Unsupported(f"{where}: value of type {type(v).__name__}")


def _neg(e: Expr) -> Expr:
    n = _num(e)
    return Expr(_fmt(-n)) if n is not None else Expr(f"-{e}" if re.fullmatch(r"[\w.]+", e) else f"-({e})")


def _add(a: Expr, b: Expr) -> Expr:
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return Expr(_fmt(na + nb))
    if nb == 0:
        return a
    if na == 0:
        return b
    return Expr(f"{a} + {b}")


def _vec(v, where) -> List[Expr]:
    if not (isinstance(v, list) and len(v) == 3):
        raise Unsupported(f"{where}: expected [x, y, z], got {v!r}")
    return [value(c, where) for c in v]


def _is_zero(e: Expr) -> bool:
    return _num(e) == 0


# ---- the converter --------------------------------------------------------------------------------

class _Converter:
    def __init__(self, data: Dict[str, Any], path: str):
        self.d, self.path = data, path
        self.lines: List[str] = []
        self.names: set = set()
        self.renamed: Dict[str, str] = {}     # YAML name -> language name, for built-in words

    def name(self, n: str, where: str) -> str:
        if not isinstance(n, str) or not re.fullmatch(r"[A-Za-z_]\w*", n):
            raise Unsupported(f"{where}: {n!r} is not a valid name")
        if n in RESERVED:
            new = f"{n}_piece"
            if new in (self.d.get("parts") or {}) or new in (self.d.get("operations") or {}) \
                    or new in (self.d.get("parameters") or {}):
                raise Unsupported(f"{where}: '{n}' is a built-in word and '{new}' is taken")
            self.renamed[n] = new
            return new
        return n

    def emit(self, n: str, src: str, comment: str = ""):
        if n in self.names:
            raise Unsupported(f"'{n}' is defined twice")
        self.names.add(n)
        self.lines.append(f"{n} = {src}" + (f"   # {comment}" if comment else ""))

    # -- top level
    def run(self) -> str:
        known = {"schema_version", "metadata", "parameters", "parts", "operations", "export", "expect",
                 "name", "description"}
        extra = set(self.d) - known
        if extra:
            raise Unsupported(f"top-level {sorted(extra)}")
        meta = self.d.get("metadata") or {}
        desc = meta.get("description") or meta.get("name") or self.d.get("description") or self.d.get("name")
        out = [f'"""{" ".join(str(desc).split())}"""'] if desc else []
        self.names_in_order = list(self.d.get("parameters") or {}) + list(self.d.get("parts") or {}) \
            + list(self.d.get("operations") or {})
        for n in self.names_in_order:
            if isinstance(n, str) and n in RESERVED:
                self.name(n, n)
        for k, v in (self.d.get("parameters") or {}).items():
            self.emit(self.name(k, f"parameters.{k}"), value(v, f"parameters.{k}"))
        if self.lines:
            self.lines.append("")
        for k, p in (self.d.get("parts") or {}).items():
            self.part(self.name(k, f"parts.{k}"), p)
        for k, op in (self.d.get("operations") or {}).items():
            self.operation(self.name(k, f"operations.{k}"), op)
        self.lines.append("")
        self.expect()
        self.export()
        while self.lines and self.lines[-1] == "":
            self.lines.pop()
        if self.renamed:
            out.append("# Renamed from the YAML, whose names are built-in words here: "
                       + ", ".join(f"{a} -> {b}" for a, b in self.renamed.items()))
        return "\n".join(out + self.lines) + "\n"

    # -- parts
    def part(self, n, p):
        where = f"parts.{n}"
        if not isinstance(p, dict):
            raise Unsupported(f"{where}: not a mapping")
        shape_keys = {"radius", "diameter", "length", "height", "axis", "radius1", "radius2",
                      "major_radius", "minor_radius"}
        allowed = {"primitive", "size", "origin", "parameters", "translate", "color", "material",
                   "appearance"} | shape_keys
        extra = set(p) - allowed
        if extra:
            raise Unsupported(f"{where}: keys {sorted(extra)}")
        prim = p.get("primitive")
        params = {**(p.get("parameters") or {}), **{k: p[k] for k in shape_keys & set(p)}}
        origin = p.get("origin", "center")
        shift = [Expr("0")] * 3
        if "translate" in p:
            shift = _vec(p["translate"], f"{where}.translate")
        builder = {"box": self.box, "cylinder": self.round_solid, "cone": self.round_solid,
                   "sphere": self.sphere, "torus": self.torus}.get(prim)
        if builder is None:
            raise Unsupported(f"{where}: primitive {prim!r}")
        self.emit(n, builder(prim, p, params, origin, shift, where))

    def box(self, prim, p, params, origin, shift, where):
        size = p.get("size", params.pop("size", None))
        if params:
            raise Unsupported(f"{where}: box parameters {sorted(params)}")
        if not isinstance(size, list):
            if size is None:
                raise Unsupported(f"{where}: box without size")
            size = [size] * 3
        if len(size) != 3:
            raise Unsupported(f"{where}: box size {size!r}")
        w, dpt, h = (value(s, f"{where}.size") for s in size)
        args = [f"width={w}", f"depth={dpt}", f"height={h}"]
        if origin == "center":
            pos = [] if all(_is_zero(s) for s in shift) else [f"cx={shift[0]}", f"cy={shift[1]}", f"cz={shift[2]}"]
        elif origin == "base":
            pos = [f"cx={shift[0]}", f"cy={shift[1]}", f"bottom={shift[2]}"]
        elif origin == "corner":
            pos = [f"left={shift[0]}", f"front={shift[1]}", f"bottom={shift[2]}"]
        elif isinstance(origin, list):
            o = _vec(origin, f"{where}.origin")
            pos = [f"left={_add(o[0], shift[0])}", f"front={_add(o[1], shift[1])}", f"bottom={_add(o[2], shift[2])}"]
        else:
            raise Unsupported(f"{where}: origin {origin!r}")
        return f"box({', '.join(args + pos)})"

    def round_solid(self, prim, p, params, origin, shift, where):
        axis = params.pop("axis", "Z")
        if axis not in AXIS_WORD:
            raise Unsupported(f"{where}: axis {axis!r}")
        if "height" in params and "length" not in params:
            params["length"] = params.pop("height")
        length = value(params.pop("length", None), f"{where}.length")
        if prim == "cylinder":
            size = [f"r={value(params.pop('radius'), where)}"] if "radius" in params else \
                   [f"d={value(params.pop('diameter'), where)}"] if "diameter" in params else None
        else:
            size = [f"r1={value(params.pop('radius1'), where)}", f"r2={value(params.pop('radius2'), where)}"]
        if size is None or params:
            raise Unsupported(f"{where}: {prim} parameters {sorted(params) or 'without a radius'}")
        along = [] if axis == "Z" else [f"along={AXIS_WORD[axis]}"]
        if origin == "center":
            pos = [] if all(_is_zero(s) for s in shift) else [f"center=[{', '.join(shift)}]"]
        elif origin == "base" or isinstance(origin, list):
            o = _vec(origin, f"{where}.origin") if isinstance(origin, list) else [Expr("0")] * 3
            pos = [f"start=[{', '.join(_add(o[k], shift[k]) for k in range(3))}]"]
        elif origin == "corner":
            raise Unsupported(f"{where}: {prim} with origin corner")
        else:
            raise Unsupported(f"{where}: origin {origin!r}")
        return f"{prim}({length}, {', '.join(size + along + pos)})"

    def sphere(self, prim, p, params, origin, shift, where):
        if isinstance(origin, list):             # a sphere's origin point is its centre
            shift = [_add(o, s) for o, s in zip(_vec(origin, f"{where}.origin"), shift)]
            origin = "center"
        if set(params) - {"radius"} or "radius" not in params or origin != "center":
            raise Unsupported(f"{where}: sphere {sorted(params)} origin {origin!r}")
        pos = "" if all(_is_zero(s) for s in shift) else f", center=[{', '.join(shift)}]"
        return f"sphere(r={value(params['radius'], where)}{pos})"

    def torus(self, prim, p, params, origin, shift, where):
        if set(params) != {"major_radius", "minor_radius"} or origin != "center":
            raise Unsupported(f"{where}: torus {sorted(params)} origin {origin!r}")
        pos = "" if all(_is_zero(s) for s in shift) else f", center=[{', '.join(shift)}]"
        return f"torus({value(params['major_radius'], where)}, {value(params['minor_radius'], where)}{pos})"

    # -- operations
    def operation(self, n, op):
        where = f"operations.{n}"
        kind = op.get("type")
        if kind == "boolean":
            self.boolean(n, op, where)
        elif kind == "transform":
            self.transform(n, op, where)
        else:
            raise Unsupported(f"{where}: operation type {kind!r}")

    def ref(self, name, where) -> str:
        name = self.renamed.get(name, name) if isinstance(name, str) else name
        if not isinstance(name, str) or name not in self.names:
            raise Unsupported(f"{where}: input {name!r} is not defined above")
        return name

    def boolean(self, n, op, where):
        extra = set(op) - {"type", "operation", "base", "subtract", "inputs", "color", "material", "appearance"}
        if extra:
            raise Unsupported(f"{where}: keys {sorted(extra)}")
        kind = op.get("operation")
        if kind == "difference":
            terms = [self.ref(op["base"], where)] + [self.ref(s, where) for s in op.get("subtract") or []]
            self.emit(n, " - ".join(terms))
        elif kind in ("union", "intersection"):
            terms = [self.ref(s, where) for s in op.get("inputs") or []]
            self.emit(n, (" + " if kind == "union" else " & ").join(terms))
        else:
            raise Unsupported(f"{where}: boolean {kind!r}")

    def transform(self, n, op, where):
        extra = set(op) - {"type", "input", "transforms", "color", "material", "appearance"}
        if extra:
            raise Unsupported(f"{where}: keys {sorted(extra)}")
        src = self.ref(op.get("input"), where)
        for i, tr in enumerate(op.get("transforms") or []):
            w = f"{where}.transforms[{i}]"
            if not isinstance(tr, dict) or len(tr) != 1:
                raise Unsupported(f"{w}: {tr!r}")
            (kind, arg), = tr.items()
            if kind == "translate":
                for k, comp in enumerate(_vec(arg, w)):
                    if _is_zero(comp):
                        continue
                    pos, negw = MOVE_WORDS[k]
                    nv = _num(comp)
                    word, by = (negw, _neg(comp)) if nv is not None and nv < 0 else (pos, comp)
                    src = f"move({src}, toward={word}, by={by})"
            elif kind == "rotate":
                src = self.rotate(src, arg, w)
            else:
                raise Unsupported(f"{w}: transform {kind!r}")
        self.emit(n, src)

    def rotate(self, src, r, where):
        if not isinstance(r, dict) or set(r) - {"axis", "angle", "origin"}:
            raise Unsupported(f"{where}: rotate {r!r}")
        axis, angle = r.get("axis"), value(r.get("angle"), where)
        origin = r.get("origin")
        if axis not in ("X", "Y", "Z") or not isinstance(origin, list):
            raise Unsupported(f"{where}: rotate about {axis!r} around {origin!r}")
        about = f"[{', '.join(_vec(origin, where))}]"
        n = _num(angle)
        flip = n is not None and n < 0
        by = _neg(angle) if flip else angle
        # right-hand rotation: +X leans the top to the front, +Y to the right, +Z turns the front right
        fn, word, opposite = {"X": ("tilt", "front", "back"), "Y": ("tilt", "right", "left"),
                              "Z": ("turn", "right", "left")}[axis]
        return f"{fn}({src}, toward={opposite if flip else word}, by={by}, about={about})"

    # -- output
    def export(self):
        ex = self.d.get("export") or {}
        default = ex.get("default_part") if isinstance(ex, dict) else None
        if set(ex) - {"default_part"} if isinstance(ex, dict) else True:
            raise Unsupported(f"export {ex!r}")
        if default:
            self.lines.append(f"export({self.ref(default, 'export.default_part')})")

    def expect(self):
        ex = self.d.get("expect")
        if not ex:
            return
        extra = set(ex) - {"final", "volume", "bbox", "components", "watertight", "tol"}
        if extra:
            raise Unsupported(f"expect keys {sorted(extra)}")
        target = self.ref(ex.get("final") or (self.d.get("export") or {}).get("default_part"), "expect.final")
        kw = []
        if "volume" in ex:
            kw.append(f"volume={value(ex['volume'], 'expect.volume')}")
        if "bbox" in ex:
            kw.append(f"bbox=[{', '.join(value(v, 'expect.bbox') for v in ex['bbox'])}]")
        if "components" in ex:
            kw.append(f"solids={value(ex['components'], 'expect.components')}")
        if "watertight" in ex:
            kw.append(f"watertight={value(ex['watertight'], 'expect.watertight')}")
        tol = ex.get("tol")
        if tol:
            if set(tol) - {"length", "volume"}:
                raise Unsupported(f"expect.tol keys {sorted(set(tol) - {'length', 'volume'})}")
            if "length" in tol:
                kw.append(f"tol={value(tol['length'], 'expect.tol')}")
            if "volume" in tol and "volume" in ex:
                kw.append(f"volume_tol={value(tol['volume'], 'expect.tol')}")
        self.lines.append(f"expect({target}, {', '.join(kw)})")


def convert_text(text: str, path: str = "<yaml>") -> Tuple[str, Dict[str, str]]:
    """(language source, {YAML name: language name} for names renamed off built-in words)."""
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise Unsupported(f"{path}: not a YAML mapping")
    conv = _Converter(data, path)
    return conv.run(), dict(conv.renamed)


def convert_file(path) -> Tuple[str, Dict[str, str]]:
    return convert_text(Path(path).read_text(encoding="utf-8"), str(path))
