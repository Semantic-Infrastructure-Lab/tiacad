"""
Embedded `expect:` contract checking (VALIDATION_STRENGTHENING.md section 4.1).

Reads the optional `expect:` block from a parsed TiaCADDocument and checks it
against the actual built geometry: volume, bounding box, watertightness,
connected-component count, and named-part relations (flush faces, coaxial
axes). The model becomes the single source of truth for its own correctness;
one generic pytest test (test_embedded_contracts.py) discovers and runs every
model that declares an expect: block instead of requiring hand-written
per-example tests.
"""

import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from ..backend_support import require_cadquery_part
from ..part import Part, PartRegistry
from ..spatial_resolver import SpatialResolver, SpatialResolverError
from .dimensions import get_volume, DimensionError

DEFAULT_LENGTH_TOL = 0.1  # mm
DEFAULT_VOLUME_TOL = 1.0  # mm^3 floor; actual tolerance is max(this, 1% of expected)


class ContractError(Exception):
    """Raised when a document has no expect: block to check, or it can't be resolved."""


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


def get_manifold_stats(part: Part) -> Dict[str, Any]:
    """Watertightness (BREP) + disjoint-body count (BREP solids).

    ``watertight`` is a BREP-level validity check (OCCT's
    ``BRepCheck_Analyzer``, exposed by CadQuery as ``Shape.isValid()``): every
    solid in the part must be free of topological/geometric defects (gaps,
    self-intersections, open shells). This replaced an STL-export +
    ``trimesh.is_watertight`` round-trip that produced false negatives on any
    solid with curved surfaces sharing a seam or fillet blend — OCCT's
    tessellation leaves pole-seam/blend vertices unwelded, so the mesh reports
    disconnected islands even though the BREP solid is provably closed and
    correct. See KNOWN_LIMITATIONS.md #8.

    ``components`` is the BREP solid count — the correct disjoint-body signal
    (see :func:`count_solids`). ``mesh_islands`` is retained for diagnostics
    only: it is the old ``trimesh.split`` count, which over-counts hollow
    bodies and is *not* used for the ``expect: components:`` contract check.
    """
    import trimesh

    require_cadquery_part(part, "Contract check (watertight/components)")

    vals = part.geometry.vals()
    watertight = all(v.isValid() for v in vals)
    solids = count_solids(part)
    with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        part.geometry.val().exportStl(str(tmp_path))
        mesh = trimesh.load(str(tmp_path))
        mesh_islands = len(mesh.split(only_watertight=False))
        return {
            'watertight': watertight,
            'components': solids,
            'mesh_islands': mesh_islands,
        }
    finally:
        tmp_path.unlink(missing_ok=True)


def resolve_contract_part(doc, expect: Dict[str, Any]) -> Tuple[Part, str]:
    """Resolve the part an expect: block refers to (its `final` key, or the doc's default)."""
    if isinstance(expect, list):          # language: the first piece an expect(...) names
        part_name = next((e['final'] for e in expect if 'final' in e), None)
    else:
        part_name = expect.get('final')
    if part_name is None:
        part_name = doc.default_part_name()
    return doc.parts.get(part_name), part_name


def _check_relation(
    resolver: SpatialResolver, relation: Dict[str, Any], tol_length: float
) -> Optional[ContractViolation]:
    if 'flush' in relation:
        a_spec, b_spec = relation['flush']
        gap = relation.get('gap', 0.0)
        try:
            a = resolver.resolve(a_spec)
            b = resolver.resolve(b_spec)
        except SpatialResolverError as e:
            return ContractViolation('flush', f"could not resolve {a_spec!r}/{b_spec!r}: {e}")

        if a.orientation is None or b.orientation is None:
            return ContractViolation('flush', f"{a_spec!r}/{b_spec!r} are not faces (no orientation)")

        normal_a = a.orientation / np.linalg.norm(a.orientation)
        normal_b = b.orientation / np.linalg.norm(b.orientation)
        alignment = float(np.dot(normal_a, normal_b))
        if alignment > -0.999:
            return ContractViolation(
                'flush', f"{a_spec!r}/{b_spec!r} normals not opposed (dot={alignment:.4f})"
            )

        offset_a = float(np.dot(a.position, normal_a))
        offset_b = float(np.dot(b.position, normal_a))
        actual_gap = offset_b - offset_a
        if abs(actual_gap - gap) > tol_length:
            return ContractViolation(
                'flush',
                f"{a_spec!r}/{b_spec!r} gap={actual_gap:.4f} expected {gap} (tol {tol_length})",
            )
        return None

    if 'coaxial' in relation:
        a_spec, b_spec = relation['coaxial']
        try:
            a = resolver.resolve(a_spec)
            b = resolver.resolve(b_spec)
        except SpatialResolverError as e:
            return ContractViolation('coaxial', f"could not resolve {a_spec!r}/{b_spec!r}: {e}")

        if a.orientation is None or b.orientation is None:
            return ContractViolation('coaxial', f"{a_spec!r}/{b_spec!r} are not axes (no orientation)")

        dir_a = a.orientation / np.linalg.norm(a.orientation)
        dir_b = b.orientation / np.linalg.norm(b.orientation)
        parallel = abs(float(np.dot(dir_a, dir_b)))
        if parallel < 0.999:
            return ContractViolation(
                'coaxial', f"{a_spec!r}/{b_spec!r} directions not parallel (|dot|={parallel:.4f})"
            )

        offset = b.position - a.position
        perp = offset - np.dot(offset, dir_a) * dir_a
        distance = float(np.linalg.norm(perp))
        if distance > tol_length:
            return ContractViolation(
                'coaxial', f"{a_spec!r}/{b_spec!r} off-axis by {distance:.4f} (tol {tol_length})"
            )
        return None

    return ContractViolation('relation', f"unrecognized relation keys: {list(relation.keys())}")


def _check_clearance(doc, relation: Dict[str, Any], tol_length: float) -> Optional[ContractViolation]:
    """Solid-to-solid minimum distance between two named parts must lie in [min, max].

    Complements ``no_overlap``: that proves a clearance is not negative, this
    proves it is the designed value. Uses the backend's exact minimum distance
    (0.0 for touching or interpenetrating parts), with ``tol.length`` slack on
    both bounds. At least one of ``min`` / ``max`` is required.
    """
    pair = relation['clearance']
    if not isinstance(pair, (list, tuple)) or len(pair) != 2:
        return ContractViolation('clearance', f"expected a 2-element [partA, partB] pair, got {pair!r}")
    lo, hi = relation.get('min'), relation.get('max')
    if lo is None and hi is None:
        return ContractViolation('clearance', f"{list(pair)!r} needs at least one of min / max")
    a_name, b_name = pair
    if not doc.parts.exists(a_name) or not doc.parts.exists(b_name):
        return ContractViolation(
            'clearance',
            f"part(s) not found: {a_name!r}={doc.parts.exists(a_name)}, {b_name!r}={doc.parts.exists(b_name)}",
        )
    a_part = doc.parts.get(a_name)
    b_part = doc.parts.get(b_name)
    try:
        distance = float(a_part.backend.get_distance(a_part.geometry, b_part.geometry))
    except Exception as e:  # noqa: BLE001 - surface any measure failure as a violation
        return ContractViolation('clearance', f"could not measure {a_name!r}/{b_name!r}: {e}")

    if lo is not None and distance < lo - tol_length:
        note = " (parts touch or interpenetrate)" if distance <= tol_length else ""
        return ContractViolation(
            'clearance',
            f"{a_name!r}/{b_name!r} distance={distance:.4f} below min {lo} (tol {tol_length}){note}",
        )
    if hi is not None and distance > hi + tol_length:
        return ContractViolation(
            'clearance',
            f"{a_name!r}/{b_name!r} distance={distance:.4f} above max {hi} (tol {tol_length})",
        )
    return None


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


def _check_no_overlap(doc, pair: List[str], tol_volume: float) -> Optional[ContractViolation]:
    """No-interpenetration check: sum of two named parts' volumes must equal
    the volume of their union, within tolerance. Parts that only touch (or
    don't touch at all) satisfy this; parts that interpenetrate have a
    positive-volume intersection, so union < sum and the check fails.

    This is deliberately a *pairwise* check on ``doc.parts`` (the individual
    built parts, before any assembly-level boolean), not on the final
    exported/composited part — it exists to catch stacked/adjacent assembly
    members overlapping each other, the class flush/coaxial relations alone
    don't rule out (two parts can be coaxial and flush-adjacent on one face
    while still overlapping through the interior).
    """
    if len(pair) != 2:
        return ContractViolation('no_overlap', f"expected a 2-element [partA, partB] pair, got {pair!r}")
    a_name, b_name = pair
    if not doc.parts.exists(a_name) or not doc.parts.exists(b_name):
        return ContractViolation(
            'no_overlap',
            f"part(s) not found: {a_name!r}={doc.parts.exists(a_name)}, {b_name!r}={doc.parts.exists(b_name)}",
        )
    a_part = doc.parts.get(a_name)
    b_part = doc.parts.get(b_name)
    try:
        vol_a = get_volume(a_part)
        vol_b = get_volume(b_part)
        union_geom = a_part.geometry.union(b_part.geometry)
        union_part = Part(name=f"{a_name}+{b_name}", geometry=union_geom, backend=a_part.backend)
        vol_union = get_volume(union_part)
    except Exception as e:  # noqa: BLE001 - surface any build/measure failure as a violation
        return ContractViolation('no_overlap', f"could not measure {a_name!r}/{b_name!r}: {e}")

    overlap = (vol_a + vol_b) - vol_union
    if overlap > tol_volume:
        return ContractViolation(
            'no_overlap',
            f"{a_name!r}/{b_name!r} interpenetrate: vol(A)+vol(B)={vol_a + vol_b:.4f} "
            f"vol(union)={vol_union:.4f} overlap={overlap:.4f} (tol {tol_volume:.4f})",
        )
    return None


def _check_part(part, expect: Dict[str, Any]) -> List[ContractViolation]:
    """volume, bbox, thickness, watertight and components of one part."""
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

    if 'watertight' in expect or 'components' in expect:
        try:
            stats = get_manifold_stats(part)
        except Exception as e:
            violations.append(ContractViolation('manifold', f"could not compute manifold stats: {e}"))
        else:
            if 'watertight' in expect and stats['watertight'] != expect['watertight']:
                violations.append(ContractViolation(
                    'watertight', f"actual={stats['watertight']} expected={expect['watertight']}"
                ))
            if 'components' in expect and stats['components'] != expect['components']:
                violations.append(ContractViolation(
                    'components', f"actual={stats['components']} expected={expect['components']}"
                ))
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


def _check_language_contract(doc, entries: List[Dict[str, Any]]) -> ContractResult:
    """Check the expect(...) statements of a TiaCAD language document.

    A piece entry is {'final': name, 'line': n, volume/bbox/solids/watertight/thickness/tol/sides},
    checked like a YAML expect: block. A default entry {'final': name, 'defaults': True,
    'one_solid': bool} is added for every exported piece (_check_defaults). A relation entry is {'relation': kind, 'measure': callable,
    'line': n, 'label': text, min/max/tol}: the evaluator measures it (it can involve marks and
    unnamed expressions such as move(divider, z=1)), and the result is compared here."""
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


def check_contract(doc) -> ContractResult:
    """
    Check a parsed TiaCADDocument's embedded expect: block against its built
    geometry.

    Raises:
        ContractError: If the document has no expect: block, or the named
            final part / relation references can't be resolved.
    """
    expect = getattr(doc, 'expect', {}) or {}
    if not expect:
        raise ContractError("document has no expect: block")
    if isinstance(expect, list):          # the TiaCAD language: one entry per expect(...) statement
        return _check_language_contract(doc, expect)

    part, part_name = resolve_contract_part(doc, expect)
    tol = expect.get('tol', {})
    tol_length = tol.get('length', DEFAULT_LENGTH_TOL)
    violations: List[ContractViolation] = _check_part(part, expect)

    if expect.get('relations'):
        resolver = SpatialResolver(doc.parts, doc.references)
        for relation in expect['relations']:
            if 'clearance' in relation:
                violation = _check_clearance(doc, relation, tol_length)
            else:
                violation = _check_relation(resolver, relation, tol_length)
            if violation is not None:
                violations.append(violation)

    if expect.get('no_overlap'):
        tol_volume_overlap = tol.get('volume', DEFAULT_VOLUME_TOL)
        for pair in expect['no_overlap']:
            violation = _check_no_overlap(doc, pair, tol_volume_overlap)
            if violation is not None:
                violations.append(violation)

    return ContractResult(ok=not violations, part_name=part_name, violations=violations)


def assert_contract(doc) -> None:
    """Check a document's expect: block, raising AssertionError with a readable summary on failure."""
    result = check_contract(doc)
    assert result.ok, result.summary()


def discover_models_with_expect(*roots: str) -> List[str]:
    """Find every model under the given roots that states a contract: a top-level expect: block
    (YAML) or an expect(...) statement (the TiaCAD language)."""
    import re
    import yaml as _yaml
    from ..loader import LANGUAGE, detect_format

    found = []
    for root in roots:
        root_path = Path(root)
        if not root_path.exists():
            continue
        for pattern in ('*.yaml', '*.yml', '*.tiacad'):
            for path in sorted(root_path.rglob(pattern)):
                try:
                    text = path.read_text(encoding='utf-8')
                    if detect_format(text) == LANGUAGE:
                        if re.search(r'^expect\(', text, re.M):
                            found.append(str(path))
                        continue
                    data = _yaml.safe_load(text)
                except Exception:
                    continue
                if isinstance(data, dict) and data.get('expect'):
                    found.append(str(path))
    return found


def write_contract_yaml(doc, part_name: Optional[str] = None) -> str:
    """
    Seed an expect: YAML block from a document's current build, for a human to
    review before pasting into the model file (`tiacad audit --write-contract`).
    """
    if part_name is None:
        part_name = doc.default_part_name()

    part = doc.parts.get(part_name)
    bounds = part.get_bounds()
    bbox = [
        round(bounds['max'][0] - bounds['min'][0], 3),
        round(bounds['max'][1] - bounds['min'][1], 3),
        round(bounds['max'][2] - bounds['min'][2], 3),
    ]
    volume = round(get_volume(part), 3)
    stats = get_manifold_stats(part)

    lines = [
        "expect:",
        f"  final: {part_name}",
        f"  volume: {volume}",
        f"  bbox: [{bbox[0]}, {bbox[1]}, {bbox[2]}]",
        f"  watertight: {str(stats['watertight']).lower()}",
        f"  components: {stats['components']}",
    ]
    return "\n".join(lines)
