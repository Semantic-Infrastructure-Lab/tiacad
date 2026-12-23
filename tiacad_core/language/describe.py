"""`tiacad describe`: a piece in words, for a writer who cannot judge a render (TCAD-41).

Answers as text what writing a model otherwise takes throwaway scripts for: where a piece's sides
are, its size, marks and volume; how each step of its join changed it (what a cutter removed and
which sides of the part it reached, what an addition added and whether it touches the rest); and
whether it touches, overlaps or clears the model's other exported pieces.

The join steps catch mistakes no contract was written for: a cutter that removes nothing, an
addition that lies inside what is already there, a piece that floats clear of the rest.
TIACAD_LANGUAGE_V2.md section 8 item 1.
"""

import ast
from typing import Any, Dict, List, Optional

import cadquery as cq

from ..utils.geometry import exact_bounding_box
from .evaluator import BB, ModelError, Piece, run
from .features import find_cylinders, find_holes

SIDES = ("left", "right", "front", "back", "bottom", "top")
_EPS = 1e-6


def _r(v: float) -> float:
    return round(v, 3) + 0.0                  # +0.0 turns -0.0 into 0.0


def _box(shape) -> Dict[str, float]:
    b = exact_bounding_box(shape)
    return {k: _r(getattr(b, BB[k])) for k in (*SIDES, "width", "depth", "height")}


def _solids(shape) -> List[cq.Solid]:
    return list(shape.Solids())


def _volume(shape) -> float:
    return sum(s.Volume() for s in _solids(shape))


def _bool(a, b, op):
    """A boolean on raw shapes that returns None for an empty result instead of raising."""
    wa, wb = cq.Workplane().add(a), cq.Workplane().add(b)
    out = {"-": wa.cut, "+": wa.union, "&": wa.intersect}[op](wb).vals()
    shape = out[0] if len(out) == 1 else cq.Compound.makeCompound(out)
    return shape if _solids(shape) else None


def _reached(region, of) -> List[str]:
    """The sides of `of`'s bounding box that `region` reaches."""
    r, o = exact_bounding_box(region), exact_bounding_box(of)
    return [side for side in SIDES if abs(getattr(r, BB[side]) - getattr(o, BB[side])) < 1e-4]


def _chain(node):
    """`a - b + c` as [(None, a), ('-', b), ('+', c)]; any other expression is one term."""
    ops = {ast.Sub: "-", ast.Add: "+", ast.BitAnd: "&"}
    steps = []
    while isinstance(node, ast.BinOp) and type(node.op) in ops:
        steps.append((ops[type(node.op)], node.right))
        node = node.left
    steps.append((None, node))
    return steps[::-1]


def _step(op, acc, term, label) -> Dict[str, Any]:
    entry: Dict[str, Any] = {"op": op, "term": label}
    if op == "-":
        removed = _bool(acc, term, "&")
        if removed is None:
            gap = acc.distance(term)
            entry.update(volume=0.0, note=f"removes nothing: {label} does not reach the part"
                                          + (f" ({_r(gap)} mm away)" if gap > _EPS else " (it only touches)"))
        else:
            entry.update(volume=_r(_volume(removed)), region=_box(removed), reaches=_reached(removed, acc))
            after = _bool(acc, term, "-")
            if after is not None and any(len(sol.Shells()) > 1 for sol in _solids(after)):
                entry["note"] = (f"leaves a closed void: {label} is entirely inside the part, so nothing "
                                 f"opens it to the outside")
    elif op == "+":
        added = _bool(term, acc, "-")
        gap = acc.distance(term)
        entry.update(volume=_r(_volume(added)) if added is not None else 0.0)
        if added is None:
            entry["note"] = f"adds nothing: {label} lies inside the part already"
        else:
            entry["region"] = _box(added)
            if gap > _EPS:
                entry["note"] = f"floats: {label} is {_r(gap)} mm from the rest, so the result is in pieces"
    else:
        kept = _bool(acc, term, "&")
        entry.update(volume=_r(_volume(kept)) if kept is not None else 0.0)
    return entry


def _within(inner, outer) -> bool:
    """`outer` covers all of `inner`. The boxes decide most pairs without a boolean."""
    i, o = exact_bounding_box(inner), exact_bounding_box(outer)
    if any(getattr(i, k + "min") < getattr(o, k + "min") - _EPS or getattr(i, k + "max") > getattr(o, k + "max") + _EPS
           for k in "xyz"):
        return False
    return _bool(inner, outer, "-") is None


def _additions(node, nodes) -> List[ast.AST]:
    """The terms joined with + to make this expression, following a name it starts from back to its own join."""
    chain = _chain(node)
    first = chain[0][1]
    found = _additions(nodes[first.id], nodes) if isinstance(first, ast.Name) and first.id in nodes else []
    if len(chain) > 1 and chain[1][0] == "+":
        found.append(first)
    return found + [term for op, term in chain if op == "+"]


def lost_additions(env) -> List[str]:
    """Pieces added with + that a later - removes whole: `body + rim - cavity` where the cavity covers the rim."""
    nodes, ev, messages = env["__nodes__"], env["__eval__"], []
    for name, node in nodes.items():
        if not isinstance(env[name], Piece):
            continue
        chain = _chain(node)
        added = _additions(chain[0][1], nodes)
        if len(chain) > 1 and chain[1][0] == "+":
            added.append(chain[0][1])
        for op, term in chain[1:]:
            if op == "+":
                added.append(term)
            elif op == "-":
                cutter = ev(term)
                for piece in added:
                    if _within(ev(piece).shape, cutter.shape):
                        messages.append(f"line {env['__lines__'][name]} ({name}): '- {ast.unparse(term)}' removes all of "
                                        f"{ast.unparse(piece)}, which was added before it; cut first, then add")
    return messages


def idle_steps(env) -> List[str]:
    """Join steps that change nothing: a cutter that misses the part, an addition already inside it."""
    nodes, ev, messages = env["__nodes__"], env["__eval__"], []
    for name, node in nodes.items():
        chain = _chain(node)
        if not isinstance(env[name], Piece) or len(chain) < 2:
            continue
        part = ev(chain[0][1])
        for op, term in chain[1:]:
            piece = ev(term)
            where = f"line {env['__lines__'][name]} ({name})"
            if op == "-" and _bool(part.shape, piece.shape, "&") is None:
                messages.append(f"{where}: '- {ast.unparse(term)}' removes nothing; it does not reach the part")
            elif op == "+" and _within(piece.shape, part.shape):
                messages.append(f"{where}: '+ {ast.unparse(term)}' adds nothing; it is inside the part already")
            part = part - piece if op == "-" else part + piece if op == "+" else part & piece
    return messages


def _lineage(deps: Dict[str, List[str]], name: str) -> set:
    """Every piece `name` is built from, and every piece built from it."""
    def closure(start, edges):
        seen, todo = set(), [start]
        while todo:
            for nxt in edges.get(todo.pop(), ()):
                if nxt not in seen:
                    seen.add(nxt)
                    todo.append(nxt)
        return seen
    users: Dict[str, List[str]] = {}
    for piece, inputs in deps.items():
        for i in inputs:
            users.setdefault(i, []).append(piece)
    return closure(name, deps) | closure(name, users)


def describe(path, name: str, overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """A dict describing piece `name` of the language model at `path` (see format_description)."""
    env, exports = run(str(path), overrides)
    piece = env.get(name)
    if not isinstance(piece, Piece):
        pieces = sorted(k for k, v in env.items() if isinstance(v, Piece) and not k.startswith("__"))
        what = "no name" if piece is None else "not a piece"
        raise ModelError(f"{path}: '{name}' is {what}; pieces are {', '.join(pieces)}")
    shape, ev, node = piece.shape, env["__eval__"], env["__nodes__"][name]
    box = _box(shape)
    centre = exact_bounding_box(shape).center
    out: Dict[str, Any] = {
        "name": name,
        "line": env["__lines__"][name],
        "source": ast.unparse(node),
        "sides": {k: box[k] for k in SIDES},
        "size": {k: box[k] for k in ("width", "depth", "height")},
        "center": [_r(centre.x), _r(centre.y), _r(centre.z)],
        "volume": _r(_volume(shape)),
        "solids": len(_solids(shape)),
        "valid": shape.isValid(),
        "marks": {k: [_r(c) for c in piece.mark(k)] for k in sorted(piece.marks)},
        "steps": [],
        "neighbours": [],
        "lost": [m for m in lost_additions(env) if f"({name})" in m],
        "holes": [h.describe() for h in find_holes(shape)],
        "cylinders": [c.describe() for c in find_cylinders(shape)],
    }

    chain = _chain(node)
    if len(chain) > 1:
        acc = ev(chain[0][1]).shape
        out["steps"].append({"op": None, "term": ast.unparse(chain[0][1]), "volume": _r(_volume(acc))})
        for op, term_node in chain[1:]:
            term = ev(term_node).shape
            out["steps"].append(_step(op, acc, term, ast.unparse(term_node)))
            acc = _bool(acc, term, op) or acc

    related = _lineage(env["__deps__"], name)
    for other_name, other, _opts in exports:
        if other_name == name or other_name in related or not isinstance(other, Piece):
            continue                # a piece built from this one (or this from it) overlaps it by definition
        common = _bool(shape, other.shape, "&")
        if common is not None:
            out["neighbours"].append({"piece": other_name, "relation": "overlaps", "volume": _r(_volume(common))})
        else:
            gap = shape.distance(other.shape)
            out["neighbours"].append({"piece": other_name, "relation": "touches" if gap < _EPS else "clear",
                                      "distance": _r(gap)})
    return out


def _span(region, axis_lo, axis_hi):
    lo, hi = region[axis_lo], region[axis_hi]
    return f"{lo:g}" if abs(hi - lo) < _EPS else f"{lo:g} to {hi:g}"


def format_description(d: Dict[str, Any]) -> str:
    s, z = d["sides"], d["size"]
    lines = [
        f"{d['name']}  (line {d['line']}: {d['name']} = {d['source']})",
        f"  size     width {z['width']:g}  depth {z['depth']:g}  height {z['height']:g}",
        "  sides    " + "  ".join(f"{k} {s[k]:g}" for k in SIDES),
        f"  centre   [{', '.join(f'{c:g}' for c in d['center'])}]",
        f"  volume   {d['volume']:,.3f} mm^3   solids {d['solids']}   " + ("valid" if d["valid"] else "NOT VALID"),
    ]
    if d["marks"]:
        lines.append("  marks    " + "  ".join(f"{k} [{', '.join(f'{c:g}' for c in p)}]" for k, p in d["marks"].items()))
    for title, key in (("holes", "holes"), ("rounds", "cylinders")):
        for i, h in enumerate(d.get(key, [])):
            lines.append((f"  {title:<9}" if i == 0 else "           ") + h)
    if d["steps"]:
        lines.append("  built from:")
        for st in d["steps"]:
            if st["op"] is None:
                lines.append(f"    {st['term']}  ({st['volume']:,.3f} mm^3)")
                continue
            verb = {"-": "removes", "+": "adds", "&": "keeps"}[st["op"]]
            text = f"    {st['op']} {st['term']}: {verb} {st['volume']:,.3f} mm^3"
            if "region" in st:
                r = st["region"]
                text += (f" at x {_span(r, 'left', 'right')}, y {_span(r, 'front', 'back')},"
                         f" z {_span(r, 'bottom', 'top')}")
            if st.get("reaches"):
                text += f", reaching the part's {', '.join(st['reaches'])}"
            elif st["op"] == "-" and "region" in st and "note" not in st:
                text += ", opening through a face inside the part's outline (no side of its box)"
            lines.append(text)
            if "note" in st:
                lines.append(f"      ! {st['note']}")
    lines += [f"  ! {message}" for message in d["lost"]]
    for n in d["neighbours"]:
        if n["relation"] == "overlaps":
            lines.append(f"  overlaps {n['piece']} by {n['volume']:,.3f} mm^3")
        elif n["relation"] == "touches":
            lines.append(f"  touches  {n['piece']}")
        else:
            lines.append(f"  clear of {n['piece']} by {n['distance']:g} mm")
    return "\n".join(lines)
