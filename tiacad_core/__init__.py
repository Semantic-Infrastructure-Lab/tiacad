"""TiaCAD: parametric CAD as short, checkable text files.

    from tiacad_core.loader import load_model
    doc = load_model("plate.tiacad")
"""

__version__ = "4.0.1"      # the only place the version is written; pyproject.toml reads it from here

from .part import Part, PartRegistry
from .utils import (
    get_center,
    get_bounding_box,
    TiaCADError,
    GeometryError,
    InvalidGeometryError,
    TransformError,
    SelectorError,
    PointResolutionError,
)

__all__ = [
    # Core components
    'Part',
    'PartRegistry',
    # Utilities
    'get_center',
    'get_bounding_box',
    # Exceptions
    'TiaCADError',
    'GeometryError',
    'InvalidGeometryError',
    'TransformError',
    'SelectorError',
    'PointResolutionError',
]
