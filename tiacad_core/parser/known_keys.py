"""Reject keys the builders do not read.

A misspelled or invented key (``tapper: 10``, ``center: false`` on a box) used to
build the model without it and say nothing, the same way the dead syntax in
KNOWN_LIMITATIONS #9, #15 and #17 did. This check runs on every parse, before any
geometry is built, and names the unknown key with the closest valid spelling.

The tables list what each builder actually reads. When a builder learns a new key,
add it here too; tests/test_parser/test_known_keys.py builds every example to keep
the tables honest.
"""

import difflib
from typing import Any, Dict, Iterable, List

# Keys accepted on anything that describes itself or carries appearance.
_DOC = {'description', 'metadata'}
_APPEARANCE = {'color', 'material', 'appearance'}

OPERATION_KEYS: Dict[str, set] = {
    'transform': {'input', 'transforms'},
    'boolean': {'operation', 'base', 'subtract', 'inputs'},
    'pattern': {'pattern', 'input', 'count', 'spacing', 'direction', 'axis', 'center', 'radius',
                'start_angle', 'end_angle', 'count_x', 'count_y', 'spacing_x', 'spacing_y',
                'spacing_z', 'center_grid', 'start_offset'},
    'finishing': {'finish', 'input', 'radius', 'length', 'length2', 'edges', 'thickness', 'faces'},
    'extrude': {'sketch', 'distance', 'direction', 'reverse', 'taper'},
    'revolve': {'sketch', 'axis', 'angle', 'origin'},
    'sweep': {'profile', 'path', 'path_sketch'},
    'loft': {'profiles', 'ruled'},
    'hull': {'inputs'},
    'text': {'input', 'text', 'face', 'position', 'size', 'depth', 'style', 'halign', 'valign',
             'font', 'font_path', 'spacing'},
    'gusset': {'connect', 'points', 'thickness'},
    'mirror': {'input', 'plane', 'origin', 'merge'},
}

TRANSFORM_STEP_KEYS: Dict[str, set] = {
    'translate': {'to', 'offset'},
    'rotate': {'axis', 'angle', 'origin', 'around'},
    'align_to_face': {'face', 'orientation', 'offset'},
}

_PART_COMMON = {'primitive', 'origin', 'parameters', 'transforms', 'translate', 'rotate'} | _DOC | _APPEARANCE
_TEXT = {'text', 'size', 'height', 'font', 'font_path', 'style', 'halign', 'valign', 'spacing'}
PRIMITIVE_KEYS: Dict[str, set] = {
    # width/depth/height are gone, but the box builder rejects them with a migration hint.
    'box': {'size', 'width', 'depth', 'height'},
    'cylinder': {'radius', 'length', 'height', 'axis'},
    'sphere': {'radius'},
    'cone': {'radius1', 'radius2', 'radius_bottom', 'radius_top', 'length', 'height', 'axis'},
    'torus': {'major_radius', 'minor_radius'},
    'polygon': {'sides', 'diameter', 'length', 'height', 'axis', 'circumscribed'},
    'text': _TEXT,
}
# Primitives whose builders read dimensions from `parameters:` when it is present
# (and then ignore the same keys written beside it). A box reads `size` from the
# part itself.
_READS_PARAMETERS = {'cylinder', 'sphere', 'cone', 'torus', 'polygon'}

SKETCH_KEYS = {'plane', 'origin', 'shapes'} | _DOC
_SHAPE_COMMON = {'type', 'operation'}
SHAPE_KEYS: Dict[str, set] = {
    'rectangle': {'width', 'height', 'center'},
    'circle': {'radius', 'center'},
    'ellipse': {'x_radius', 'y_radius', 'center', 'rotation'},
    'polygon': {'points', 'closed'},
    'path': {'start', 'segments', 'closed'},
    'text': {'text', 'size', 'font', 'font_path', 'style', 'halign', 'valign', 'position', 'spacing'},
}

# Keys people reach for that mean something else here.
_HINTS = {
    'center': "use `origin: center` (or corner, base, [x, y, z])",
    'position': "use `origin: [x, y, z]`, or a transform operation to move it",
    'tapper': "did you mean `taper`?",
}


class UnknownKeyError(ValueError):
    """Raised with every unknown key found, one per line."""

    def __init__(self, problems: List[str]):
        self.problems = problems
        super().__init__("Unknown keys (they would be ignored):\n" + "\n".join(f"  - {p}" for p in problems))


def _describe(where: str, key: str, allowed: Iterable[str]) -> str:
    allowed = sorted(allowed)
    hint = _HINTS.get(key)
    if not hint:
        close = difflib.get_close_matches(key, allowed, n=1, cutoff=0.6)
        hint = f"did you mean `{close[0]}`?" if close else f"valid keys: {', '.join(allowed)}"
    return f"{where}: unknown key '{key}'; {hint}"


def _check(where: str, spec: Any, allowed: set, problems: List[str]) -> None:
    if not isinstance(spec, dict):
        return
    for key in spec:
        if isinstance(key, str) and key not in allowed and not key.startswith('_'):
            problems.append(_describe(where, key, allowed))


def _check_transform_steps(where: str, steps: Any, problems: List[str]) -> None:
    if isinstance(steps, dict):
        steps = [steps]
    if not isinstance(steps, list):
        return
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            continue
        for kind, params in step.items():
            if kind in TRANSFORM_STEP_KEYS and isinstance(params, dict):
                _check(f"{where} step {i} {kind}", params, TRANSFORM_STEP_KEYS[kind], problems)


def find_unknown_keys(yaml_data: Dict[str, Any]) -> List[str]:
    """Return one message per unknown key in parts, operations and sketches."""
    problems: List[str] = []

    for name, part in (yaml_data.get('parts') or {}).items():
        if not isinstance(part, dict):
            continue
        prim = part.get('primitive', '')
        dims = PRIMITIVE_KEYS.get(prim)
        if dims is None:
            continue  # unknown primitive: the builder reports it
        where = f"part '{name}' ({prim})"
        params = part.get('parameters')
        if prim in _READS_PARAMETERS and isinstance(params, dict):
            # The builder reads dimensions from `parameters:` only; one written beside it is lost.
            for key in part:
                if key in dims:
                    problems.append(f"{where}: '{key}' is ignored because the part has "
                                    f"`parameters:`; move it there")
            _check(where, {k: v for k, v in part.items() if k not in dims}, _PART_COMMON, problems)
            _check(f"{where} parameters", params, dims, problems)
        else:
            _check(where, part, _PART_COMMON | dims, problems)
            if isinstance(params, dict):
                _check(f"{where} parameters", params, dims, problems)
        for kind in ('transforms', 'translate', 'rotate'):
            if kind in part:
                steps = part[kind] if kind == 'transforms' else (
                    [{kind: s} for s in part[kind]] if isinstance(part[kind], list) else [{kind: part[kind]}])
                _check_transform_steps(f"part '{name}' {kind}", steps, problems)

    for name, op in (yaml_data.get('operations') or {}).items():
        if not isinstance(op, dict):
            continue
        allowed = OPERATION_KEYS.get(op.get('type', ''))
        if allowed is None:
            continue  # unknown type: the operations builder reports it
        _check(f"operation '{name}' ({op['type']})", op, allowed | {'type'} | _DOC | _APPEARANCE, problems)
        if op['type'] == 'transform':
            _check_transform_steps(f"operation '{name}'", op.get('transforms'), problems)

    for name, sketch in (yaml_data.get('sketches') or {}).items():
        if not isinstance(sketch, dict):
            continue
        _check(f"sketch '{name}'", sketch, SKETCH_KEYS, problems)
        for i, shape in enumerate(sketch.get('shapes') or []):
            if isinstance(shape, dict) and shape.get('type') in SHAPE_KEYS:
                _check(f"sketch '{name}' shape {i} ({shape['type']})", shape,
                       SHAPE_KEYS[shape['type']] | _SHAPE_COMMON, problems)

    return problems


def check_known_keys(yaml_data: Dict[str, Any]) -> None:
    """Raise UnknownKeyError if any part, operation or sketch has a key no builder reads."""
    problems = find_unknown_keys(yaml_data)
    if problems:
        raise UnknownKeyError(problems)
