"""
Validation Constants for TiaCAD Assembly Validator

Centralized location for all validation thresholds and magic numbers.
"""


class ValidationConstants:
    """Validation thresholds and limits"""

    # Distance tolerances (mm)
    DEFAULT_TOLERANCE = 0.1  # Default distance tolerance

    # Dimension limits (mm)
    MIN_DIMENSION = 0.001  # Minimum dimension before considering degenerate
    SUSPICIOUS_SMALL_DIMENSION = 0.01  # Dimensions smaller than this trigger warnings
    LARGE_DIMENSION = 1000.0  # Dimensions larger than this may indicate unit errors

    # Formatting
    SUMMARY_LINE_WIDTH = 70  # Character width for report summary separator
