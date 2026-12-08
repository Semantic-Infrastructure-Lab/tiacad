"""Find membranes and slits: opposite-facing flat faces closer than a printable thickness.

A cutter that stops 1 um short of a face leaves a membrane that is still one valid solid with one
extra face, so validity and solid counts miss it (TIACAD_LANGUAGE_V2.md R10). The same test finds a
slit, a gap thinner than the limit between two faces that look at each other.

Only flat faces are compared. Faces are bucketed by plane direction and offset, so the cost grows
with the number of faces, not its square (8,000 flat faces: about half a second). A pair counts only
when the two faces overlap with real area once one is moved onto the other's plane: faces that meet
only along an edge are not a membrane.
"""

import math
from collections import defaultdict
from dataclasses import dataclass
from typing import List, Tuple

MEMBRANE_LIMIT = 0.05      # mm; thinner than any nozzle prints
_MIN_AREA = 1e-6           # mm^2 of overlap that counts as a real pair


@dataclass
class ThinFeature:
    kind: str                           # "membrane" (solid between the faces) or "slit" (gap between)
    thickness: float                    # mm, distance between the two planes
    area: float                         # mm^2 of overlap
    at: Tuple[float, float, float]      # centre of one of the faces

    def describe(self) -> str:
        x, y, z = self.at
        return (f"{self.kind} {self.thickness:.4f} mm thick, {self.area:.2f} mm^2, "
                f"near [{x:.2f}, {y:.2f}, {z:.2f}]")


def _plane_key(normal):
    """A direction that is the same for both faces of a pair, and the sign that maps each onto it."""
    sign = 1
    for comp in (normal.x, normal.y, normal.z):
        if abs(comp) > 1e-6:
            sign = 1 if comp > 0 else -1
            break
    return (round(normal.x * sign, 4), round(normal.y * sign, 4), round(normal.z * sign, 4)), sign


def find_thin_features(shape, limit: float = MEMBRANE_LIMIT) -> List[ThinFeature]:
    """Membranes and slits thinner than `limit` in a CadQuery shape (a Solid or a Compound)."""
    buckets = defaultdict(list)
    found = []
    for face in shape.Faces():
        if face.geomType() != "PLANE":
            continue
        normal, centre = face.normalAt(), face.Center()
        key, sign = _plane_key(normal)
        offset = normal.dot(centre) * sign
        slot = math.floor(offset / limit)
        for near in (slot - 1, slot, slot + 1):
            for other, other_sign, other_offset, other_centre in buckets.get((key, near), ()):
                if other_sign == sign or abs(offset - other_offset) >= limit:
                    continue                        # same facing, or too far apart
                moved = other.translate(normal * normal.dot(centre - other_centre))
                common = face.intersect(moved)
                area = common.Area() if common is not None else 0.0
                if area <= _MIN_AREA:
                    continue
                kind = "membrane" if (other_centre - centre).dot(normal) < 0 else "slit"
                found.append(ThinFeature(kind, abs(offset - other_offset), area, centre.toTuple()))
        buckets[(key, slot)].append((face, sign, offset, centre))
    return found
