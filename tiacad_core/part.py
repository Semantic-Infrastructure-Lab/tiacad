"""The parts of a built model: a solid with a name, and the registry that holds them."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

from .utils.geometry import get_bounding_box


@dataclass
class Part:
    """One named piece, as built.

    geometry is a CadQuery Workplane holding the finished solid. metadata carries what the exporters and
    renders read: colour, material, source line.
    """

    name: str
    geometry: Any
    metadata: Dict[str, Any] = field(default_factory=dict)

    def get_bounds(self) -> Dict[str, Tuple[float, float, float]]:
        """The exact bounding box: 'min', 'max' and 'center', each (x, y, z)."""
        return get_bounding_box(self.geometry)

    def get_center(self) -> Tuple[float, float, float]:
        """The middle of the bounding box."""
        return self.get_bounds()['center']

    def tessellate(self, tolerance: float = 0.1) -> Tuple[List[Tuple[float, float, float]], List[Tuple[int, int, int]]]:
        """The part as triangles: (points, triangles as indices into them), closed wherever the solid is.

        The kernel meshes one face at a time and gives each its own corners, so as it comes no edge between two faces
        is shared: a 3MF file says that is not a solid, and a mesh check finds six loose squares in a box. Points in the
        same place become one here. Each solid keeps its own, so two that touch stay two.
        """
        shape = self.geometry.val()
        points: List[Tuple[float, float, float]] = []
        triangles: List[Tuple[int, int, int]] = []
        for solid in shape.Solids() or [shape]:
            vertices, faces = solid.tessellate(tolerance)
            index: Dict[Tuple[float, float, float], int] = {}
            joined = []
            for vertex in vertices:
                place = tuple(round(c, 6) for c in vertex.toTuple())        # the same corner can differ by 1e-16 mm
                if place not in index:
                    index[place] = len(points)
                    points.append(place)
                joined.append(index[place])
            for a, b, c in faces:
                triangle = (joined[a], joined[b], joined[c])
                if len(set(triangle)) == 3:             # at the tip of a cone the kernel makes one with no area
                    triangles.append(triangle)
        return points, triangles

    def clone(self, new_name: str) -> 'Part':
        """The same solid under another name, with its own metadata."""
        return Part(new_name, self.geometry, self.metadata.copy())

    def __repr__(self) -> str:
        return f"Part({self.name!r})"


class PartRegistry:
    """Registry for managing parts during build process

    Responsibilities:
    - Store all parts by name
    - Validate uniqueness
    - Support lookup and iteration
    """

    def __init__(self):
        self._parts: Dict[str, Part] = {}

    def add(self, part: Part):
        """Add a part to the registry

        Args:
            part: Part to add

        Raises:
            ValueError: If part name already exists
        """
        if part.name in self._parts:
            raise ValueError(f"Part '{part.name}' already exists in registry")
        self._parts[part.name] = part

    def get(self, name: str) -> Part:
        """Retrieve a part by name

        Args:
            name: Part name

        Returns:
            Part instance

        Raises:
            KeyError: If part doesn't exist
        """
        if name not in self._parts:
            available = ', '.join(self._parts.keys())
            raise KeyError(
                f"Part '{name}' not found.\n"
                f"Available parts: {available}"
            )
        return self._parts[name]

    def exists(self, name: str) -> bool:
        """Check if part exists

        Args:
            name: Part name

        Returns:
            True if part exists
        """
        return name in self._parts

    def list_parts(self) -> List[str]:
        """List all part names

        Returns:
            List of part names
        """
        return list(self._parts.keys())

    def clear(self):
        """Remove all parts from registry"""
        self._parts.clear()

    def __len__(self) -> int:
        """Number of parts in registry"""
        return len(self._parts)

    def __contains__(self, name: str) -> bool:
        """Support 'in' operator"""
        return self.exists(name)
