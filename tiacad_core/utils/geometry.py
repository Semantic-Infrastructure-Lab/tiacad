"""Measuring where a CadQuery shape is."""

from typing import Tuple, Dict

from .exceptions import InvalidGeometryError


def exact_bounding_box(shape):
    """The bounding box of the exact shape, as a cadquery BoundBox.

    cadquery's own `BoundingBox()` reads the mesh once a shape has one (a thickness check, an STL export
    or hull() makes it), so a side moved by up to 0.04 mm depending on what had run before. Everything
    that reports or checks where a piece is measures it here.
    """
    if not hasattr(shape, 'wrapped'):           # a mock, in tests
        return shape.BoundingBox()
    import cadquery as cq
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, box, False, False)       # no mesh, no added tolerance
    return cq.BoundBox(box)


def get_bounding_box(geometry) -> Dict[str, Tuple[float, float, float]]:
    """The exact bounding box of a CadQuery Workplane: 'min', 'max' and 'center', each (x, y, z).

    Raises InvalidGeometryError if there is no solid to measure.
    """
    try:
        box = exact_bounding_box(geometry.val())
    except (AttributeError, RuntimeError, TypeError) as e:
        raise InvalidGeometryError(f"Cannot extract bounding box from geometry: {e}") from e
    return {
        'min': (box.xmin, box.ymin, box.zmin),
        'max': (box.xmax, box.ymax, box.zmax),
        'center': ((box.xmin + box.xmax) / 2, (box.ymin + box.ymax) / 2, (box.zmin + box.zmax) / 2),
    }


def get_center(geometry) -> Tuple[float, float, float]:
    """The middle of a CadQuery Workplane's bounding box."""
    return get_bounding_box(geometry)['center']
