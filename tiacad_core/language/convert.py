"""Convert a YAML model to the TiaCAD language (TCAD-38 phase 5, TCAD-44).

Reads the YAML as data, not through the parser, and writes language source that keeps every part
and operation name, so `-p NAME`, contracts and scripts/compare_models.py line up. Mapping and plan:
docs/architecture/LANGUAGE_MIGRATION.md.

Anything the converter does not handle raises Unsupported naming the construct, so a batch run
measures coverage instead of producing a model that is quietly wrong. Every converted file is still
only accepted once compare_models.py shows the same solids.

It covers: parameters and `${...}` expressions; box, cylinder, cone, sphere and torus with
every origin mode, sizes from `size:` or `parameters:`, and a part-level vector translate folded
into the primitive's position; transform operations with vector translates and rotations about X,
Y or Z around a given point, and moves to a point or to a part's face; boolean difference, union and
intersection; sketches (rectangle, circle, ellipse, polygon, path of lines and arcs, centred text) with
extrude, revolve, sweep and loft; linear, circular and grid patterns; fillet, chamfer and shell; the
polygon primitive; export's default part with its colour; and the expect: keys, relations included.

Not covered on purpose: hull (the two formats mesh round inputs differently, so the solids never
match exactly) and text that is not centred both ways (the language only centres it).
"""

import ast
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml
from simpleeval import simple_eval

from .evaluator import FIXED, FUNCS, MATH, STATEMENTS, UNIT_RE

EXPR = re.compile(r"^\$\{(.*)\}$", re.S)
RESERVED = set(FIXED) | set(FUNCS) | set(MATH) | set(STATEMENTS) | {"use", "nothing"}
AXIS_WORD = {"X": "right", "Y": "back", "Z": "top"}
MOVE_WORDS = (("right", "left"), ("back", "front"), ("top", "bottom"))
PLANE_AXES = {"XY": (0, 1, 2), "XZ": (0, 2, 1), "YZ": (1, 2, 0)}          # in-plane axes, then the normal
SIZE_WORDS = ("width", "depth", "height")
CENTRE_WORDS = ("cx", "cy", "cz")
# YAML's face_front is +Y; the language's front is -Y
FACE_SIDE = {"face_top": (2, "top"), "face_bottom": (2, "bottom"), "face_right": (0, "right"), "face_left": (0, "left"),
             "face_front": (1, "back"), "face_back": (1, "front")}
EDGE_WORDS = {">X": "right", "<X": "left", ">Y": "back", "<Y": "front", ">Z": "top", "<Z": "bottom",
              "|X": "parallel(X)", "|Y": "parallel(Y)", "|Z": "vertical", "%CIRCLE": "circles"}
# Export settings the YAML files carry and nothing reads; the language has no word for them
UNREAD_EXPORT = {"format", "formats", "parts", "color_mode", "default_color", "print_settings"}


class Unsupported(Exception):
    """A YAML construct the converter does not translate."""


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


def tidy(line: str) -> str:
    """The same line without the brackets that embedding one expression in another left behind."""
    code, hash_, comment = line.partition("   # ")
    if not code or code.startswith("#") or UNIT_RE.search(code):             # 9.5in is not Python
        return line
    try:
        plain = ast.unparse(ast.parse(code))
    except SyntaxError:
        return line
    return re.sub(r"""'([^'"\\]*)'""", r'"\1"', plain) + hash_ + comment


def comments(text: str) -> Tuple[List[str], Dict[str, str], List[str]]:
    """The YAML's comments worth keeping: the block that opens the file, one per parameter, and the block above expect:
    (usually how its numbers were worked out). Comments inside parts: and operations: mostly explain YAML and are left behind."""
    lines = text.splitlines()
    header = []
    for line in lines:
        if not line.startswith("#"):
            break
        header.append(line.rstrip())
    about, inside = {}, False
    for line in lines:
        if re.match(r"\S", line) and not line.startswith("#"):
            inside = line.startswith("parameters:")
        m = re.match(r"  (\w+):.*?\s#\s+(.*\S)", line) if inside else None
        if m:
            about[m[1]] = m[2]
    oracle = []
    at = next((i for i, line in enumerate(lines) if line.startswith("expect:")), 0)
    while at > len(header) and lines[at - 1].startswith("#"):
        at -= 1
        oracle.insert(0, lines[at].rstrip())
    return header, about, oracle


# ---- the converter --------------------------------------------------------------------------------

class _Converter:
    def __init__(self, data: Dict[str, Any], path: str, text: str = ""):
        self.d, self.path = data, path
        self.header, self.about, self.oracle = comments(text)
        self._values: Optional[Dict[str, Any]] = None
        self.lines: List[str] = []
        self.names: set = set()
        self.renamed: Dict[str, str] = {}     # YAML name -> language name, for built-in words
        self.patterns: Dict[str, Tuple[Dict[str, Any], str]] = {}     # pattern operations, written when first used
        self.notes: List[str] = []

    def name(self, n: str, where: str) -> str:
        if not isinstance(n, str) or not re.fullmatch(r"[A-Za-z_]\w*", n):
            raise Unsupported(f"{where}: {n!r} is not a valid name")
        if n in RESERVED:
            new = f"{n}_piece"
            if any(new in (self.d.get(k) or {}) for k in ("parts", "operations", "parameters", "sketches")):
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
                 "name", "description", "sketches", "colors"}
        extra = set(self.d) - known
        if extra:
            raise Unsupported(f"top-level {sorted(extra)}")
        meta = self.d.get("metadata") or {}
        desc = meta.get("description") or meta.get("name") or self.d.get("description") or self.d.get("name")
        out = [f'"""{" ".join(str(desc).split())}"""'] if desc else []
        self.names_in_order = list(self.d.get("parameters") or {}) + list(self.d.get("parts") or {}) \
            + list(self.d.get("operations") or {}) + list(self.d.get("sketches") or {})
        for n in self.names_in_order:
            if isinstance(n, str) and n in RESERVED:
                self.name(n, n)
        for k, v in (self.d.get("parameters") or {}).items():
            self.emit(self.name(k, f"parameters.{k}"), value(v, f"parameters.{k}"), self.about.get(k, ""))
        if self.lines:
            self.lines.append("")
        for k, p in (self.d.get("parts") or {}).items():
            self.part(self.name(k, f"parts.{k}"), p)
        for k, op in (self.d.get("operations") or {}).items():
            self.operation(self.name(k, f"operations.{k}"), op)
        for k in self.patterns:                      # one that nothing used is still a piece of the model
            if k not in self.names and not any(line.startswith(f"{k}_") for line in self.lines):
                self.pattern(k, f"operations.{k}")
        self.lines.append("")
        self.expect()
        self.export()
        while self.lines and self.lines[-1] == "":
            self.lines.pop()
        # `_placeholder` parts exist because the YAML needs a parts: section; the language does not
        text = "\n".join(self.lines)
        self.lines = [tidy(line) for line in self.lines
                      if not (line.startswith("_") and len(re.findall(rf"\b{line.split(' ')[0]}\b", text)) == 1)]
        if self.renamed:
            out.append("# Renamed from the YAML, whose names are built-in words here: "
                       + ", ".join(f"{a} -> {b}" for a, b in self.renamed.items()))
        out += [f"# {note}" for note in self.notes]
        if self.header:
            out += [*self.header, ""]
        return "\n".join(out + self.lines) + "\n"

    # -- parts
    def part(self, n, p):
        where = f"parts.{n}"
        if not isinstance(p, dict):
            raise Unsupported(f"{where}: not a mapping")
        shape_keys = {"radius", "diameter", "length", "height", "axis", "radius1", "radius2",
                      "major_radius", "minor_radius"}
        if p.get("primitive") == "polygon":
            shape_keys |= {"sides", "circumscribed"}
        allowed = {"primitive", "size", "origin", "parameters", "translate", "color", "material",
                   "appearance", "metadata"} | shape_keys
        extra = set(p) - allowed
        if extra:
            raise Unsupported(f"{where}: keys {sorted(extra)}")
        prim = p.get("primitive")
        params = {**(p.get("parameters") or {}), **{k: p[k] for k in shape_keys & set(p)}}
        origin = p.get("origin", "base" if prim == "polygon" else "center")
        shift, target = [Expr("0")] * 3, None
        if isinstance(p.get("translate"), (dict, str)):
            target = p["translate"]
        elif "translate" in p:
            shift = _vec(p["translate"], f"{where}.translate")
        builder = {"box": self.box, "cylinder": self.round_solid, "cone": self.round_solid,
                   "sphere": self.sphere, "torus": self.torus, "polygon": self.prism}.get(prim)
        if builder is None:
            raise Unsupported(f"{where}: primitive {prim!r}")
        src = builder(prim, p, params, origin, shift, where)
        self.emit(n, self.move_to(src, target, f"{where}.translate") if target is not None else src)

    def prism(self, prim, p, params, origin, shift, where):
        length = value(params.pop("length", params.pop("height", None)), f"{where}.length")
        if set(params) != {"sides", "diameter"} and not (set(params) == {"sides", "diameter", "circumscribed"} and params["circumscribed"] is True):
            raise Unsupported(f"{where}: polygon parameters {sorted(params)}")
        if origin == "center":
            base = [Expr("0"), Expr("0"), _neg(Expr(f"{length} / 2") if _num(length) is None else Expr(_fmt(_num(length) / 2)))]
        elif origin == "base":
            base = [Expr("0")] * 3
        elif isinstance(origin, list):
            base = _vec(origin, f"{where}.origin")
        else:
            raise Unsupported(f"{where}: polygon with origin {origin!r}")
        x, y, z = (_add(b, s) for b, s in zip(base, shift))
        return (f"extrude(ngon(XY, sides={value(params['sides'], where)}, d={value(params['diameter'], where)}"
                f"{self.centre(x, y)}{'' if _is_zero(z) else f', at={z}'}), {length})")

    # -- sketches: a profile is written, under the sketch's name, the first time an operation uses it
    @staticmethod
    def centre(x, y) -> str:
        return "" if _is_zero(x) and _is_zero(y) else f", center=[{x}, {y}]"

    def sketch(self, n, where) -> Dict[str, Any]:
        sk = (self.d.get("sketches") or {}).get(n)
        if not isinstance(sk, dict):
            raise Unsupported(f"{where}: sketch {n!r} is not defined")
        extra = set(sk) - {"plane", "origin", "shapes"}
        if extra or not sk.get("shapes"):
            raise Unsupported(f"sketches.{n}: keys {sorted(extra)}")
        return sk

    def shapes(self, n, where) -> List[Tuple[str, str]]:
        """[('+' or '-', the shape as language source)], added shapes first, as the YAML builders take them."""
        sk, at = self.sketch(n, where), f"sketches.{n}"
        plane = str(sk.get("plane", "XY")).upper()
        if plane not in PLANE_AXES:
            raise Unsupported(f"{at}: plane {plane!r}")
        u, v, normal = PLANE_AXES[plane]
        origin = _vec(sk.get("origin", [0, 0, 0]), f"{at}.origin")
        level = "" if _is_zero(origin[normal]) else f", at={origin[normal]}"
        out = [("-" if s.get("operation") == "subtract" else "+", self.shape(s, plane, u, v, origin, level, f"{at}.shapes[{i}]"))
               for i, s in enumerate(sk["shapes"])]
        return [s for s in out if s[0] == "+"] + [s for s in out if s[0] == "-"]

    def shape(self, s, plane, u, v, origin, level, where) -> str:
        kind = s.get("type")
        takes = {"rectangle": {"width", "height", "center"}, "circle": {"radius", "center"},
                 "ellipse": {"x_radius", "y_radius", "center", "rotation"}, "polygon": {"points", "closed"},
                 "path": {"start", "segments", "closed"},
                 "text": {"text", "size", "font", "style", "halign", "valign", "position"}}
        if kind not in takes:
            raise Unsupported(f"{where}: shape {kind!r}")
        extra = set(s) - takes[kind] - {"type", "operation"}
        if extra or s.get("closed", True) is not True:
            raise Unsupported(f"{where}: {kind} keys {sorted(extra) or ['closed']}")

        def point(p):
            if not (isinstance(p, list) and len(p) == 2):
                raise Unsupported(f"{where}: expected [x, y], got {p!r}")
            return _add(value(p[0], where), origin[u]), _add(value(p[1], where), origin[v])

        def written(p):
            return "[{}, {}]".format(*point(p))
        if kind == "rectangle":
            x, y = point(s.get("center", [0, 0]))
            pos = "" if _is_zero(x) and _is_zero(y) else f", {CENTRE_WORDS[u]}={x}, {CENTRE_WORDS[v]}={y}"
            return f"rect({plane}, {SIZE_WORDS[u]}={value(s['width'], where)}, {SIZE_WORDS[v]}={value(s['height'], where)}{pos}{level})"
        if kind == "circle":
            return f"circle({plane}, r={value(s['radius'], where)}{self.centre(*point(s.get('center', [0, 0])))}{level})"
        if kind == "ellipse":
            turned = "" if s.get("rotation", 0) == 0 else f", rotation={value(s['rotation'], where)}"
            return (f"ellipse({plane}, rx={value(s['x_radius'], where)}, ry={value(s['y_radius'], where)}"
                    f"{self.centre(*point(s.get('center', [0, 0])))}{turned}{level})")
        if kind == "polygon":
            return f"polygon({plane}, {', '.join(written(p) for p in s['points'])}{level})"
        if kind == "path":
            steps = []
            for seg in s["segments"]:
                (word, arg), = seg.items()
                if word == "line":
                    steps.append(f"line({written(arg)})")
                elif word == "arc":
                    steps.append(f"arc({written(arg['through'])}, {written(arg['to'])})")
                else:
                    raise Unsupported(f"{where}: path segment {word!r}")
            return f"path({plane}, {written(s['start'])}, {', '.join(steps)}{level})"
        if (s.get("halign", "left"), s.get("valign", "baseline")) != ("center", "center"):
            raise Unsupported(f"{where}: text not centred both ways")
        style = "" if s.get("style", "regular") == "regular" else f', style="{s["style"]}"'
        font = "" if s.get("font", "Liberation Sans") == "Liberation Sans" else f', font="{s["font"]}"'
        return (f"text({plane}, {value(s['text'], where)}, size={value(s['size'], where)}"
                f"{self.centre(*point(s.get('position', [0, 0])))}{level}{font}{style})")

    def profile(self, n, where) -> str:
        name = self.renamed.get(n, n)
        if name not in self.names:
            if name in (self.d.get("parts") or {}) or name in (self.d.get("operations") or {}):
                raise Unsupported(f"sketches.{n}: a part has the same name")
            signed = self.shapes(n, where)
            self.emit(self.name(n, f"sketches.{n}"), signed[0][1] + "".join(f" {sign} {src}" for sign, src in signed[1:]))
        return name

    def extrude(self, n, op, where):
        self.only(op, {"sketch", "distance", "direction", "taper", "reverse"}, where)
        sk = self.sketch(op.get("sketch"), where)
        length = value(op.get("distance"), f"{where}.distance")
        # the YAML pushes an XZ sketch toward -Y; the language pushes every plane toward its positive axis
        if (str(sk.get("plane", "XY")).upper() == "XZ") != bool(op.get("reverse", False)):
            length = _neg(length)
        taper = "" if op.get("taper", 0) == 0 else f", taper={value(op['taper'], where)}"
        kinds = [s.get("type") for s in sk["shapes"]]
        if "text" in kinds and len(kinds) > 1:          # text cannot be joined as a profile, so join the solids
            self.emit(n, " ".join(f"{sign} extrude({src}, {length}{taper})" for sign, src in self.shapes(op["sketch"], where)).lstrip("+ "))
        elif taper and len(kinds) > 1:
            raise Unsupported(f"{where}: taper on a sketch of several shapes")
        else:
            self.emit(n, f"extrude({self.profile(op['sketch'], where)}, {length}{taper})")

    def revolve(self, n, op, where):
        self.only(op, {"sketch", "axis", "angle", "origin"}, where)
        axis = str(op.get("axis")).upper()
        about = _vec(op.get("origin", [0, 0, 0]), where)
        args = [self.profile(op.get("sketch"), where)] + ([] if axis == "Z" else [f"axis={axis}"])
        if op.get("angle", 360) != 360:
            args.append(f"angle={value(op['angle'], where)}")
        if not all(_is_zero(c) for c in about):
            args.append(f"about=[{', '.join(about)}]")
        self.emit(n, f"revolve({', '.join(args)})")

    def sweep(self, n, op, where):
        self.only(op, {"profile", "path"}, where)
        points = ", ".join(f"[{', '.join(_vec(p, where))}]" for p in op.get("path") or [])
        self.emit(n, f"sweep({self.profile(op.get('profile'), where)}, path=[{points}])")

    def loft(self, n, op, where):
        self.only(op, {"profiles", "ruled"}, where)
        for p in op.get("profiles") or []:
            if len(self.sketch(p, where)["shapes"]) != 1:
                raise Unsupported(f"{where}: loft of a sketch of several shapes")
        self.emit(n, f"loft({', '.join(self.profile(p, where) for p in op.get('profiles') or [])}{', ruled=True' if op.get('ruled') else ''})")

    # -- patterns: the YAML names every copy (holes_0, holes_1, ...), the language makes one piece
    def pattern_source(self, op, where) -> str:
        kind, src = op.get("pattern"), self.ref(op.get("input"), where)
        count, spacing = op.get("count"), op.get("spacing")
        if kind == "linear":
            self.only(op, {"pattern", "input", "count", "spacing", "start_offset"}, where)
            src = self.moved(src, _vec(op.get("start_offset", [0, 0, 0]), where))
            return self.row(src, value(count, where), _vec(spacing, where), where)
        if kind == "circular":
            self.only(op, {"pattern", "input", "count", "axis", "center", "radius", "start_angle", "end_angle"}, where)
            axis = op.get("axis")
            if axis not in AXIS_WORD or op.get("start_angle", 0) != 0 or op.get("end_angle", 360) != 360:
                raise Unsupported(f"{where}: circular pattern about {axis!r}, or over part of a circle")
            if op.get("radius") is not None:
                src = f"move({src}, toward={'back' if axis == 'X' else 'right'}, by={value(op['radius'], where)})"
            centre = _vec(op.get("center"), where)
            args = [src, f"count={value(count, where)}"]
            if not all(_is_zero(c) for c in centre):
                args.append(f"center=[{', '.join(centre)}]")
            if axis != "Z":
                args.append(f"along={AXIS_WORD[axis]}")
            return f"ring({', '.join(args)})"
        if kind == "grid":
            self.only(op, {"pattern", "input", "count", "spacing", "count_x", "count_y", "spacing_x", "spacing_y", "spacing_z",
                           "start_offset"}, where)
            nx, ny = count if isinstance(count, list) else (op.get("count_x"), op.get("count_y"))
            step = _vec(spacing if spacing is not None else [op.get("spacing_x"), op.get("spacing_y"), op.get("spacing_z", 0)], where)
            zero = Expr("0")
            src = self.moved(src, [_add(a, b) for a, b in zip(_vec(op.get("start_offset", [0, 0, 0]), where), [zero, zero, step[2]])])
            line = self.row(src, value(nx, where), [step[0], zero, zero], where)
            return self.row(line, value(ny, where), [zero, step[1], zero], where)
        raise Unsupported(f"{where}: pattern {kind!r}")

    def row(self, src, count, spacing, where) -> str:
        along = [k for k in range(3) if not _is_zero(spacing[k])]
        if len(along) != 1:
            raise Unsupported(f"{where}: a row along {len(along)} axes at once")
        k, n = along[0], _num(spacing[along[0]])
        word, by = (MOVE_WORDS[k][1], _neg(spacing[k])) if n is not None and n < 0 else (MOVE_WORDS[k][0], spacing[k])
        return f"row({src}, count={count}, spacing={by}" + ("" if word == "right" else f", toward={word}") + ")"

    def count_of(self, op) -> Optional[int]:
        """How many copies, when that can be read without evaluating anything."""
        count = op.get("count")
        m = EXPR.match(count.strip()) if isinstance(count, str) else None
        if m:
            count = (self.d.get("parameters") or {}).get(m.group(1).strip())
        return count if isinstance(count, int) else None

    def pattern(self, name, where) -> str:
        """The whole pattern as one piece, written the first time it is used."""
        if name not in self.patterns:
            raise Unsupported(f"{where}: {name!r} is not a pattern defined above")
        op, at = self.patterns[name]
        if name not in self.names:
            self.emit(name, self.pattern_source(op, at))
        return name

    def one_copy(self, name, where) -> Optional[str]:
        """`holes_2`: one copy of a linear pattern, as a piece of its own."""
        m = re.fullmatch(r"(.+)_(\d+)", name)
        base = m and self.renamed.get(m[1], m[1])
        if not m or base not in self.patterns:
            return None
        op, at = self.patterns[base]
        if op.get("pattern") != "linear":
            raise Unsupported(f"{where}: one copy ({name}) of a {op.get('pattern')} pattern")
        start, step = _vec(op.get("start_offset", [0, 0, 0]), at), _vec(op.get("spacing"), at)
        i = int(m[2])
        by = [_add(a, Expr("0") if i == 0 or _is_zero(b) else b if i == 1 else
                   Expr(_fmt(i * _num(b))) if _num(b) is not None else Expr(f"{i} * {b}")) for a, b in zip(start, step)]
        self.emit(name, self.moved(self.ref(op.get("input"), at), by))
        return name

    def inputs(self, items, where) -> List[str]:
        """Boolean inputs; the copies of a pattern listed one by one become the pattern."""
        items, out = list(items or []), []
        for base, (op, _) in self.patterns.items():
            was = next((k for k, v in self.renamed.items() if v == base), base)
            copies = [f"{was}_{i}" for i in range(self.count_of(op) or 0)]
            if len(copies) > 1 and all(c in items for c in copies):
                at = items.index(copies[0])
                items = [x for x in items if x not in copies]
                items.insert(at, {"pattern": was})
        for item in items:
            if isinstance(item, dict):
                if set(item) != {"pattern"}:
                    raise Unsupported(f"{where}: input {item!r}")
                out.append(self.pattern(self.renamed.get(item["pattern"], item["pattern"]), where))
            else:
                out.append(self.ref(item, where))
        return out

    # -- finishing
    def finishing(self, n, op, where):
        kind, src = op.get("finish"), self.ref(op.get("input"), where)
        if kind == "shell":
            self.only(op, {"finish", "input", "thickness", "faces"}, where)
            side = EDGE_WORDS.get(op.get("faces")) if op.get("faces") else None
            if op.get("faces") and side not in {w for pair in MOVE_WORDS for w in pair}:
                raise Unsupported(f"{where}: shell faces {op['faces']!r}")
            self.emit(n, f"shell({src}, t={value(op.get('thickness'), where)}" + (f", open=[{side}])" if side else ")"))
            return
        size = {"fillet": ("radius", "r"), "chamfer": ("length", "d")}.get(kind)
        if size is None:
            raise Unsupported(f"{where}: finish {kind!r}")
        self.only(op, {"finish", "input", "edges", size[0]}, where)
        edges = op.get("edges", "all")
        if isinstance(edges, dict) and len(edges) == 1:
            (how, what), = edges.items()
            edges = EDGE_WORDS.get({"direction": f">{what}", "parallel_to": f"|{what}", "selector": what}.get(how))
        if not isinstance(edges, str):
            raise Unsupported(f"{where}: edges {op.get('edges')!r}")
        self.emit(n, f"{kind}({src}, {size[1]}={value(op.get(size[0]), where)}" + (")" if edges == "all" else f", edges={edges})"))

    @staticmethod
    def only(op, allowed, where):
        extra = set(op) - allowed - {"type", "color", "material", "appearance", "metadata"}
        if extra:
            raise Unsupported(f"{where}: keys {sorted(extra)}")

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
        elif kind == "pattern":
            self.patterns[n] = (op, where)
        elif kind in ("extrude", "revolve", "sweep", "loft", "finishing"):
            getattr(self, kind)(n, op, where)
        else:
            raise Unsupported(f"{where}: operation type {kind!r}")

    def ref(self, name, where) -> str:
        name = self.renamed.get(name, name) if isinstance(name, str) else name
        if isinstance(name, str) and name in self.patterns:
            return self.pattern(name, where)
        if isinstance(name, str) and name not in self.names and self.one_copy(name, where):
            return name
        if not isinstance(name, str) or name not in self.names:
            raise Unsupported(f"{where}: input {name!r} is not defined above")
        return name

    def boolean(self, n, op, where):
        extra = set(op) - {"type", "operation", "base", "subtract", "inputs", "color", "material", "appearance"}
        if extra:
            raise Unsupported(f"{where}: keys {sorted(extra)}")
        kind = op.get("operation")
        if kind == "difference":
            terms = [self.ref(op["base"], where)] + self.inputs(op.get("subtract"), where)
            self.emit(n, " - ".join(terms))
        elif kind in ("union", "intersection"):
            terms = self.inputs(op.get("inputs"), where)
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
                src = self.move_to(src, arg, w) if isinstance(arg, (dict, str)) else self.moved(src, _vec(arg, w))
            elif kind == "rotate":
                src = self.rotate(src, arg, w)
            else:
                raise Unsupported(f"{w}: transform {kind!r}")
        self.emit(n, src)

    @staticmethod
    def moved(src, by) -> str:
        for k, comp in enumerate(by):
            if _is_zero(comp):
                continue
            pos, negw = MOVE_WORDS[k]
            nv = _num(comp)
            word, by_ = (negw, _neg(comp)) if nv is not None and nv < 0 else (pos, comp)
            src = f"move({src}, toward={word}, by={by_})"
        return src

    def move_to(self, src, target, where) -> str:
        """translate: {to: point or part.face_x, offset:} puts the piece's centre there."""
        spec = target if isinstance(target, dict) else {"to": target}
        if set(spec) - {"to", "offset"} or "to" not in spec:
            raise Unsupported(f"{where}: {target!r}")
        to, offset = spec["to"], _vec(spec.get("offset", [0, 0, 0]), where)
        if isinstance(to, list):
            at = _vec(to, where)
        else:
            part, _, face = str(to).rpartition(".")
            if face not in FACE_SIDE and face != "center":
                raise Unsupported(f"{where}: move to {to!r}")
            on = self.ref(part, where)
            at = [Expr(f"{on}.{w}") for w in CENTRE_WORDS]
            if face in FACE_SIDE:
                k, side = FACE_SIDE[face]
                at[k] = Expr(f"{on}.{side}")
        at = [_add(a, o) for a, o in zip(at, offset)]
        return f"place({src}, {', '.join(f'{w}={v}' for w, v in zip(CENTRE_WORDS, at))})"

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
        if set(ex) - {"default_part"} - UNREAD_EXPORT if isinstance(ex, dict) else True:
            raise Unsupported(f"export {ex!r}")
        dropped = sorted(set(ex) & UNREAD_EXPORT)
        if dropped:
            self.notes.append(f"Not carried over from the YAML's export:, where nothing read it: {', '.join(dropped)}")
        if default:
            color = self.color_of(default)
            made = (self.d.get("operations") or {}).get(default) or (self.d.get("parts") or {}).get(default) or {}
            lost = sorted({"material", "appearance"} & set(made))
            if lost:
                self.notes.append(f"Not carried over from {default}: {', '.join(lost)}")
            self.lines.append(f"export({self.ref(default, 'export.default_part')}{f', color={color}' if color else ''})")

    def color_of(self, name) -> Optional[str]:
        """The colour a part ends up with: its own, or that of what it was made from."""
        for _ in range(100):
            made = (self.d.get("operations") or {}).get(name) or (self.d.get("parts") or {}).get(name)
            if not isinstance(made, dict):
                return None
            color = made.get("color")
            if isinstance(color, str):
                color = (self.d.get("colors") or {}).get(color, color)
                color = color.get("value") if isinstance(color, dict) else color
            if isinstance(color, str) and "${" not in color:
                return f'"{color}"'
            if isinstance(color, list) and all(_num(c) is not None for c in color):
                return f"[{', '.join(_fmt(float(c)) for c in color)}]"
            if color is not None:
                raise Unsupported(f"{name}: color {color!r}")
            inputs = made.get("inputs") or [None]
            name = made.get("base") or made.get("input") or (inputs[0] if isinstance(inputs[0], str) else None)
        return None

    def expect(self):
        ex = self.d.get("expect")
        if not ex:
            return
        extra = set(ex) - {"final", "volume", "bbox", "components", "watertight", "tol", "thickness", "relations", "no_overlap"}
        if extra:
            raise Unsupported(f"expect keys {sorted(extra)}")
        target = self.ref(ex.get("final") or (self.d.get("export") or {}).get("default_part"), "expect.final")
        self.lines += self.oracle
        value = self.literal                # a check that repeats the model's formulas agrees with its mistakes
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
        if "thickness" in ex:
            kw.append(f"thickness_min={value(ex['thickness'].get('min'), 'expect.thickness')}")
        self.lines.append(f"expect({target}, {', '.join(kw)})")
        for relation in ex.get("relations") or []:
            self.lines.append(f"expect({self.relation(relation)})")
        for a, b in ex.get("no_overlap") or []:
            self.lines.append(f"expect(no_overlap({self.ref(a, 'expect.no_overlap')}, {self.ref(b, 'expect.no_overlap')}))")

    def literal(self, v, where: str) -> Expr:
        """A checked number written out, worked out from the parameters when the YAML had a formula."""
        source = value(v, where)
        if not isinstance(v, str) or "${" not in v:
            return source
        if self._values is None:
            self._values = {}
            for k, p in (self.d.get("parameters") or {}).items():
                self._values[k] = self.work_out(p, where)
        return Expr(_fmt(round(self.work_out(v, where), 6)))

    def work_out(self, v, where):
        m = EXPR.match(v.strip()) if isinstance(v, str) else None
        if not m:
            return v
        try:
            return simple_eval(m.group(1), names=self._values, functions=MATH)
        except Exception as e:
            raise Unsupported(f"{where}: cannot work out {v!r} ({e})")

    def relation(self, r) -> str:
        where = "expect.relations"
        kind = next((k for k in ("coaxial", "flush", "clearance") if k in r), None)
        if kind is None or set(r) - {kind, "gap", "min", "max"}:
            raise Unsupported(f"{where}: {r!r}")
        a, b = (self.ref(x if kind == "clearance" else str(x).rpartition(".")[0], where) for x in r[kind])
        if kind == "coaxial":
            return f"coaxial({a}, {b})"
        if kind == "flush":
            if r.get("gap", 0) == 0:
                return f"touching({a}, {b})"
            return f"clearance({a}, {b}), min={value(r['gap'], where)}, max={value(r['gap'], where)}"
        return f"clearance({a}, {b}), " + ", ".join(f"{k}={value(r[k], where)}" for k in ("min", "max") if k in r)


def convert_text(text: str, path: str = "<yaml>") -> Tuple[str, Dict[str, str]]:
    """(language source, {YAML name: language name} for names renamed off built-in words)."""
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise Unsupported(f"{path}: not a YAML mapping")
    conv = _Converter(data, path, text)
    return conv.run(), dict(conv.renamed)


def convert_file(path) -> Tuple[str, Dict[str, str]]:
    return convert_text(Path(path).read_text(encoding="utf-8"), str(path))
