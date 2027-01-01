"""
Tier 4 — Assembly relational contracts (VALIDATION_STRENGTHENING.md section 3).

Proves parts are in the right place *relative to each other* -- the thing
single-part volume/bbox and visual regression both miss. The Tier 4 corpus
(`examples/validation/T4_*.tiacad`) is already discovered and checked
by the generic `test_embedded_contracts.py::test_embedded_contract` -- every
model with an `expect:` block, `relations:` included, is validated there with
no per-example test code required (the whole point of section 4.1). This file
does NOT duplicate that generic sweep.

What this file adds instead is direct, synthetic regression coverage for the
contract *engine* pieces that are new as of this session and have no other
direct unit test:

  - `no_overlap` (VALIDATION_STRENGTHENING.md section 3's "no-interpenetration"
    check): sum of two named parts' volumes must equal the volume of their
    union, within tolerance. Built from first principles here (not read off
    an example) so a broken implementation that vacuously passes on every
    corpus model would still be caught.
  - The Tier 4 corpus's specific relation claims, hand-verified independently
    of `check_contract` (direct `get_bounds()` calls) as a second, less
    trusting check on top of the generic contract sweep.

Author: TIA
"""

from pathlib import Path

import cadquery as cq
import pytest

from tiacad_core.geometry import CadQueryBackend
from tiacad_core.loader import load_model
from tiacad_core.part import Part
from tiacad_core.testing.contracts import _check_part, check_contract

VALIDATION_DIR = Path(__file__).parent.parent.parent.parent / "examples" / "validation"
EXAMPLES_DIR = Path(__file__).parent.parent.parent.parent / "examples"


def _cq_part(name: str, wp: cq.Workplane) -> Part:
    return Part(name=name, geometry=wp, backend=CadQueryBackend())


def _model(tmp_path, offset, check):
    """Two 10 mm cubes side by side, their centres `offset` apart, so the true gap is offset - 10."""
    path = tmp_path / "two.tiacad"
    path.write_text(f"a = box(width=10, depth=10, height=10)\nb = move(a, toward=right, by={offset})\nexpect({check})\nexport(a)\n")
    return check_contract(load_model(path))


@pytest.mark.parametrize("offset, check, ok", [
    (10, "no_overlap(a, b)", True),                          # they share one face and no volume
    (50, "no_overlap(a, b)", True),
    (5, "no_overlap(a, b)", False),
    (12, "clearance(a, b), min=1.5, max=2.5", True),
    (12, "clearance(a, b), min=2.5", False),
    (12, "clearance(a, b), max=1.5", False),
    (12, "clearance(a, b), min=2.05", True),                 # inside the 0.1 mm allowed by default
    (12, "clearance(a, b), min=2.05, tol=0.01", False),
    (10, "clearance(a, b), min=0.5", False),                 # touching is a gap of 0
    (5, "clearance(a, b), min=0.5", False),                  # and so is running into each other
])
def test_a_relation_holds_or_fails_as_the_distance_says(tmp_path, offset, check, ok):
    result = _model(tmp_path, offset, check)
    assert result.ok is ok
    assert {v.check for v in result.violations} <= {check.split("(")[0]}


class TestThicknessContract:
    """expect(piece, thickness_min=) (contracts.py::_check_thickness), against a shelled box
    whose every wall is exactly 1.0 mm."""

    @staticmethod
    def _violations(thickness, tol=None, wall=1.0):
        shelled = cq.Workplane("XY").box(20, 20, 20).faces(">Z").shell(-wall)
        return _check_part(_cq_part("box", shelled), {"thickness": thickness, "tol": tol or {}})

    def test_wall_at_or_above_min_passes(self):
        assert not self._violations({"min": 0.8})
        assert not self._violations({"min": 1.0})

    def test_wall_below_min_fails_with_measured_value_and_location(self):
        found = self._violations({"min": 1.5})
        assert found
        violation = next(v for v in found if v.check == "thickness")
        assert "1.0" in violation.message and "below min 1.5" in violation.message and "near (" in violation.message

    def test_length_tol_is_slack_on_the_minimum(self):
        # 1.0 mm wall vs min 1.05: passes at the default 0.1 tol, fails at 0.01
        assert not self._violations({"min": 1.05})
        assert self._violations({"min": 1.05}, tol={"length": 0.01})

    def test_thinner_wall_is_caught(self):
        assert self._violations({"min": 0.8}, wall=0.5)

    @pytest.mark.parametrize("bad", [{}, {"min": "thin"}, {"max": 2}, "0.8", None])
    def test_malformed_spec_is_a_violation_not_a_crash(self, bad):
        found = self._violations(bad)
        assert found
        assert any(v.check == "thickness" for v in found)


class TestT4CorpusHandVerified:
    """Second, independently-derived check on the Tier 4 corpus's relational
    claims -- direct get_bounds() math, not a call through check_contract().
    Cross-checks the generic contract sweep in test_embedded_contracts.py
    rather than trusting it blindly (this session's stated verification bar)."""

    def test_standoff_stack_is_coaxial_and_flush(self):
        doc = load_model(str(VALIDATION_DIR / "T4_standoff_stack.tiacad"))
        plate = doc.parts.get("plate").get_bounds()
        standoff = doc.parts.get("standoff_pos").get_bounds()
        spacer = doc.parts.get("spacer_pos").get_bounds()
        screw = doc.parts.get("screw_pos").get_bounds()

        # Flush stacking: each interface has zero gap.
        assert plate["max"][2] == pytest.approx(standoff["min"][2], abs=1e-6)
        assert standoff["max"][2] == pytest.approx(spacer["min"][2], abs=1e-6)

        # Coaxial: all three share the same (X, Y) center line.
        for part_bounds in (standoff, spacer, screw):
            cx = (part_bounds["min"][0] + part_bounds["max"][0]) / 2
            cy = (part_bounds["min"][1] + part_bounds["max"][1]) / 2
            assert cx == pytest.approx(0.0, abs=1e-6)
            assert cy == pytest.approx(0.0, abs=1e-6)

    def test_bolted_bracket_shaft_clears_hole_and_head_sits_flush(self):
        doc = load_model(str(VALIDATION_DIR / "T4_bolted_bracket.tiacad"))
        bracket = doc.parts.get("bracket_with_hole").get_bounds()
        head = doc.parts.get("bolt_head_pos").get_bounds()
        shaft = doc.parts.get("bolt_shaft_pos").get_bounds()

        # Head sits exactly flush on the bracket's top face.
        assert bracket["max"][2] == pytest.approx(head["min"][2], abs=1e-6)

        # Shaft radius stays within the hole radius (clearance fit, not a
        # collision) -- shaft's X/Y half-extent must be <= the hole's (3.0).
        shaft_radius = (shaft["max"][0] - shaft["min"][0]) / 2
        assert shaft_radius < 3.0


def test_at_least_one_t4_model_present():
    """Guards against an empty/renamed corpus silently making this file's
    hand-verification tests vacuous (all `parse_file` calls above would
    FileNotFoundError individually, but this gives one clear signal)."""
    assert (VALIDATION_DIR / "T4_standoff_stack.tiacad").exists()
    assert (VALIDATION_DIR / "T4_bolted_bracket.tiacad").exists()
