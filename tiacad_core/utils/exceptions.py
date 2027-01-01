"""
TiaCAD Exception Hierarchy

Defines all custom exceptions used throughout TiaCAD.
Provides better error handling and debugging than generic exceptions.
"""

from typing import Optional, List


class TiaCADError(Exception):
    """
    Base exception for all TiaCAD errors.

    Args:
        message: Error message
        path: Key path where error occurred (e.g., ["parts", "box1"])
        line: Line number (1-indexed)
        column: Column number (1-indexed)
        file_path: Path to the model file
        suggestion: Optional suggestion for fixing the error
    """

    def __init__(
        self,
        message: str,
        path: Optional[List[str]] = None,
        line: Optional[int] = None,
        column: Optional[int] = None,
        file_path: Optional[str] = None,
        suggestion: Optional[str] = None
    ):
        self.message = message
        self.path = path
        self.line = line
        self.column = column
        self.file_path = file_path
        self.suggestion = suggestion

        # Build formatted message
        super().__init__(self._format_message())

    def _format_message(self) -> str:
        """Format error message with location context"""
        parts = []

        # Location info
        if self.file_path:
            location = f"Error in {self.file_path}"
            if self.line is not None:
                location += f":{self.line}"
                if self.column is not None:
                    location += f":{self.column}"
            parts.append(location)
        elif self.line is not None:
            location = f"Error at line {self.line}"
            if self.column is not None:
                location += f", column {self.column}"
            parts.append(location)

        # Path info
        if self.path:
            path_str = " → ".join(str(p) for p in self.path)
            parts.append(f"At: {path_str}")

        # Main message
        parts.append(self.message)

        # Suggestion
        if self.suggestion:
            parts.append(f"💡 {self.suggestion}")

        return "\n".join(parts) if len(parts) > 1 else parts[0] if parts else self.message


class TiaCADParserError(TiaCADError):
    """Error loading or building a model."""

    def __init__(self, message: str, **kwargs):
        super().__init__(message, **kwargs)


class GeometryError(TiaCADError):
    """Errors related to geometry operations"""
    pass


class InvalidGeometryError(GeometryError):
    """Geometry is invalid, empty, or cannot be processed"""
    pass


class TransformError(TiaCADError):
    """Errors during transform operations"""
    pass


class SelectorError(TiaCADError):
    """Errors during selector resolution"""
    pass


class PointResolutionError(TiaCADError):
    """Errors during point resolution"""
    pass
