"""Checks a built model against its own expect(...) statements: size, volume, walls, sides, and relations between pieces.

The model states what must be true of it, so one test (test_embedded_contracts.py) finds and runs every model that does.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..backend_support import require_cadquery_part
from ..part import Part
from .dimensions import get_volume, DimensionError

DEFAULT_LENGTH_TOL = 0.1  # mm
DEFAULT_VOLUME_TOL = 1.0  # mm^3 floor; actual tolerance is max(this, 1% of expected)


class ContractError(Exception):
    """Raised when a document has nothing to check."""


@dataclass
class ContractViolation:
    check: str
    message: str


@dataclass
class ContractResult:
    ok: bool
    part_name: str
    violations: List[ContractViolation] = field(default_factory=list)

    def summary(self) -> str:
        if self.ok:
            return f"contract OK for '{self.part_name}'"
        lines = [f"contract FAILED for '{self.part_name}' ({len(self.violations)} issue(s)):"]
        for v in self.violations:
            lines.append(f"  - [{v.check}] {v.message}")
        return "\n".join(lines)


def count_solids(part: Part) -> int:
    """Number of disjoint solid bodies, counted at the BREP/kernel level.

    This is the authoritative "how many separate bodies" measure. It counts
    CadQuery ``Solid`` entities across the whole geometry stack — unlike mesh
    islands (``trimesh.split``), which mis-count in both directions:

    - A single hollow body with a fully enclosed cavity meshes as two disjoint
      surface shells → 2 mesh islands, but is 1 solid (BREP is correct).
    - The historical fallback to ``is_watertight`` can't catch two truly
      disjoint bodies, because two separate closed solids are each watertight.

    Counting ``Solids()`` distinguishes "one hollow body" from "two disjoint
    bodies" that neither mesh-island counting nor watertightness can.
    """
    require_cadquery_part(part, "Contract check (solid count)")
    return sum(len(v.Solids()) for v in part.geometry.vals())


def resolve_contract_part(doc, expect: List[Dict[str, Any]]) -> Tuple[Part, str]:
    """The first piece an expect(...) names, or the model's default piece."""
    part_name = doc.default_part_name(next((e['final'] for e in expect if 'final' in e), None))
    return doc.parts.get(part_name), part_name


def _check_thickness(part: Part, spec: Dict[str, Any], tol_length: float) -> Optional[ContractViolation]:
    """Thinnest wall/floor/skin of the part must be at least ``min`` mm.

    Uses the sampled inward-ray estimate behind `validate-geometry`'s printability report
    (fixed seed, so the verdict is repeatable). It is an estimate: a feature thinner than the
    sampling density can be missed, so a pass is strong evidence, not proof. ``tol.length``
    slack applies, so tighten it (e.g. 0.01) when the minimum is a hard print limit.
    """
    from ..validation.printability import min_wall_thickness
    from ..validation.section_probe import part_to_mesh

    minimum = spec.get('min') if isinstance(spec, dict) else None
    if not isinstance(minimum, (int, float)) or isinstance(minimum, bool):
        return ContractViolation('thickness', f"expected thickness: {{min: <mm>}}, got {spec!r}")
    try:
        wall = min_wall_thickness(part_to_mesh(part))
    except Exception as e:  # noqa: BLE001 - surface any measure failure as a violation
        return ContractViolation('thickness', f"could not measure thickness: {e}")
    if wall.min_thickness is None:
        return ContractViolation('thickness', "no wall found by sampling; cannot confirm the minimum")
    if wall.min_thickness < minimum - tol_length:
        return ContractViolation(
            'thickness',
            f"thinnest sampled {wall.min_thickness:.4f} mm near "
            f"({wall.location[0]:.2f}, {wall.location[1]:.2f}, {wall.location[2]:.2f}) "
            f"below min {minimum} (tol {tol_length}, {wall.samples} samples)",
        )
    return None


def _check_part(part, expect: Dict[str, Any]) -> List[ContractViolation]:
    """volume, bbox, thickness and watertight of one part."""
    tol = expect.get('tol', {})
    tol_length = tol.get('length', DEFAULT_LENGTH_TOL)

    violations: List[ContractViolation] = []

    if 'volume' in expect:
        expected_volume = expect['volume']
        tol_volume = tol.get('volume', max(DEFAULT_VOLUME_TOL, abs(expected_volume) * 0.01))
        try:
            actual_volume = get_volume(part)
        except DimensionError as e:
            violations.append(ContractViolation('volume', str(e)))
        else:
            if abs(actual_volume - expected_volume) > tol_volume:
                violations.append(ContractViolation(
                    'volume',
                    f"actual={actual_volume:.4f} expected={expected_volume} (tol {tol_volume:.4f})",
                ))

    if 'bbox' in expect:
        bounds = part.get_bounds()
        actual_bbox = [
            bounds['max'][0] - bounds['min'][0],
            bounds['max'][1] - bounds['min'][1],
            bounds['max'][2] - bounds['min'][2],
        ]
        for axis, (actual, expected) in enumerate(zip(actual_bbox, expect['bbox'])):
            if abs(actual - expected) > tol_length:
                axis_name = ('width', 'depth', 'height')[axis]
                violations.append(ContractViolation(
                    'bbox',
                    f"{axis_name} actual={actual:.4f} expected={expected} (tol {tol_length})",
                ))

    if 'thickness' in expect:
        violation = _check_thickness(part, expect['thickness'], tol_length)
        if violation is not None:
            violations.append(violation)

    if 'watertight' in expect:
        # Asked of the solid, not of a mesh of it: meshing leaves seams open on a sphere or a blend that is sound
        # (docs/archive/YAML_ENGINE_ISSUES.md #8).
        watertight = all(v.isValid() for v in part.geometry.vals())
        if watertight != expect['watertight']:
            violations.append(ContractViolation('watertight', f"actual={watertight} expected={expect['watertight']}"))
    return violations


def _check_sides(part, expect: Dict[str, Any]) -> List[ContractViolation]:
    """Language contracts only: where a part's sides are (expect(arm, top=54.58)). Front is -Y."""
    sides = expect.get('sides')
    if not sides:
        return []
    tol_length = expect.get('tol', {}).get('length', DEFAULT_LENGTH_TOL)
    lo, hi = part.get_bounds()['min'], part.get_bounds()['max']
    at = {'left': lo[0], 'right': hi[0], 'front': lo[1], 'back': hi[1], 'bottom': lo[2], 'top': hi[2],
          'cx': (lo[0] + hi[0]) / 2, 'cy': (lo[1] + hi[1]) / 2, 'cz': (lo[2] + hi[2]) / 2}
    return [ContractViolation(k, f"actual={at[k]:.4f} expected={v} (tol {tol_length})")
            for k, v in sides.items() if abs(at[k] - v) > tol_length]


def _solids_violation(part, expected) -> Optional[ContractViolation]:
    """solids=N or solids=[lo, hi], counted on the solid model (count_solids), not on the mesh."""
    actual = count_solids(part)
    lo, hi = (expected, expected) if isinstance(expected, int) else expected
    if lo <= actual <= hi:
        return None
    want = expected if isinstance(expected, int) else f"{lo} to {hi}"
    return ContractViolation('solids', f"actual={actual} expected={want}")


def _check_defaults(part, one_solid: bool) -> List[ContractViolation]:
    """What every exported language piece must be, with no expect() needed (TIACAD_LANGUAGE_V2.md
    section 8 item 2): a valid solid with volume above zero, one solid unless an expect() says how
    many, no membrane or slit thinner than 0.05 mm (R10), and no closed void sealed inside."""
    from ..validation.membranes import MEMBRANE_LIMIT, find_thin_features
    require_cadquery_part(part, "Default checks")
    shapes = part.geometry.vals()
    violations = []
    if not all(s.isValid() for s in shapes):
        violations.append(ContractViolation('valid', "not a valid solid (OCCT shape check failed)"))
    try:
        volume = get_volume(part)
    except DimensionError as e:
        violations.append(ContractViolation('volume', str(e)))
    else:
        if volume <= 1e-9:
            violations.append(ContractViolation('volume', f"volume is {volume:.6f}: the piece is empty"))
    if one_solid:
        v = _solids_violation(part, 1)
        if v is not None:
            violations.append(ContractViolation(
                'solids', v.message + "; if that is meant, say so with expect(piece, solids=N)"))
    thin_found = [t for s in shapes for t in find_thin_features(s)]
    for thin in thin_found:
        violations.append(ContractViolation(
            thin.kind, f"{thin.describe()}: thinner than {MEMBRANE_LIMIT} mm (a cutter short of a face?)"))
    voids = sum(len(sol.Shells()) - 1 for s in shapes for sol in s.Solids())
    if voids and not thin_found:            # a cutter just short of a face seals a void too; say it once
        violations.append(ContractViolation(
            'void', f"{voids} closed void(s) inside: a cutter lies entirely inside the part, so nothing "
                    f"opens it to the outside (`tiacad describe` names the step)"))
    return violations


def check_contract(doc) -> ContractResult:
    """Check a model's expect(...) statements, and the checks every export gets, against its built geometry.

    A piece entry is {'final': name, 'line': n, volume/bbox/solids/watertight/thickness/tol/sides},
    checked by _check_part and _check_sides. A default entry {'final': name, 'defaults': True,
    'one_solid': bool} is added for every exported piece (_check_defaults). A relation entry is {'relation': kind, 'measure': callable,
    'line': n, 'label': text, min/max/tol}: the evaluator measures it (it can involve marks and
    unnamed expressions such as move(divider, z=1)), and the result is compared here.

    Raises ContractError when there is nothing to check."""
    entries = doc.expect
    if not entries:
        raise ContractError("the model checks nothing: it has no expect() and exports no piece")
    violations: List[ContractViolation] = []
    for entry in entries:
        where = f"line {entry['line']}"
        if 'relation' in entry:
            kind = entry['relation']
            try:
                got = entry['measure']()
            except Exception as e:
                violations.append(ContractViolation(kind, f"{where} {entry['label']}: could not measure: {e}"))
                continue
            if kind in ('holes_in', 'cylinders_in'):             # a list of problems, empty when the holes are as stated
                violations.extend(ContractViolation(kind, f"{where} {entry['label']}: {p}") for p in got)
            elif kind == 'clearance':
                tol = entry.get('tol', DEFAULT_LENGTH_TOL)
                if 'min' in entry and got < entry['min'] - tol:
                    violations.append(ContractViolation(kind, f"{where} {entry['label']}: {got:.4f} < min {entry['min']}"))
                if 'max' in entry and got > entry['max'] + tol:
                    violations.append(ContractViolation(kind, f"{where} {entry['label']}: {got:.4f} > max {entry['max']}"))
            else:
                tol = entry.get('tol', DEFAULT_VOLUME_TOL if kind == 'no_overlap' else DEFAULT_LENGTH_TOL)
                if got > tol and kind == 'no_overlap':
                    violations.append(ContractViolation(kind, f"{where} {entry['label']}: they share {got:.4f} mm^3 "
                                                              f"(allowed {tol:g}) at {entry['where']()}"))
                elif got > tol:
                    violations.append(ContractViolation(kind, f"{where} {entry['label']}: off by {got:.4f} mm (tol {tol})"))
        elif entry.get('defaults'):
            for v in _check_defaults(doc.parts.get(entry['final']), entry['one_solid']):
                violations.append(ContractViolation(v.check, f"{where} ({entry['final']}, exported): {v.message}"))
        else:
            part = doc.parts.get(entry['final'])
            found = _check_part(part, entry) + _check_sides(part, entry)
            if 'solids' in entry:
                found += [v for v in [_solids_violation(part, entry['solids'])] if v is not None]
            for v in found:
                violations.append(ContractViolation(v.check, f"{where} ({entry['final']}): {v.message}"))
    names = sorted({e['final'] for e in entries if 'final' in e})
    label = ", ".join(names) if names else doc.default_part_name()
    return ContractResult(ok=not violations, part_name=label, violations=violations)


def assert_contract(doc) -> None:
    """check_contract(), raising AssertionError with a readable summary when it fails."""
    result = check_contract(doc)
    assert result.ok, result.summary()


def discover_models_with_expect(*roots: str) -> List[str]:
    """Every model under the given folders with an expect(...) statement."""
    return [str(path) for root in roots for path in sorted(Path(root).rglob('*.tiacad'))
            if re.search(r'^expect\(', path.read_text(encoding='utf-8'), re.M)]


def suggest_expect(doc, part_name: Optional[str] = None) -> str:
    """An expect(...) line with a piece's size as built, for a person to check before it goes in the file."""
    part_name = doc.default_part_name(part_name)
    part = doc.parts.get(part_name)
    bounds = part.get_bounds()
    size = ", ".join(f"{round(hi - lo, 3):g}" for lo, hi in zip(bounds['min'], bounds['max']))
    return f"expect({part_name}, volume={round(get_volume(part), 3):.10g}, bbox=[{size}], solids={count_solids(part)})"
