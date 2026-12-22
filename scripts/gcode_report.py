#!/usr/bin/env python3
"""What a sliced plate will be like to print: time, weight, supports, longest bridge, placement.

slice_orca.py prints this after every slice. By hand:

    .venv/bin/python scripts/gcode_report.py plate_1.gcode
"""

import re
import sys
from dataclasses import dataclass
from math import hypot

from gcode_wall_check import read_moves

PURGE_X, PURGE_Y = (216.0, 256.0), 0.0      # the stock start G-code's purge line (Creator 5 Pro)
PURGE_CLEAR = 3.0                           # mm a part must keep from it


@dataclass
class Report:
    time: str
    grams: float
    support: float          # share of the extruded filament that is support, 0 to 1
    bridge: float           # longest single line printed over air, mm
    extents: tuple          # x0, x1, y0, y1 of everything printed
    purge: float            # closest printed point to the purge line, mm

    def __str__(self):
        x0, x1, y0, y1 = self.extents
        return (f"{self.time}, {self.grams:.1f} g; support {self.support:.0%} of filament; "
                f"longest bridge {self.bridge:.0f} mm\n"
                f"placement: X {x0:.1f}-{x1:.1f}, Y {y0:.1f}-{y1:.1f}; {self.purge:.1f} mm from the purge line")


def purge_distance(x, y):
    return hypot(max(PURGE_X[0] - x, 0.0, x - PURGE_X[1]), y - PURGE_Y)


def header(gcode, label):
    """A summary value the slicer writes as a comment. The start-G-code settings dump repeats some labels with {macros}."""
    with open(gcode) as fh:
        for line in fh:
            m = re.match(rf"; {re.escape(label)} = (.+)", line)
            if m and "{" not in m[1]:
                return m[1].strip()
    raise SystemExit(f"{gcode}: no '{label}' line")


def report(gcode, moves):
    support = sum(m.e for m in moves if m.kind.startswith("Support"))
    xs = [x for m in moves for x in (m.x0, m.x1)]
    ys = [y for m in moves for y in (m.y0, m.y1)]
    return Report(
        time=header(gcode, "estimated printing time (normal mode)").removeprefix("0d ").removeprefix("0h "),
        grams=float(header(gcode, "total filament used [g]")),
        support=support / sum(m.e for m in moves),
        bridge=max((hypot(m.x1 - m.x0, m.y1 - m.y0) for m in moves if m.kind == "Bridge"), default=0.0),
        extents=(min(xs), max(xs), min(ys), max(ys)),
        purge=min(purge_distance(x, y) for x, y in zip(xs, ys)),
    )


if __name__ == "__main__":
    print(report(sys.argv[1], read_moves(sys.argv[1])))
