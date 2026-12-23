"""`tiacad validate-geometry` — check that built geometry is printable."""

import tempfile
import time
import traceback
from pathlib import Path

from ._common import _echo_overrides, _parse_set_args, _pick_part_to_validate
from .output import Colors, print_error, print_header, print_info, print_success, print_warning


def _collect_geometry_issues(stats: dict, components, args) -> list:
    """Return a list of human-readable issue strings for the given mesh stats."""
    issues = []
    if stats['components'] > 1:
        issues.append(
            f"❌ {stats['components']} disconnected parts (expected 1 for printable model)"
        )
        if args.verbose:
            for i, comp in enumerate(components[:5]):
                issues.append(
                    f"   Component {i+1}: {len(comp.vertices)} vertices, {len(comp.faces)} faces"
                )
            if len(components) > 5:
                issues.append(f"   ... and {len(components) - 5} more")
    if not stats['watertight']:
        issues.append("❌ Mesh not watertight (will cause slicing errors)")
    if stats['volume'] <= 0:
        issues.append(f"❌ Invalid volume: {stats['volume']:.2f} mm³")
    if stats['vertices'] == 0:
        issues.append("❌ Empty mesh (no vertices)")
    if stats['faces'] == 0:
        issues.append("❌ No faces")
    return issues


def _print_geometry_outcome(stats: dict, issues: list, parse_time: float, export_time: float) -> int:
    """Print geometry stats table and outcome. Returns exit code."""
    print()
    print_header("📊 Geometry Analysis")
    print()
    print(f"  Vertices:    {stats['vertices']:,}")
    print(f"  Faces:       {stats['faces']:,}")
    print(f"  Volume:      {stats['volume']:.2f} mm³")
    print(f"  Watertight:  {'✅ Yes' if stats['watertight'] else '❌ No'}")
    print(f"  Components:  {stats['components']}")
    print()

    if not issues:
        print_success("✅ Geometry is valid and printable")
        print()
        print_info(f"Parse time:  {parse_time:.2f}s")
        print_info(f"Export time: {export_time:.2f}s")
        return 0
    else:
        print_error("❌ Geometry validation failed:")
        print()
        for issue in issues:
            print(f"  {issue}")
        print()
        print_warning("💡 Tip: For union operations, ensure parts actually overlap")
        print()
        return 1


def _print_printability(mesh, args) -> None:
    """Advisory print checks (build volume, wall thickness, overhangs); never changes the exit code."""
    from ..validation.printability import (
        DEFAULT_MIN_WALL, DEFAULT_OVERHANG_ANGLE, printability_warnings,
    )

    print_header("🖨  Printability (advisory)")
    print()
    try:
        info, warnings = printability_warnings(
            mesh,
            bed=getattr(args, 'bed_dims', None),
            min_wall=getattr(args, 'min_wall', None) or DEFAULT_MIN_WALL,
            overhang_angle=getattr(args, 'overhang_angle', None) or DEFAULT_OVERHANG_ANGLE,
        )
    except Exception as e:  # advisory: a failed estimate must not fail validation
        print_warning(f"Printability checks skipped: {e}")
        print()
        return
    for line in info:
        print(f"  {line}")
    for line in warnings:
        print_warning(line)
    print()


def _validate_part(args, doc, part_name: str, parse_time: float) -> int:
    """Mesh one part, report on it, and return 1 when it is not printable."""
    import trimesh

    from ..backend_support import require_cadquery_part
    print_info(f"Validating part: {Colors.CYAN}{part_name}{Colors.RESET}")
    part = doc.parts.get(part_name)
    require_cadquery_part(part, "Geometry validation")

    with tempfile.NamedTemporaryFile(suffix='.stl', delete=False) as tmp:
        tmp_path = Path(tmp.name)

    try:
        export_start = time.time()
        part.geometry.val().exportStl(str(tmp_path))
        export_time = time.time() - export_start

        mesh = trimesh.load(str(tmp_path))
        from ..utils.mesh_repair import strip_degenerate_shards
        mesh, shards_removed = strip_degenerate_shards(mesh)
        if shards_removed:
            print_info(
                "Stripped degenerate pole-tessellation shard(s) from the mesh "
                "before analysis (docs/archive/YAML_ENGINE_ISSUES.md #19) — the results "
                "below reflect the repaired geometry."
            )

        components = mesh.split(only_watertight=False)
        stats = {
            'vertices': len(mesh.vertices),
            'faces': len(mesh.faces),
            'volume': mesh.volume,
            'watertight': mesh.is_watertight,
            'components': len(components),
        }
        issues = _collect_geometry_issues(stats, components, args)
        status = _print_geometry_outcome(stats, issues, parse_time, export_time)
        _print_printability(mesh, args)
        return status

    finally:
        tmp_path.unlink(missing_ok=True)


def cmd_validate_geometry(args):
    """
    Validate geometry of built parts for 3D printing.

    Checks:
    - Single connected component (union operations actually merge)
    - Watertight meshes (no holes or gaps)
    - Positive volumes
    - No degenerate faces

    Then reports advisory printability: build-volume fit (--bed), thinnest sampled
    wall (--min-wall) and overhang area (--overhang-angle). These never fail the run.
    """
    from ..loader import load_model
    try:
        import trimesh  # noqa: F401
    except ImportError:
        print_error("trimesh library required for geometry validation")
        print_info("Install with: pip install trimesh")
        return 1

    input_file = Path(args.input)
    if not input_file.exists():
        print_error(f"File not found: {input_file}")
        return 1

    if getattr(args, 'bed', None):
        from ..validation.printability import parse_bed_spec
        try:
            args.bed_dims = parse_bed_spec(args.bed)
        except ValueError as e:
            print_error(str(e))
            return 1

    print_info(f"Validating {Colors.CYAN}{input_file.name}{Colors.RESET}")
    print()

    try:
        overrides = _parse_set_args(getattr(args, 'set', None))
        _echo_overrides(overrides)
        start_time = time.time()
        doc = load_model(str(input_file), param_overrides=overrides)
        parse_time = time.time() - start_time

        exports = doc.export_config.get('exports') or []
        names = exports if exports and not args.part else [_pick_part_to_validate(args, doc)]
        if names == [None]:
            return 1
        return max(_validate_part(args, doc, name, parse_time) for name in names)

    except Exception as e:
        print_error(f"Validation failed: {str(e)}")
        if args.verbose:
            traceback.print_exc()
        return 1
