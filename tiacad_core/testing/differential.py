"""
Differential (kernel-vs-kernel) geometry testing.

TiaCAD's production geometry runs entirely on CadQuery/OCCT. Every other
oracle in the validation ladder (analytic formulas, embedded ``expect:``
contracts, golden STEP topology signatures, visual review) still measures
*that same kernel's* output — none of them can catch a bug in OCCT's own
volume/boolean computation, only bugs in how TiaCAD drives it.

This module builds a second, independent interpretation of a trust model's
declarative ``parts:``/``operations:`` graph using `manifold3d
<https://github.com/elalish/manifold>`_ — a mesh-based CSG kernel with no
code in common with OCCT (it's the same engine modern OpenSCAD uses as its
default backend). Comparing its volume/bbox against CadQuery's for the same
model is a genuine cross-kernel check, not just a plumbing exercise.

Coverage is deliberately narrow: only primitives (box/cylinder/sphere/cone),
boolean ops (union/difference/intersection), plain-vector `translate`
transforms, and `linear`/`circular` patterns (circular restricted to a
cardinal X/Y/Z axis — see ``_resolve_cardinal_axis``) have an independent
manifold3d implementation below. Anything else in a model's dependency
graph (grid patterns, sketches, loft/sweep/revolve, fillet/chamfer,
spatial-reference transforms) makes it ineligible — :func:`differential_check`
reports that explicitly rather than silently skipping or approximating.

The above is the YAML half, and goes when YAML does. Models in the TiaCAD language are rebuilt by
:mod:`differential_language`; :func:`check_pieces` compares every named piece of one.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from ..loader import LANGUAGE, detect_format
from ..utils.exceptions import TiaCADError
from .parameter_resolver_compat import resolve_parts_and_operations

# manifold3d's polygon approximation of curved primitives is inscribed, not
# exact, so a cylinder/sphere/cone built from the same parameters as OCCT's
# analytic kernel will always read a hair low. This many segments keeps that
# bias under ~0.05% -- comfortably inside the tolerances below.
_CIRCULAR_SEGMENTS = 256

SUPPORTED_PRIMITIVES = frozenset({"box", "cylinder", "sphere", "cone"})
SUPPORTED_BOOLEAN_OPS = frozenset({"union", "difference", "intersection"})
SUPPORTED_PATTERN_TYPES = frozenset({"linear", "circular"})

# Cardinal-axis unit vectors a circular pattern's 'axis' must resolve to.
# manifold3d's rotate() only takes global Euler angles; a rotation with a
# single nonzero component is convention-independent (no axis-order
# ambiguity), which is what lets us reuse it for axis-aligned circular
# patterns without reimplementing arbitrary axis-angle rotation.
_CARDINAL_AXES = {
    "X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0),
    (1.0, 0.0, 0.0): (1.0, 0.0, 0.0),
    (0.0, 1.0, 0.0): (0.0, 1.0, 0.0),
    (0.0, 0.0, 1.0): (0.0, 0.0, 1.0),
}

# Relative volume tolerance and absolute per-axis bbox tolerance (mm) for
# cross-kernel agreement. Both are dominated by the circular-segment
# discretization bias above, not by genuine kernel disagreement.
DEFAULT_VOLUME_TOL = 0.01
DEFAULT_BBOX_TOL = 0.2

# For language pieces, whose sides are compared as positions. The largest differences seen over every
# model in the repo (2026-12-31) were 0.00035, 0.0006 mm and 0.0012 mm, all from flattened curves.
PIECE_VOLUME_TOL = 0.002
PIECE_POSITION_TOL = 0.01


class DifferentialError(TiaCADError):
    """Raised when a differential check cannot be built or fails to agree."""


@dataclass
class DifferentialResult:
    """Outcome of cross-checking one model's final part against manifold3d."""
    path: str
    final_part: str
    eligible: bool
    reason: Optional[str] = None
    volume_cadquery: Optional[float] = None
    volume_manifold: Optional[float] = None
    bbox_cadquery: Optional[List[float]] = None
    bbox_manifold: Optional[List[float]] = None
    center_diff: Optional[float] = None     # mm between the centres of mass; language pieces only

    @property
    def agrees(self) -> bool:
        """Do both kernels give this language piece the same volume, sides and centre of mass?"""
        return (self.volume_diff_relative <= PIECE_VOLUME_TOL and self.bbox_diff_max <= PIECE_POSITION_TOL
                and self.center_diff <= PIECE_POSITION_TOL)

    @property
    def volume_diff_relative(self) -> Optional[float]:
        if self.volume_cadquery is None or self.volume_manifold is None:
            return None
        if self.volume_cadquery == 0:
            return abs(self.volume_manifold)
        return abs(self.volume_manifold - self.volume_cadquery) / abs(self.volume_cadquery)

    @property
    def bbox_diff_max(self) -> Optional[float]:
        if self.bbox_cadquery is None or self.bbox_manifold is None:
            return None
        return max(
            abs(a - b) for a, b in zip(self.bbox_cadquery, self.bbox_manifold)
        )


def _resolve_cardinal_axis(axis: Any) -> Optional[Tuple[float, float, float]]:
    """Resolve a circular-pattern 'axis' spec to a cardinal unit vector, or
    None if it's not X/Y/Z (as a string or an equivalent [x,y,z] vector)."""
    if isinstance(axis, str):
        return _CARDINAL_AXES.get(axis)
    if isinstance(axis, list) and len(axis) == 3:
        try:
            return _CARDINAL_AXES.get(tuple(float(v) for v in axis))
        except (TypeError, ValueError):
            return None
    return None


def _circular_radial_offset(
    axis_vector: Tuple[float, float, float], radius: Any
) -> Optional[Tuple[float, float, float]]:
    """Mirror PatternBuilder._circular_radial_offset's axis->offset convention
    exactly, so the pre-rotation translate matches production's geometry."""
    if radius is None:
        return None
    preferred = {
        (0.0, 0.0, 1.0): (radius, 0.0, 0.0),
        (0.0, 1.0, 0.0): (radius, 0.0, 0.0),
        (1.0, 0.0, 0.0): (0.0, radius, 0.0),
    }
    return preferred.get(axis_vector, (radius, 0.0, 0.0))


def _resolve_pattern_instance(
    name: str, operations_spec: Dict[str, Any]
) -> Optional[Tuple[str, Dict[str, Any], int]]:
    """If `name` looks like a pattern instance ('<op>_<index>'), return the
    owning pattern operation's (name, spec, index). Instance names are
    runtime-generated by PatternBuilder, not present in operations_spec."""
    for op_name, spec in operations_spec.items():
        if spec.get("type") != "pattern":
            continue
        prefix = f"{op_name}_"
        if name.startswith(prefix) and name[len(prefix):].isdigit():
            return op_name, spec, int(name[len(prefix):])
    return None


def _final_part_name(yaml_data: Dict[str, Any]) -> Optional[str]:
    expect = yaml_data.get("expect") or {}
    if "final" in expect:
        return expect["final"]
    export = yaml_data.get("export") or {}
    return export.get("default_part")


def discover_eligible_trust_models(trust_dir: str) -> List[Tuple[str, bool, Optional[str]]]:
    """Scan the models in ``examples/trust`` (either format) and classify each for differential eligibility.

    Returns a list of ``(path, eligible, reason)`` -- ``reason`` is set only
    when ``eligible`` is False, explaining what in the graph is unsupported.
    """
    results = []
    for path in sorted([*Path(trust_dir).glob("*.yaml"), *Path(trust_dir).glob("*.tiacad")]):
        text = path.read_text()
        if detect_format(text) == LANGUAGE:
            result = differential_check(str(path))
            results.append((str(path), result.eligible, result.reason))
            continue
        yaml_data = yaml.safe_load(text)
        final = _final_part_name(yaml_data)
        parts_spec = yaml_data.get("parts", {})
        operations_spec = yaml_data.get("operations", {})
        if not final:
            results.append((str(path), False, "no export.default_part or expect.final"))
            continue
        eligible, reason = _is_eligible(final, parts_spec, operations_spec)
        results.append((str(path), eligible, reason))
    return results


def _is_eligible(
    name: str,
    parts_spec: Dict[str, Any],
    operations_spec: Dict[str, Any],
    _seen: Optional[set] = None,
) -> Tuple[bool, Optional[str]]:
    _seen = _seen or set()
    if name in _seen:
        return False, f"cyclic reference at '{name}'"
    _seen = _seen | {name}

    if name in parts_spec:
        spec = parts_spec[name]
        primitive = spec.get("primitive")
        if primitive not in SUPPORTED_PRIMITIVES:
            return False, f"part '{name}' uses unsupported primitive '{primitive}'"
        return True, None

    if name not in operations_spec:
        instance = _resolve_pattern_instance(name, operations_spec)
        if instance is None:
            return False, f"'{name}' is neither a known part nor a known operation"
        op_name, pattern_spec, index = instance
        return _is_eligible_pattern_instance(
            op_name, pattern_spec, index, parts_spec, operations_spec, _seen
        )

    spec = operations_spec[name]
    op_type = spec.get("type")

    if op_type == "pattern":
        return False, (
            f"operation '{name}' is a pattern (produces multiple instances, "
            f"no single mergeable part — reference an instance like '{name}_0' instead)"
        )

    if op_type == "boolean":
        operation = spec.get("operation")
        if operation not in SUPPORTED_BOOLEAN_OPS:
            return False, f"operation '{name}' uses unsupported boolean op '{operation}'"
        if operation == "difference":
            deps = [spec.get("base")] + list(spec.get("subtract", []))
        else:
            deps = list(spec.get("inputs", []))
        if any(not isinstance(d, str) or "*" in d for d in deps):
            return False, f"operation '{name}' uses pattern/wildcard part references"
        for dep in deps:
            eligible, reason = _is_eligible(dep, parts_spec, operations_spec, _seen)
            if not eligible:
                return False, reason
        return True, None

    if op_type == "transform":
        transforms = spec.get("transforms", [])
        for t in transforms:
            if set(t.keys()) - {"translate"}:
                return False, f"operation '{name}' uses unsupported transform '{list(t.keys())}'"
            vec = t.get("translate")
            if not (isinstance(vec, list) and len(vec) == 3 and all(isinstance(v, (int, float)) for v in vec)):
                return False, f"operation '{name}' translate is not a plain [dx, dy, dz] vector"
        input_name = spec.get("input")
        if not isinstance(input_name, str):
            return False, f"operation '{name}' has no single 'input' part"
        return _is_eligible(input_name, parts_spec, operations_spec, _seen)

    return False, f"operation '{name}' has unsupported type '{op_type}'"


def _is_eligible_pattern_instance(
    op_name: str,
    spec: Dict[str, Any],
    index: int,
    parts_spec: Dict[str, Any],
    operations_spec: Dict[str, Any],
    _seen: set,
) -> Tuple[bool, Optional[str]]:
    pattern_type = spec.get("pattern")
    if pattern_type not in SUPPORTED_PATTERN_TYPES:
        return False, f"pattern '{op_name}' uses unsupported pattern type '{pattern_type}'"

    count = spec.get("count")
    if not isinstance(count, int) or not (0 <= index < count):
        return False, f"pattern '{op_name}' instance index {index} out of range for count {count}"

    input_name = spec.get("input")
    if not isinstance(input_name, str):
        return False, f"pattern '{op_name}' has no single 'input' part"

    if pattern_type == "linear":
        spacing = spec.get("spacing")
        if not (isinstance(spacing, list) and len(spacing) == 3 and all(isinstance(v, (int, float)) for v in spacing)):
            return False, f"pattern '{op_name}' spacing is not a plain [dx, dy, dz] vector"
    else:  # circular
        if _resolve_cardinal_axis(spec.get("axis")) is None:
            return False, f"pattern '{op_name}' axis is not a cardinal X/Y/Z axis"
        center = spec.get("center")
        if not (isinstance(center, list) and len(center) == 3 and all(isinstance(v, (int, float)) for v in center)):
            return False, f"pattern '{op_name}' center is not a plain [x, y, z] point"

    return _is_eligible(input_name, parts_spec, operations_spec, _seen)


def _length(params: Dict[str, Any]) -> float:
    """Extent along the primitive's axis (`length`, or the deprecated `height`)."""
    return params["length"] if "length" in params else params["height"]


def _axis_vector(params: Dict[str, Any], distance: float):
    return {"X": (distance, 0, 0), "Y": (0, distance, 0)}.get(str(params.get("axis", "Z")).upper(), (0, 0, distance))


def _along_axis(shape, params: Dict[str, Any]):
    """Turn a Z-aligned manifold onto `axis:` (Z->X is +90 about Y, Z->Y is -90 about X)."""
    axis = str(params.get("axis", "Z")).upper()
    if axis == "X":
        return shape.rotate((0, 90, 0))
    if axis == "Y":
        return shape.rotate((-90, 0, 0))
    return shape


def _build_manifold(
    name: str,
    parts_spec: Dict[str, Any],
    operations_spec: Dict[str, Any],
    cache: Dict[str, Any],
):
    import manifold3d as m

    if name in cache:
        return cache[name]

    if name in parts_spec:
        spec = parts_spec[name]
        params = spec.get("parameters", spec)
        origin = spec.get("origin", "center")
        primitive = spec["primitive"]

        if primitive == "box":
            size = spec["size"]
            sx, sy, sz = (size, size, size) if isinstance(size, (int, float)) else size
            shape = m.Manifold.cube((sx, sy, sz), center=True)
            if origin == "corner":
                shape = shape.translate((sx / 2, sy / 2, sz / 2))
        elif primitive == "cylinder":
            radius, length = params["radius"], _length(params)
            shape = _along_axis(m.Manifold.cylinder(length, radius, radius, _CIRCULAR_SEGMENTS, True), params)
            if origin == "base":
                shape = shape.translate(_axis_vector(params, length / 2))
        elif primitive == "sphere":
            shape = m.Manifold.sphere(params["radius"], _CIRCULAR_SEGMENTS)
        elif primitive == "cone":
            radius1, radius2, length = params["radius1"], params["radius2"], _length(params)
            shape = _along_axis(m.Manifold.cylinder(length, radius1, radius2, _CIRCULAR_SEGMENTS, True), params)
            if origin == "base":
                shape = shape.translate(_axis_vector(params, length / 2))
        else:
            raise DifferentialError(f"unsupported primitive '{primitive}' for '{name}'")

        cache[name] = shape
        return shape

    if name not in operations_spec:
        instance = _resolve_pattern_instance(name, operations_spec)
        if instance is None:
            raise DifferentialError(f"unknown reference '{name}'")
        op_name, pattern_spec, index = instance
        result = _build_pattern_instance(pattern_spec, index, parts_spec, operations_spec, cache)
        cache[name] = result
        return result

    spec = operations_spec[name]
    op_type = spec["type"]

    if op_type == "boolean":
        operation = spec["operation"]
        if operation == "difference":
            result = _build_manifold(spec["base"], parts_spec, operations_spec, cache)
            for sub_name in spec["subtract"]:
                result = result - _build_manifold(sub_name, parts_spec, operations_spec, cache)
        else:
            inputs = spec["inputs"]
            result = _build_manifold(inputs[0], parts_spec, operations_spec, cache)
            for other_name in inputs[1:]:
                other = _build_manifold(other_name, parts_spec, operations_spec, cache)
                result = (result + other) if operation == "union" else (result ^ other)
    elif op_type == "transform":
        result = _build_manifold(spec["input"], parts_spec, operations_spec, cache)
        for t in spec["transforms"]:
            result = result.translate(tuple(t["translate"]))
    else:
        raise DifferentialError(f"unsupported operation type '{op_type}' for '{name}'")

    cache[name] = result
    return result


def _build_pattern_instance(
    spec: Dict[str, Any],
    index: int,
    parts_spec: Dict[str, Any],
    operations_spec: Dict[str, Any],
    cache: Dict[str, Any],
):
    """Build one instance of a linear/circular pattern, matching
    PatternBuilder._execute_linear / _execute_circular's geometry exactly."""
    base = _build_manifold(spec["input"], parts_spec, operations_spec, cache)
    pattern_type = spec["pattern"]

    if pattern_type == "linear":
        spacing = spec["spacing"]
        start_offset = spec.get("start_offset", [0, 0, 0])
        offset = tuple(start_offset[i] + spacing[i] * index for i in range(3))
        return base.translate(offset)

    # circular
    axis_vector = _resolve_cardinal_axis(spec["axis"])
    center = tuple(spec["center"])
    count = spec["count"]
    start_angle = spec.get("start_angle", 0)
    end_angle = spec.get("end_angle", 360)
    angle_step = 0 if count == 1 else (end_angle - start_angle) / count
    angle = start_angle + angle_step * index

    shape = base
    radial_offset = _circular_radial_offset(axis_vector, spec.get("radius"))
    if radial_offset is not None:
        shape = shape.translate(radial_offset)

    # Rotate about `center` along a cardinal axis: translate center to the
    # origin, apply the single-axis Euler rotation (order-independent since
    # only one component is nonzero), translate back.
    shape = shape.translate(tuple(-c for c in center))
    euler = tuple(angle if axis_vector[i] else 0.0 for i in range(3))
    shape = shape.rotate(euler)
    shape = shape.translate(center)
    return shape


def check_pieces(path: str, exports_only: bool = False) -> List[DifferentialResult]:
    """Build a language model with both kernels and compare each named piece (or each export).

    A piece made with a word that has no independent version comes back with ``eligible=False`` and
    the word in ``reason``, as does every piece made from it.
    """
    from ..language.evaluator import run
    from .differential_language import Rebuild, Unsupported

    env, exports = run(path)
    rebuild = Rebuild(path, env)
    names = [name for name, _, _ in exports] if exports_only and exports else rebuild.piece_names()
    if exports_only and not exports:
        names = names[-1:]              # no export(): the last piece, as build_document has it
    results = []
    for name in names:
        try:
            solid = rebuild.piece(name)
        except Unsupported as e:
            results.append(DifferentialResult(path=path, final_part=name, eligible=False, reason=str(e)))
            continue
        shape, box = env[name].shape, env[name].bb()
        centre = type(shape).centerOfMass(shape)
        results.append(DifferentialResult(
            path=path, final_part=name, eligible=True,
            volume_cadquery=shape.Volume(), volume_manifold=solid.shape.volume(),
            bbox_cadquery=[box.xmin, box.ymin, box.zmin, box.xmax, box.ymax, box.zmax],
            bbox_manifold=[*solid.low, *solid.high],
            center_diff=max(abs(a - b) for a, b in zip(centre.toTuple(), solid.mass_centre)),
        ))
    return results


def differential_check(yaml_path: str) -> DifferentialResult:
    """Cross-check a trust model's final part between CadQuery and manifold3d.

    Loads and resolves the model's own ``parts:``/``operations:`` graph
    independently of the production parser, builds the final part with
    manifold3d, and compares its volume/bbox against the CadQuery-built
    part measured the normal way (:func:`tiacad_core.testing.get_volume`,
    ``Part.get_bounds()``). Returns a :class:`DifferentialResult` with
    ``eligible=False`` (and a reason) when the model uses constructs this
    module doesn't have an independent implementation for.

    For a language model this is the result for its first export.
    """
    from ..loader import load_model
    from .dimensions import get_volume

    text = Path(yaml_path).read_text()
    if detect_format(text) == LANGUAGE:
        return next(iter(check_pieces(yaml_path, exports_only=True)))
    yaml_data = yaml.safe_load(text)
    final = _final_part_name(yaml_data)
    if not final:
        return DifferentialResult(path=yaml_path, final_part="", eligible=False,
                                   reason="no export.default_part or expect.final")

    resolved_parts, resolved_operations = resolve_parts_and_operations(yaml_data)

    eligible, reason = _is_eligible(final, resolved_parts, resolved_operations)
    if not eligible:
        return DifferentialResult(path=yaml_path, final_part=final, eligible=False, reason=reason)

    manifold_shape = _build_manifold(final, resolved_parts, resolved_operations, {})
    volume_manifold = manifold_shape.volume()
    xmin, ymin, zmin, xmax, ymax, zmax = manifold_shape.bounding_box()
    bbox_manifold = [xmax - xmin, ymax - ymin, zmax - zmin]

    doc = load_model(yaml_path)
    part = doc.parts.get(final)
    volume_cadquery = get_volume(part)
    bounds = part.get_bounds()
    bbox_cadquery = [bounds["max"][i] - bounds["min"][i] for i in range(3)]

    return DifferentialResult(
        path=yaml_path,
        final_part=final,
        eligible=True,
        volume_cadquery=volume_cadquery,
        volume_manifold=volume_manifold,
        bbox_cadquery=bbox_cadquery,
        bbox_manifold=bbox_manifold,
    )
