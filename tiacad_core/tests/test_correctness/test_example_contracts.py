"""
Example Geometric Contracts

Tests that lock in the expected geometric output for example YAML files.
Catches "built but wrong" errors that visual regression cannot detect:
  - Wrong dimensions (a 50mm box built as 100mm)
  - Boolean that silently failed (volume unchanged after subtract)
  - Zero-volume geometry (sweep or revolve produced nothing)

Audit ground truth established 2026-03-15 (session: sutegaku-0315).
Run `tiacad audit examples/*.yaml` to regenerate.

Two tiers:
  1. Volume sanity — every buildable example: final part has positive volume
  2. Dimensional contracts — key examples with independently verifiable values
"""

import pytest
from pathlib import Path

from tiacad_core.loader import load_model
from tiacad_core.parser.tiacad_parser import TiaCADParser
from tiacad_core.testing.dimensions import get_dimensions

EXAMPLES = Path(__file__).parents[3] / "examples"


def _parse_and_measure_final(filename: str):
    """Parse a YAML, build it, return (dims_dict, final_part_name).

    Selection priority:
      1. Last operation result (most common — final boolean/transform)
      2. First visible part (fallback for part-only designs)
    """
    path = EXAMPLES / filename
    doc = TiaCADParser.parse_file(str(path))
    if doc.operations:
        final_name = list(doc.operations.keys())[-1]
    else:
        parts = [p for p in doc.parts.list_parts() if not p.startswith("_")]
        final_name = parts[0]
    part = doc.parts.get(final_name)
    dims = get_dimensions(part)
    return dims, final_name


# ---------------------------------------------------------------------------
# Tier 1: Volume sanity — every buildable example must have positive volume
# ---------------------------------------------------------------------------

# Ground truth from audit 2026-03-15. Volume > 0 = geometry was produced.
# fmt: off
BUILDABLE_EXAMPLES = [
    "bottle_revolve.yaml",
    "bracket_with_hole.yaml",
    "chamfered_bracket.yaml",
    "color_demo.yaml",
    "color_showcase.yaml",
    "dag_test_simple.yaml",
    "formats_demo.yaml",
    "mounting_plate_with_bolt_circle.yaml",
    "multi_material_demo.yaml",
    "pipe_sweep_simple.yaml",
    "rounded_mounting_plate.yaml",
    "simple_box.yaml",
    "simple_extrude.yaml",
    "simple_guitar_hanger.yaml",
    "transition_loft.yaml",
    "v3_simple_box.yaml",
]
# fmt: on

# Known failures — intentional or documented OCCT limitations, not TiaCAD bugs.
KNOWN_FAILURES = {
    "dag_test_cycle.yaml": "intentional: cycle detection test",
    "error_demo.yaml": "intentional: error handling demo",
}


@pytest.mark.parametrize("filename", BUILDABLE_EXAMPLES)
def test_example_builds_with_positive_volume(filename):
    """Every example in BUILDABLE_EXAMPLES must produce a final part with positive volume."""
    dims, final_name = _parse_and_measure_final(filename)
    assert dims["volume"] > 0, (
        f"{filename}: final part '{final_name}' has non-positive volume {dims['volume']:.2f} mm³ — "
        f"geometry was not produced (silent boolean failure, zero-depth extrude, or build error)"
    )


# ---------------------------------------------------------------------------
# Tier 2: Dimensional contracts — independently verifiable expected values
#
# These are examples where the expected geometry can be derived directly
# from the YAML parameters, not just "whatever the snapshot says."
# Tolerance: 0.5mm (CadQuery tessellation rounds small values).
# ---------------------------------------------------------------------------

TOL = 0.5  # mm tolerance for all dimensional checks
VOL_TOL = 50  # mm³ tolerance for volume checks


class TestV3SimpleBox:
    """v3_simple_box.yaml: base=100×100×10 (vol=100k), top=50×50×20 (vol=50k)."""

    def _parse(self):
        return TiaCADParser.parse_file(str(EXAMPLES / "v3_simple_box.yaml"))

    def test_base_volume(self):
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("base"))
        assert dims["volume"] == pytest.approx(100_000.0, abs=VOL_TOL)


# ---------------------------------------------------------------------------
# Tier 2: m3_nut stdlib component — polygon primitive geometric contracts
# ---------------------------------------------------------------------------

import math as _math
_NUT_STDLIB = Path(__file__).parents[3] / "tiacad_core" / "stdlib" / "hardware" / "m3_nut.tiacad"


class TestM3NutContracts:
    """
    tiacad_core/stdlib/hardware/m3_nut.tiacad: ISO 4032 M3 hex nut.

    Parameters (defaults): diameter=6.35, thickness=2.4, bore_radius=1.5
    Expected geometry:
      - hex_body: hexagonal prism, circumscribed diameter=6.35, height=2.4
      - bore: cylinder r=1.5, height≈2.41 (slight oversize for clean cut)
      - nut (boolean difference): positive volume, outer = hex dims
    """

    def _parse(self):
        return load_model(str(_NUT_STDLIB))

    def test_hex_body_builds(self):
        doc = self._parse()
        assert doc.parts.get("hex_body") is not None

    def test_nut_has_positive_volume(self):
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("nut"))
        assert dims["volume"] > 0

    def test_nut_height_matches_thickness(self):
        """Thickness=2.4 → nut Z extent ≈ 2.4mm."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("nut"))
        assert dims["z"] == pytest.approx(2.4, abs=TOL)

    def test_nut_volume_less_than_full_hex(self):
        """Bore must remove material — nut.vol < hex_body.vol."""
        doc = self._parse()
        body_vol = get_dimensions(doc.parts.get("hex_body"))["volume"]
        nut_vol = get_dimensions(doc.parts.get("nut"))["volume"]
        assert nut_vol < body_vol

    def test_bore_volume_matches_formula(self):
        """bore: cylinder r=1.5, h≈2.41 → vol = π × 1.5² × 2.41 ≈ 17.0mm³."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("bore"))
        expected = _math.pi * 1.5**2 * 2.41
        assert dims["volume"] == pytest.approx(expected, abs=0.5)

    def test_hex_body_across_flats_matches_iso4032(self):
        """ISO 4032 M3 AF = 5.5mm. Regression guard for the 2026-07-10 _build_polygon
        circumscribed-flag inversion bug that built every stdlib hex nut ~15% oversized
        across flats (AF came out equal to the tip-to-tip diameter, 6.35mm, instead)."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("hex_body"))
        assert dims["y"] == pytest.approx(5.5, abs=0.02)


# Tier 2: m4_nut stdlib component
# ---------------------------------------------------------------------------

_M4_NUT_STDLIB = Path(__file__).parents[3] / "tiacad_core" / "stdlib" / "hardware" / "m4_nut.tiacad"


class TestM4NutContracts:
    """
    tiacad_core/stdlib/hardware/m4_nut.tiacad: ISO 4032 M4 hex nut.

    Parameters (defaults): diameter=8.08, thickness=3.2, bore_radius=2.0
    AF=7mm → circumscribed=7/cos(30°)≈8.08mm
    """

    def _parse(self):
        return load_model(str(_M4_NUT_STDLIB))

    def test_hex_body_builds(self):
        doc = self._parse()
        assert doc.parts.get("hex_body") is not None

    def test_nut_has_positive_volume(self):
        doc = self._parse()
        assert get_dimensions(doc.parts.get("nut"))["volume"] > 0

    def test_nut_height_matches_thickness(self):
        """Thickness=3.2 → nut Z extent ≈ 3.2mm."""
        doc = self._parse()
        assert get_dimensions(doc.parts.get("nut"))["z"] == pytest.approx(3.2, abs=TOL)

    def test_nut_volume_less_than_hex_body(self):
        """Bore must remove material."""
        doc = self._parse()
        body_vol = get_dimensions(doc.parts.get("hex_body"))["volume"]
        nut_vol = get_dimensions(doc.parts.get("nut"))["volume"]
        assert nut_vol < body_vol

    def test_bore_volume_matches_formula(self):
        """bore: cylinder r=2.0, h≈3.21 → vol = π × 2.0² × 3.21 ≈ 40.3mm³."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("bore"))
        expected = _math.pi * 2.0**2 * 3.21
        assert dims["volume"] == pytest.approx(expected, abs=0.5)

    def test_hex_body_across_flats_matches_iso4032(self):
        """ISO 4032 M4 AF = 7.0mm. See TestM3NutContracts for the bug this guards."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("hex_body"))
        assert dims["y"] == pytest.approx(7.0, abs=0.02)


# Tier 2: m5_nut stdlib component
# ---------------------------------------------------------------------------

_M5_NUT_STDLIB = Path(__file__).parents[3] / "tiacad_core" / "stdlib" / "hardware" / "m5_nut.tiacad"


class TestM5NutContracts:
    """
    tiacad_core/stdlib/hardware/m5_nut.tiacad: ISO 4032 M5 hex nut.

    Parameters (defaults): diameter=9.24, thickness=4.7, bore_radius=2.5
    AF=8mm → circumscribed=8/cos(30°)≈9.24mm
    """

    def _parse(self):
        return load_model(str(_M5_NUT_STDLIB))

    def test_hex_body_builds(self):
        doc = self._parse()
        assert doc.parts.get("hex_body") is not None

    def test_nut_has_positive_volume(self):
        doc = self._parse()
        assert get_dimensions(doc.parts.get("nut"))["volume"] > 0

    def test_nut_height_matches_thickness(self):
        """Thickness=4.7 → nut Z extent ≈ 4.7mm."""
        doc = self._parse()
        assert get_dimensions(doc.parts.get("nut"))["z"] == pytest.approx(4.7, abs=TOL)

    def test_nut_volume_less_than_hex_body(self):
        """Bore must remove material."""
        doc = self._parse()
        body_vol = get_dimensions(doc.parts.get("hex_body"))["volume"]
        nut_vol = get_dimensions(doc.parts.get("nut"))["volume"]
        assert nut_vol < body_vol

    def test_bore_volume_matches_formula(self):
        """bore: cylinder r=2.5, h≈4.71 → vol = π × 2.5² × 4.71 ≈ 92.5mm³."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("bore"))
        expected = _math.pi * 2.5**2 * 4.71
        assert dims["volume"] == pytest.approx(expected, abs=0.5)

    def test_hex_body_across_flats_matches_iso4032(self):
        """ISO 4032 M5 AF = 8.0mm. See TestM3NutContracts for the bug this guards."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("hex_body"))
        assert dims["y"] == pytest.approx(8.0, abs=0.02)


# Tier 2: m6_nut stdlib component
# ---------------------------------------------------------------------------

_M6_NUT_STDLIB = Path(__file__).parents[3] / "tiacad_core" / "stdlib" / "hardware" / "m6_nut.tiacad"


class TestM6NutContracts:
    """
    tiacad_core/stdlib/hardware/m6_nut.tiacad: ISO 4032 M6 hex nut.

    Parameters (defaults): diameter=11.55, thickness=5.2, bore_radius=3.0
    AF=10mm → circumscribed=10/cos(30°)≈11.55mm
    """

    def _parse(self):
        return load_model(str(_M6_NUT_STDLIB))

    def test_hex_body_builds(self):
        doc = self._parse()
        assert doc.parts.get("hex_body") is not None

    def test_nut_has_positive_volume(self):
        doc = self._parse()
        assert get_dimensions(doc.parts.get("nut"))["volume"] > 0

    def test_nut_height_matches_thickness(self):
        """Thickness=5.2 → nut Z extent ≈ 5.2mm."""
        doc = self._parse()
        assert get_dimensions(doc.parts.get("nut"))["z"] == pytest.approx(5.2, abs=TOL)

    def test_nut_volume_less_than_hex_body(self):
        """Bore must remove material."""
        doc = self._parse()
        body_vol = get_dimensions(doc.parts.get("hex_body"))["volume"]
        nut_vol = get_dimensions(doc.parts.get("nut"))["volume"]
        assert nut_vol < body_vol

    def test_bore_volume_matches_formula(self):
        """bore: cylinder r=3.0, h≈5.21 → vol = π × 3.0² × 5.21 ≈ 147.3mm³."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("bore"))
        expected = _math.pi * 3.0**2 * 5.21
        assert dims["volume"] == pytest.approx(expected, abs=0.5)

    def test_hex_body_across_flats_matches_iso4032(self):
        """ISO 4032 M6 AF = 10.0mm. See TestM3NutContracts for the bug this guards."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("hex_body"))
        assert dims["y"] == pytest.approx(10.0, abs=0.02)


# Tier 2: pcb_standoff_assembly — correctly positioned multi-component assembly
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Tier 2: rounded_mounting_plate — edge fillets reduce volume vs bolt-circle variant
# ---------------------------------------------------------------------------

class TestRoundedMountingPlate:
    """
    examples/rounded_mounting_plate.yaml: same plate_width=150, plate_thickness=8.
    Adds edge_fillet_radius=2.0 on all edges → slightly less volume than non-rounded variant.
    """

    def test_volume_less_than_sharp_edge_variant(self):
        """Fillets remove corner material → less volume than bolt-circle plate."""
        dims_rounded, _ = _parse_and_measure_final("rounded_mounting_plate.yaml")
        dims_sharp, _ = _parse_and_measure_final("mounting_plate_with_bolt_circle.yaml")
        assert dims_rounded["volume"] < dims_sharp["volume"]


# ---------------------------------------------------------------------------
# Tier 2: simple_guitar_hanger — wall plate + beam + 2 tilted arms
# ---------------------------------------------------------------------------

class TestSimpleGuitarHanger:
    """
    examples/simple_guitar_hanger.yaml:
    plate_w=100, plate_h=100, plate_t=12, beam_w=32, beam_h=24, beam_len=75,
    arm_w=22, arm_h=16, arm_len=70.

    The wall plate (box width=100, depth=100, height=12) dominates X extent:
      W = plate_w = 100.

    Volume: union of all 4 parts. Sum of part volumes (no overlaps):
      plate:  100 × 100 × 12 = 120,000mm³  (box: X=100, Y=100, Z=12)
      beam:   32 × 75 × 24  =  57,600mm³   (box: X=32, Y=24, Z=75... actually Y=beam_len)
      2 arms: 2 × (22 × 16 × 70) = 49,280mm³
      total = 226,880mm³ (upper bound; union with overlaps gives less)
    """

    def test_volume_below_sum_of_parts(self):
        """Union with overlaps: vol < plate+beam+2arms = 226,880mm³."""
        dims, _ = _parse_and_measure_final("simple_guitar_hanger.yaml")
        assert dims["volume"] < 226_880.0

    def test_volume_above_plate_alone(self):
        """Hanger must include beam and arms: vol > plate volume = 120,000mm³."""
        dims, _ = _parse_and_measure_final("simple_guitar_hanger.yaml")
        assert dims["volume"] > 120_000.0
