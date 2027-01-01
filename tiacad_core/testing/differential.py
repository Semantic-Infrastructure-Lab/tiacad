"""
Differential (kernel-vs-kernel) geometry testing.

TiaCAD builds everything with CadQuery/OpenCascade, and every other check (``expect()``, determinism goldens,
golden STEP topology, looking at renders) measures what that kernel built. None of them can catch a mistake in
the kernel, or in how the language drives it, when the expected number was read off the same build.

:func:`check_pieces` builds a model's pieces a second time with `manifold3d
<https://github.com/elalish/manifold>`_, a mesh kernel with no code in common with OpenCascade, and compares
volume, the position of all six sides, and the centre of mass. The second builder is
:mod:`differential_language`; a piece made with a word it does not have is reported with that word, never skipped
quietly or approximated. YAML models are not covered.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np

# The largest differences over every model in the repo (2026-12-31) were 0.00035, 0.0006 mm and 0.0012 mm,
# all from curves the mesh kernel makes of flats.
VOLUME_TOL = 0.002          # of the volume
POSITION_TOL = 0.01         # mm


@dataclass
class PieceResult:
    """One named piece, built by both kernels (or the reason it was not)."""
    name: str
    unsupported: Optional[str] = None       # the word with no second version
    volume: Optional[float] = None          # mm^3, as OpenCascade built it
    volume_off: Optional[float] = None      # difference, as a share of the volume
    sides_off: Optional[float] = None       # mm, the worst of the six sides
    centre_off: Optional[float] = None      # mm, the worst axis of the centre of mass

    @property
    def agrees(self) -> bool:
        return (self.unsupported is None and self.volume_off <= VOLUME_TOL
                and self.sides_off <= POSITION_TOL and self.centre_off <= POSITION_TOL)

    def __str__(self) -> str:
        if self.unsupported:
            return f"{self.name}: {self.unsupported}"
        return (f"{self.name}: volume off by {self.volume_off:.3%}, sides by {self.sides_off:.4f} mm, "
                f"centre of mass by {self.centre_off:.4f} mm")


def check_pieces(path: str) -> List[PieceResult]:
    """Build each named piece of a language model with both kernels and compare them."""
    from ..language.evaluator import run
    from .differential_language import Rebuild, Unsupported

    env, _ = run(path)
    rebuild = Rebuild(path, env)
    results = []
    for name in rebuild.piece_names():
        try:
            again = rebuild.piece(name)
        except Unsupported as e:
            results.append(PieceResult(name, unsupported=str(e)))
            continue
        shape, box = env[name].shape, env[name].bb()
        sides = [box.xmin, box.ymin, box.zmin, box.xmax, box.ymax, box.zmax]
        centre = type(shape).centerOfMass(shape).toTuple()
        results.append(PieceResult(
            name, volume=shape.Volume(),
            volume_off=abs(again.shape.volume() - shape.Volume()) / shape.Volume(),
            sides_off=float(np.abs(np.concatenate([again.low, again.high]) - sides).max()),
            centre_off=float(np.abs(again.mass_centre - centre).max()),
        ))
    return results
