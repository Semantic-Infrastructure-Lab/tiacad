"""Unused parts: pieces that are built but never used or exported."""

from typing import List
from ..validation_rule import ValidationRule
from ..validation_types import ValidationIssue, Severity


class UnusedPartsRule(ValidationRule):
    """A piece that is built and then read by nothing: no other piece, no expect() and no export()."""

    @property
    def name(self) -> str:
        return "Unused Parts Check"

    @property
    def category(self) -> str:
        return "export"

    def check(self, document) -> List[ValidationIssue]:
        parts = self._get_parts_dict(document)
        unused = set(parts) - document.read_names - set(document.export_config.get('exports', []))
        return [ValidationIssue(
            severity=Severity.WARNING,
            category=self.category,
            part_name=name,
            message=f"Part '{name}' is built but never used by another piece or exported",
            suggestion="Export it, use it in another piece, or remove it",
            world_position=self._part_center(parts[name]),
        ) for name in sorted(unused)]
