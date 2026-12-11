# Reference solution for T3-bracket-fillet (grader calibration only, never shown to the agent).
from build123d import Align, Axis, Box, BuildPart, Cylinder, Locations, Mode, fillet

FLOOR = (Align.CENTER, Align.MIN, Align.MIN)
with BuildPart() as bracket:
    Box(60, 40, 6, align=FLOOR)                       # horizontal leg: y 0..40, z 0..6
    with Locations((0, 34, 6)):
        Box(60, 6, 44, align=FLOOR)                   # vertical leg at the max-Y edge: y 34..40, z 6..50
    inside = [e for e in bracket.edges().filter_by(Axis.X)
              if abs(e.center().Y - 34) < 1e-6 and abs(e.center().Z - 6) < 1e-6]
    fillet(inside, radius=5)
    with Locations((-15, 15, 0), (15, 15, 0)):
        Cylinder(radius=3.25, height=6, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

result = bracket.part
