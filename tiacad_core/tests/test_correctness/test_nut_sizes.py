"""Sizes of the standard library's hex nuts, against ISO 4032 and volumes worked out by formula."""

import math
from pathlib import Path

import pytest

from tiacad_core.loader import load_model
from tiacad_core.testing.dimensions import get_dimensions

TOL = 0.5  # mm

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
        expected = math.pi * 1.5**2 * 2.41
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
        expected = math.pi * 2.0**2 * 3.21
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
        expected = math.pi * 2.5**2 * 4.71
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
        expected = math.pi * 3.0**2 * 5.21
        assert dims["volume"] == pytest.approx(expected, abs=0.5)

    def test_hex_body_across_flats_matches_iso4032(self):
        """ISO 4032 M6 AF = 10.0mm. See TestM3NutContracts for the bug this guards."""
        doc = self._parse()
        dims = get_dimensions(doc.parts.get("hex_body"))
        assert dims["y"] == pytest.approx(10.0, abs=0.02)
