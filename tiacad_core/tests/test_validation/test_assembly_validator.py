"""
Unit tests for TiaCAD Assembly Validator

Issues and reports, and the rules: unlikely parameters, unused pieces, pieces with almost no size.
"""

import pytest
import cadquery as cq
from tiacad_core.geometry import MockBackend
from tiacad_core.geometry.cadquery_backend import CadQueryBackend
from tiacad_core.part import Part, PartRegistry
from tiacad_core.validation.assembly_validator import (
    AssemblyValidator,
    ValidationReport,
    ValidationIssue,
    Severity
)
from tiacad_core.loader import load_model
from tiacad_core.validation.rules import BoundingBoxRule, ParameterSanityRule, UnusedPartsRule


class TestValidationIssue:
    """Test ValidationIssue data structure"""

    def test_create_issue(self):
        issue = ValidationIssue(
            severity=Severity.ERROR,
            category="geometry",
            message="Test error",
            part_name="test_part",
            suggestion="Fix it"
        )

        assert issue.severity == Severity.ERROR
        assert issue.category == "geometry"
        assert issue.message == "Test error"
        assert issue.part_name == "test_part"
        assert issue.suggestion == "Fix it"

    def test_issue_to_string(self):
        issue = ValidationIssue(
            severity=Severity.WARNING,
            category="connectivity",
            message="Parts disconnected",
            suggestion="Check positions"
        )

        result = str(issue)
        assert "[WARNING]" in result
        assert "(connectivity)" in result
        assert "Parts disconnected" in result
        assert "Check positions" in result

    def test_issue_to_dict(self):
        issue = ValidationIssue(
            severity=Severity.INFO,
            category="parameters",
            message="Info message"
        )

        d = issue.to_dict()
        assert d['severity'] == "INFO"
        assert d['category'] == "parameters"
        assert d['message'] == "Info message"


class TestValidationReport:
    """Test ValidationReport functionality"""

    def test_empty_report(self):
        report = ValidationReport()

        assert report.error_count == 0
        assert report.warning_count == 0
        assert report.info_count == 0
        assert report.passed is True
        assert len(report.issues) == 0

    def test_add_issues(self):
        report = ValidationReport()

        report.add_issue(ValidationIssue(
            severity=Severity.ERROR,
            category="test",
            message="Error 1"
        ))

        report.add_issue(ValidationIssue(
            severity=Severity.WARNING,
            category="test",
            message="Warning 1"
        ))

        report.add_issue(ValidationIssue(
            severity=Severity.INFO,
            category="test",
            message="Info 1"
        ))

        assert report.error_count == 1
        assert report.warning_count == 1
        assert report.info_count == 1
        assert report.passed is False

    def test_report_to_json(self):
        report = ValidationReport()
        report.add_issue(ValidationIssue(
            severity=Severity.ERROR,
            category="test",
            message="Test"
        ))

        json_str = report.to_json()
        assert "ERROR" in json_str
        assert "test" in json_str
        assert "passed" in json_str
        assert "false" in json_str.lower()


class TestAssemblyValidator:
    """Test AssemblyValidator core functionality"""

    def test_create_validator(self):
        validator = AssemblyValidator()
        assert validator.tolerance == 0.1

        validator_custom = AssemblyValidator(tolerance=0.5)
        assert validator_custom.tolerance == 0.5

    def test_parameter_sanity_negative_dimensions(self):
        """Test detection of negative dimensions"""

        class MockDoc:
            parameters = {
                'width': -10,
                'height': 20,
                'length': -5
            }

        issues = ParameterSanityRule().check(MockDoc())

        errors = [i for i in issues if i.severity == Severity.ERROR]
        assert len(errors) >= 1  # Should catch negative width
        assert any('width' in i.message.lower() for i in errors)

    def test_parameter_sanity_zero_dimensions(self):
        """Test detection of zero dimensions"""

        class MockDoc:
            parameters = {
                'beam_width': 0,
                'height': 20
            }

        issues = ParameterSanityRule().check(MockDoc())

        errors = [i for i in issues if i.severity == Severity.ERROR]
        assert len(errors) >= 1
        assert any('beam_width' in i.message for i in errors)

    def test_parameter_sanity_valid_dimensions(self):
        """Test that valid dimensions pass"""

        class MockDoc:
            parameters = {
                'width': 100,
                'height': 75,
                'depth': 10
            }

        issues = ParameterSanityRule().check(MockDoc())

        errors = [i for i in issues if i.severity == Severity.ERROR]
        assert len(errors) == 0

    def test_parameter_sanity_suspiciously_small(self):
        """Test detection of suspiciously small dimensions"""

        class MockDoc:
            parameters = {
                'width': 0.001,  # Very small but not zero
                'height': 20
            }

        issues = ParameterSanityRule().check(MockDoc())

        warnings = [i for i in issues if i.severity == Severity.WARNING]
        assert len(warnings) >= 1
        assert any('small' in i.message.lower() for i in warnings)


class TestBackendAwareValidation:
    """Validation helpers should work with backend-aware Part objects."""

    def test_bounding_box_rule_supports_mock_backend_part(self):
        backend = MockBackend()
        registry = PartRegistry()
        registry.add(Part("mock_box", backend.create_box(10, 30, 20), backend=backend))

        class MockDoc:
            parts = registry

        issues = BoundingBoxRule().check(MockDoc())
        errors = [issue for issue in issues if issue.severity == Severity.WARNING]

        assert errors == []

def test_validation_report_summary(capsys):
    """Test that validation report prints correctly"""
    report = ValidationReport()

    report.add_issue(ValidationIssue(
        severity=Severity.ERROR,
        category="test",
        message="Test error"
    ))

    report.add_issue(ValidationIssue(
        severity=Severity.WARNING,
        category="test",
        message="Test warning"
    ))

    report.print_summary()

    captured = capsys.readouterr()
    assert "ERRORS" in captured.out
    assert "WARNINGS" in captured.out
    assert "Test error" in captured.out
    assert "Test warning" in captured.out


class TestWhereAnIssueIs:
    """Issues say where they are, so a render can point at them."""

    def test_bounding_box_issue_has_world_position(self):
        """
        TCAD-2 follow-on: BoundingBoxRule issues should report world_position
        at the flagged part's own center, so a trust render can point
        directly at the degenerate/oversized part.
        """
        backend = CadQueryBackend()
        sliver = backend.create_box(10, 0.0001, 10)
        part = Part("sliver", sliver, backend=backend)

        rule = BoundingBoxRule()
        issues = rule._check_part_bbox("sliver", part)

        assert len(issues) == 1
        assert issues[0].world_position is not None
        assert issues[0].world_position == rule._part_center(part)

    def test_an_unused_piece_is_named_and_placed(self, tmp_path):
        model = tmp_path / "m.tiacad"
        model.write_text("a = box(width=5, depth=5, height=5)\nspare = box(width=2, depth=2, height=2, cx=20)\n"
                         "guide = box(width=1, depth=1, height=1)\nb = place(a, bottom=guide.top)\nexport(b)\n")
        [issue] = UnusedPartsRule().check(load_model(model))
        assert issue.part_name == "spare" and issue.world_position == pytest.approx((20, 0, 0))
