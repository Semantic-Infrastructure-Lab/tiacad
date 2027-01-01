"""The TiaCAD language front end: a model file in, a TiaCADDocument out.

    from tiacad_core.language import build_document
    doc = build_document("tray.tiacad", param_overrides={"number": 50})

Every named piece becomes a Part, so `-p NAME`, `measure` and renders work on any name. The
first `export(...)` names the default part; colours and materials go into Part metadata, where
the 3MF exporter reads them. Spec: docs/architecture/TIACAD_LANGUAGE_SPEC.md.
"""

import ast
from pathlib import Path
from typing import Any, Dict, Optional

import cadquery as cq

from ..document import TiaCADDocument
from ..geometry import get_default_backend
from ..part import Part, PartRegistry
from .describe import idle_steps, lost_additions
from .evaluator import V1_BOUNDS, ModelError, Piece, Relation, no_overlap, run

__all__ = ["build_document", "ModelError"]


def _appearance(opts: Dict[str, Any], where: str) -> Dict[str, Any]:
    """export(..., color=, material=) -> the Part metadata keys the 3MF exporter reads."""
    from ..parser.color_parser import ColorParser, ColorParseError   # moves out of parser/ in phase 6
    meta: Dict[str, Any] = {}
    parser = ColorParser()
    if "material" in opts:
        try:
            material = parser.material_library.get(opts["material"])
        except Exception as e:
            raise ModelError(f"{where}: unknown material {opts['material']!r} ({e})")
        meta["material"] = opts["material"]
        meta["color"] = (*material.color, 1.0)
    if "color" in opts:
        try:
            meta["color"] = parser.parse(opts["color"]).to_rgba()
        except ColorParseError as e:
            raise ModelError(f"{where}: {e}")
    return meta


# A side word checks where that side of the piece is (expect(arm, top=54.58)): a part turned the
# wrong way keeps its size, volume and relations, so only a position can catch it (V2 section 3.8).
SIDE_CHECKS = {"left", "right", "front", "back", "bottom", "top", "cx", "cy", "cz"}
PIECE_CHECKS = {"volume", "volume_tol", "bbox", "solids", "watertight", "thickness_min", "tol"} | SIDE_CHECKS
RELATION_CHECKS = {"clearance": {"min", "max", "tol"}, "coaxial": {"tol"}, "no_overlap": {"tol"},
                   "touching": {"tol"}, "holes_in": set(), "cylinders_in": set()}     # these take their options in the call


def _solids_spec(value, where):
    """solids=N, or solids=[lo, hi] for a piece whose count varies with a parameter (a number's digits)."""
    ok_int = lambda v: isinstance(v, int) and not isinstance(v, bool) and v >= 1
    if ok_int(value):
        return value
    if isinstance(value, list) and len(value) == 2 and all(ok_int(v) for v in value) and value[0] <= value[1]:
        return list(value)
    raise ModelError(f"{where}: solids= takes a count such as 1, or a range such as [1, 3]; got {value!r}")


def _default_entries(exported, explicit, lines):
    """Checks every exported piece gets with no expect(): a valid solid, volume above zero, no
    membrane or slit thinner than 0.05 mm, and one solid unless an expect() gives solids= (V2 R10)."""
    with_solids = {e["final"] for e in explicit if "solids" in e}
    return [{"final": name, "line": lines.get(name), "defaults": True, "one_solid": name not in with_solids}
            for name in exported]


def _overlap_entries(path, exports, lines):
    """Two exported pieces may touch, never share volume: both would be printed in the same place.
    export(..., may_overlap=[["screw", "plate"]]) declares a pair that is meant to (spec section 12)."""
    names = [name for name, _, _ in exports]
    allowed = set()
    for name, _, opts in exports:
        for pair in opts.get("may_overlap", []):
            if not isinstance(pair, (list, tuple)) or len(pair) != 2 or not set(pair) <= set(names):
                raise ModelError(f"{path}:{lines[name]}: may_overlap= takes pairs of exported names, "
                                 f'such as [["screw", "plate"]]; got {pair!r} (exports: {names})')
            allowed.add(frozenset(pair))
    entries = []
    for i, (a, piece_a, _) in enumerate(exports):
        for b, piece_b, _ in exports[i + 1:]:
            if frozenset((a, b)) not in allowed:
                relation = no_overlap(piece_a, piece_b)
                entries.append({"relation": "no_overlap", "measure": relation.measure, "where": relation.where, "tol": 0.01,
                                "line": lines[b], "label": f"exports {a} and {b} (meant? may_overlap=[[\"{a}\", \"{b}\"]])"})
    return entries


def _contract_entries(path, checks, registry):
    """expect(...) statements -> the entries testing/contracts.py checks (spec section 13)."""
    entries = []
    for line, label, value, kw in checks:
        where = f"{path}:{line}"
        if isinstance(value, Relation):
            allowed = RELATION_CHECKS[value.kind]
            bad = set(kw) - allowed
            if bad:
                raise ModelError(f"{where}: expect({value.kind}(...)) has no '{sorted(bad)[0]}'" + (f"; it takes {', '.join(sorted(allowed))}"
                                 if allowed else f"; write it inside: {value.kind}(..., {sorted(bad)[0]}=)"))
            if value.kind == "clearance" and not ({"min", "max"} & set(kw)):
                raise ModelError(f"{where}: expect(clearance(...)) needs min= and/or max=")
            entries.append({"relation": value.kind, "measure": value.measure, "where": value.where, "line": line, "label": label, **kw})
            continue
        if isinstance(value, str): raise ModelError(f"{where}: expect() takes the piece itself; write {value} without quotes")
        if not isinstance(value, Piece) or label not in registry:
            raise ModelError(f"{where}: expect() checks a named piece or a relation such as clearance(a, b)")
        if not kw:
            raise ModelError(f"{where}: expect({label}) checks nothing; add bbox=, solids=, volume=, a side such as top=, ...")
        bad = set(kw) - PIECE_CHECKS
        if bad:
            near = {"manifold": "watertight", "tolerance": "tol", "minimum_thickness": "thickness_min", "wall": "thickness_min", "components": "solids", "thickness": "thickness_min", "size": "bbox", **V1_BOUNDS}
            hint = "".join(f"; write {near[b]}=" for b in bad if b in near)
            if bad & {"width", "depth", "height"}: hint += "; write bbox=[width, depth, height]"
            if "holes" in bad: hint += f"; write expect(holes_in({label}, d=, count=))"
            raise ModelError(f"{where}: expect() has no '{sorted(bad)[0]}'{hint or '; it takes ' + ', '.join(sorted(PIECE_CHECKS))}")
        size = kw.get("bbox", [0, 0, 0])
        if not isinstance(size, (list, tuple)) or len(size) != 3 or not all(isinstance(v, (int, float)) for v in size):
            raise ModelError(f"{where}: bbox= takes three numbers [width, depth, height]; got {size!r}")
        entry = {"final": label, "line": line}
        for key in ("volume", "bbox", "watertight"):
            if key in kw:
                entry[key] = kw[key]
        if "solids" in kw:
            entry["solids"] = _solids_spec(kw["solids"], where)
        if "thickness_min" in kw:
            entry["thickness"] = {"min": kw["thickness_min"]}
        if "tol" in kw:
            entry["tol"] = {"length": kw["tol"]}
        if "volume_tol" in kw:
            allowed = kw["volume_tol"]
            if "volume" not in kw:
                raise ModelError(f"{where}: volume_tol= says how far volume= may be off; give volume= too")
            if not isinstance(allowed, (int, float)) or isinstance(allowed, bool) or allowed <= 0:
                raise ModelError(f"{where}: volume_tol= is a number of mm^3 above 0; got {allowed!r}")
            entry.setdefault("tol", {})["volume"] = allowed
        sides = {k: kw[k] for k in sorted(SIDE_CHECKS & set(kw))}
        if sides:
            entry["sides"] = sides
        entries.append(entry)
    return entries


EXPORT_OPTIONS = {"color", "material", "may_overlap"}


def _made_by(node) -> str:
    """What a piece's expression does last, for listings: box, fillet, join, or the component it came from."""
    if isinstance(node, ast.BinOp):
        return "join"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return node.func.id
    return "use" if isinstance(node, ast.Attribute) else "piece"


def _self_fulfilling(env) -> list:
    """expect() numbers taken from the model's own names: the check moves with the mistake it should catch (TCAD-12)."""
    return [f"line {line}: this expect() takes its numbers from {', '.join(names)}, so it passes whatever "
            f"{'they are' if len(names) > 1 else 'it is'}; write the numbers out"
            for line, names in env["__check_reads__"].items() if names]


def build_document(path, param_overrides: Optional[Dict[str, Any]] = None) -> TiaCADDocument:
    path = str(path)
    env, exports = run(path, param_overrides)
    backend = get_default_backend()
    lines = env["__lines__"]

    registry = PartRegistry()
    for name, value in env.items():
        if isinstance(value, Piece) and not name.startswith("__"):
            registry.add(Part(name, cq.Workplane().add(value.shape), backend=backend,
                              metadata={"source_line": lines.get(name), "operation_type": _made_by(env["__nodes__"][name])}))

    exported = []
    for name, _piece, opts in exports:
        where = f"{path}:{env['__export_lines__'][name]}: export({name})"
        unknown = set(opts) - EXPORT_OPTIONS
        if unknown:
            raise ModelError(f"{where} has no '{sorted(unknown)[0]}'; it takes {', '.join(sorted(EXPORT_OPTIONS))}")
        registry.get(name).metadata.update(_appearance(opts, where))
        exported.append(name)
    if not exported and registry.list_parts():
        exported = [registry.list_parts()[-1]]     # no export(): the last piece, as a sketch file would

    entries = _contract_entries(path, env["__checks__"], registry)
    parameters = {k: v for k, v in env.items()
                  if not k.startswith("__") and isinstance(v, (int, float, str)) and not isinstance(v, bool)}
    dependencies = {name: [d for d in deps if isinstance(env.get(d), Piece)]
                    for name, deps in env["__deps__"].items() if isinstance(env.get(name), Piece)}
    metadata = {"name": Path(path).stem, "format": "tiacad"}
    if env.get("__description__"):
        metadata["description"] = env["__description__"]

    return TiaCADDocument(
        metadata=metadata,
        parameters=parameters,
        parts=registry,
        export_config={"default_part": exported[0], "exports": exported} if exported else {},
        expect=entries + _default_entries(exported, entries, lines) + _overlap_entries(path, exports, env["__export_lines__"]),
        file_path=path,
        dependencies=dependencies,
        read_names=env["__read__"],
        sources={name: {"line": lines[name], "source": ast.unparse(node), "inputs": env["__deps__"][name]}
                 for name, node in env["__nodes__"].items()},
        evaluate=lambda text: env["__eval__"](ast.parse(text, mode="eval").body),
        model_warnings=lambda: lost_additions(env) + idle_steps(env) + _self_fulfilling(env),
    )
