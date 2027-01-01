"""Looks at a built model for likely mistakes its own expect() checks do not cover: see rules/."""

# Import common types
from .validation_constants import ValidationConstants
from .validation_types import Severity, ValidationIssue, ValidationReport

# Import validation rules
from .rules import BoundingBoxRule, ParameterSanityRule, UnusedPartsRule

# Re-export for backward compatibility
__all__ = ['AssemblyValidator', 'ValidationReport', 'ValidationIssue', 'Severity']


class AssemblyValidator:
    """
    Validates TiaCAD assemblies for common design issues.

    Uses rule-based architecture where each validation check is implemented
    as an independent, testable rule.

    Example usage:
        validator = AssemblyValidator()
        report = validator.validate_document(document)
        if not report.passed:
            report.print_summary()
    """

    def __init__(self, tolerance: float = ValidationConstants.DEFAULT_TOLERANCE):
        """
        Initialize validator with validation rules.

        Args:
            tolerance: Distance tolerance for connectivity checks (mm)
        """
        self.tolerance = tolerance
        self.constants = ValidationConstants

        # Initialize validation rules
        self.rules = [ParameterSanityRule(tolerance), UnusedPartsRule(tolerance), BoundingBoxRule(tolerance)]

    def validate_document(self, document) -> ValidationReport:
        """
        Perform all validation checks on a TiaCAD document.

        Uses rule-based architecture - each rule runs independently and
        contributes its findings to the report.

        Args:
            document: TiaCADDocument instance

        Returns:
            ValidationReport with all issues found
        """
        report = ValidationReport()

        # Run all validation rules
        for rule in self.rules:
            try:
                issues = rule.check(document)
                report.issues.extend(issues)
            except Exception as e:
                # If a rule fails completely, add a warning but continue
                report.add_issue(ValidationIssue(
                    severity=Severity.WARNING,
                    category="system",
                    message=f"Validation rule '{rule.name}' failed: {str(e)}",
                    suggestion="This may indicate a bug in the validator"
                ))

        return report
