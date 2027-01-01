"""
Determinism gate (VALIDATION_STRENGTHENING.md section 4.4, Tier 2).

Proves the same model always produces the same geometry: build a model N
times and assert stable volume, bounding box, and mesh hash. OCCT
tessellation and boolean ops can be non-deterministic; that silently defeats
every golden-based test (visual and mesh) with flaky failures downstream,
far from the actual cause. This tier catches non-determinism directly, at
the model that produces it.
"""

import hashlib
import math
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from ..backend_support import require_cadquery_part
from ..part import Part
from .contracts import resolve_contract_part
from .dimensions import get_volume

DEFAULT_BUILD_COUNT = 3


class DeterminismError(Exception):
    """Raised when a model can't be built or resolved for a determinism check."""


@dataclass
class BuildSnapshot:
    volume: float
    bbox: List[float]
    mesh_hash: str
    canonical_mesh_hash: str


@dataclass
class DeterminismViolation:
    check: str
    message: str


@dataclass
class DeterminismResult:
    ok: bool
    part_name: str
    snapshots: List[BuildSnapshot] = field(default_factory=list)
    violations: List[DeterminismViolation] = field(default_factory=list)

    def summary(self) -> str:
        if self.ok:
            return f"determinism OK for '{self.part_name}' ({len(self.snapshots)} builds)"
        lines = [f"determinism FAILED for '{self.part_name}' ({len(self.violations)} issue(s)):"]
        for v in self.violations:
            lines.append(f"  - [{v.check}] {v.message}")
        return "\n".join(lines)


def mesh_hash(part: Part) -> str:
    """SHA-256 of the part's exported STL bytes.

    Deliberately hashes the raw export, not a canonicalized form: the point
    of this check is to catch tessellation drift between builds *within the
    same run* (see check_determinism), where a deterministic pipeline must
    reproduce bit-identical output. Used for self-consistency only — do not
    use this for cross-machine golden comparison (see canonical_mesh_hash).
    """
    require_cadquery_part(part, "Determinism check (mesh hash)")
    with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        part.geometry.val().exportStl(str(tmp_path))
        return hashlib.sha256(tmp_path.read_bytes()).hexdigest()
    finally:
        tmp_path.unlink(missing_ok=True)


def canonical_mesh_hash(part: Part, decimals: int = 6) -> str:
    """SHA-256 of the part's tessellated vertex point cloud, order-independent.

    TCAD-VAL-6: raw STL export (see mesh_hash) uses parallel tessellation
    (cadquery's exportStl(parallel=True)), which is non-deterministic in
    triangle *connectivity* across machines/runs even when the sampled
    surface is identical: confirmed via a real GitHub Actions run vs a local
    build of T0_torus.tiacad that every one of 16129 vertices matched exactly
    (nearest-neighbor distance 0.0) while ~35% of the 31752 triangles
    connected those same points differently (an ambiguous-quad-diagonal
    choice at the torus seam). Raw STL hashing treats that as a mismatch;
    it isn't one — the surface didn't change, only which diagonal a
    non-deterministic mesher picked.

    This hashes the rounded, sorted vertex point cloud only (no triangle
    indices), which is the actual invariant: it's insensitive to
    triangulation-order/connectivity noise but still catches any real
    geometry change, which moves points by far more than `decimals` places.
    """
    require_cadquery_part(part, "Determinism check (canonical mesh hash)")
    verts, _triangles = part.geometry.val().tessellate(0.001, 0.1)
    rounded = sorted((round(v.x, decimals), round(v.y, decimals), round(v.z, decimals)) for v in verts)
    return hashlib.sha256(repr(rounded).encode()).hexdigest()


def build_snapshot(path: str, part_name: Optional[str] = None) -> BuildSnapshot:
    """Parse and build `path` from scratch, returning volume/bbox/mesh_hash for its final part."""
    from ..loader import load_model
    doc = load_model(path)
    expect = getattr(doc, 'expect', {}) or {}
    if part_name is None:
        part, resolved_name = resolve_contract_part(doc, expect)
    else:
        part, resolved_name = doc.parts.get(part_name), part_name

    if part is None:
        raise DeterminismError(f"{path}: could not resolve part {resolved_name!r}")

    bounds = part.get_bounds()
    bbox = [
        bounds['max'][0] - bounds['min'][0],
        bounds['max'][1] - bounds['min'][1],
        bounds['max'][2] - bounds['min'][2],
    ]
    return BuildSnapshot(
        volume=get_volume(part),
        bbox=bbox,
        mesh_hash=mesh_hash(part),
        canonical_mesh_hash=canonical_mesh_hash(part),
    )


def check_determinism(path: str, n: int = DEFAULT_BUILD_COUNT) -> DeterminismResult:
    """Build `path` from scratch `n` times and assert every build agrees exactly.

    A deterministic pipeline given identical input and no shared mutable
    state must reproduce bit-identical output — there is no "close enough"
    for this check; any drift, however small, is the failure being tested
    for.
    """
    if n < 2:
        raise ValueError("check_determinism needs at least 2 builds to compare")

    from ..loader import load_model
    doc = load_model(path)
    expect = getattr(doc, 'expect', {}) or {}
    _, part_name = resolve_contract_part(doc, expect)

    snapshots: List[BuildSnapshot] = []
    try:
        for _ in range(n):
            snapshots.append(build_snapshot(path, part_name))
    except DeterminismError as e:
        return DeterminismResult(
            ok=False, part_name=part_name,
            violations=[DeterminismViolation('build', str(e))],
        )

    violations: List[DeterminismViolation] = []
    first = snapshots[0]
    for i, snap in enumerate(snapshots[1:], start=2):
        if snap.volume != first.volume:
            violations.append(DeterminismViolation(
                'volume', f"build 1 volume={first.volume!r} != build {i} volume={snap.volume!r}"
            ))
        if snap.bbox != first.bbox:
            violations.append(DeterminismViolation(
                'bbox', f"build 1 bbox={first.bbox!r} != build {i} bbox={snap.bbox!r}"
            ))
        if snap.mesh_hash != first.mesh_hash:
            violations.append(DeterminismViolation(
                'mesh_hash',
                f"build 1 hash={first.mesh_hash[:12]}... != build {i} hash={snap.mesh_hash[:12]}...",
            ))

    return DeterminismResult(ok=not violations, part_name=part_name, snapshots=snapshots, violations=violations)


def golden_snapshot_dict(snapshot: BuildSnapshot, part_name: str) -> dict:
    """Serialize a BuildSnapshot to the golden_hashes.json entry shape.

    `mesh_hash` is kept for provenance/debugging only (the raw hash observed
    when this golden was captured) and is not gated on — it's expected to
    differ across machines (TCAD-VAL-6). `canonical_mesh_hash` is the
    actual cross-machine invariant checked by check_against_golden.
    """
    return {
        'part': part_name,
        'volume': snapshot.volume,
        'bbox': snapshot.bbox,
        'mesh_hash': snapshot.mesh_hash,
        'canonical_mesh_hash': snapshot.canonical_mesh_hash,
    }


# Another machine's floating point may differ in the last digits (control_knob: 5e-11 of 10062 mm^3 on CI).
# These are as fine as canonical_mesh_hash's rounding; builds on one machine still have to agree exactly.
GOLDEN_VOLUME_REL = 1e-9
GOLDEN_LENGTH_ABS = 1e-6      # mm


def _same_size(a, b) -> bool:
    return bool(a) and len(a) == len(b) and all(math.isclose(x, y, rel_tol=0, abs_tol=GOLDEN_LENGTH_ABS) for x, y in zip(a, b))


def check_against_golden(snapshot: BuildSnapshot, part_name: str, golden: dict) -> List[DeterminismViolation]:
    """Compare a fresh build against a reviewed golden_hashes.json entry."""
    violations: List[DeterminismViolation] = []
    if golden.get('part') != part_name:
        violations.append(DeterminismViolation(
            'golden_part', f"actual={part_name!r} golden={golden.get('part')!r}"
        ))
    if not math.isclose(golden.get('volume', math.nan), snapshot.volume, rel_tol=GOLDEN_VOLUME_REL):
        violations.append(DeterminismViolation(
            'golden_volume', f"actual={snapshot.volume!r} golden={golden.get('volume')!r}"
        ))
    if not _same_size(golden.get('bbox'), snapshot.bbox):
        violations.append(DeterminismViolation(
            'golden_bbox', f"actual={snapshot.bbox!r} golden={golden.get('bbox')!r}"
        ))
    if golden.get('canonical_mesh_hash') != snapshot.canonical_mesh_hash:
        violations.append(DeterminismViolation(
            'golden_canonical_mesh_hash',
            f"actual={snapshot.canonical_mesh_hash[:12]}... "
            f"golden={str(golden.get('canonical_mesh_hash'))[:12]}...",
        ))
    return violations
