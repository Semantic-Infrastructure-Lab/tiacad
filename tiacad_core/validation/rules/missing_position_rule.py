"""
Missing Position Rule for TiaCAD Assembly Validator

Detects parts that are defined but never positioned or used in operations.
"""

from typing import List
from ..validation_rule import ValidationRule
from ..validation_types import ValidationIssue, Severity


class MissingPositionRule(ValidationRule):
    """
    Find parts that are defined but never positioned or used.

    This catches issues like:
    - Parts defined in 'parts' section but not referenced in operations
    - Parts not exported
    - Orphaned parts that serve no purpose
    """

    @property
    def name(self) -> str:
        return "Missing Position Check"

    @property
    def category(self) -> str:
        return "positioning"

    def check(self, document) -> List[ValidationIssue]:
        """Find unpositioned parts in the document."""
        issues = []
        if isinstance(getattr(document, 'read_names', None), set):
            return issues       # a language model places pieces as it makes them; UnusedPartsRule finds the dead ones

        # Get all defined base parts (not operations)
        all_parts = self._get_all_parts(document)

        # Get parts referenced in operations
        used_parts = self._get_used_parts(document)

        # Get exported parts
        exported_parts = self._get_exported_parts(document)

        # Parts should either be used in operations or exported
        positioned_or_exported = used_parts | exported_parts

        # Find unpositioned primitives
        unpositioned = all_parts - positioned_or_exported

        # Filter out operations (they're generated parts, not base parts)
        unpositioned = self._filter_out_operations(document, unpositioned)

        # Leading-underscore names (e.g. `_placeholder`, `_dummy`) are the
        # documented convention for the placeholder part sketch-only designs
        # are currently required to declare (YAML_REFERENCE.md, "Sketch +
        # Revolve") — intentionally unused by design, not dead work. See
        # KNOWN_LIMITATIONS.md #20 / TCAD-BUG-4.
        unpositioned = {name for name in unpositioned if not name.startswith('_')}

        # Create issues for each unpositioned part
        parts_dict = self._get_parts_dict(document)
        for part_name in unpositioned:
            issues.append(self._create_missing_position_issue(part_name, parts_dict.get(part_name)))

        return issues

    def _filter_out_operations(self, document, parts: set) -> set:
        """Remove operation-generated parts from set."""
        if hasattr(document, 'operations') and document.operations:
            operation_names = set(document.operations.keys())
            return parts - operation_names
        return parts

    def _create_missing_position_issue(self, part_name: str, part=None) -> ValidationIssue:
        """Create ValidationIssue for missing position."""
        return ValidationIssue(
            severity=Severity.WARNING,
            category=self.category,
            part_name=part_name,
            message=f"Part '{part_name}' defined but never positioned or exported",
            suggestion="Add transform operation, export part, or remove if unused",
            world_position=self._part_center(part) if part is not None else None
        )
