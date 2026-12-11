# Reference solution for T3-enclosure-standoffs (grader calibration only, never shown to the agent).
from build123d import Align, Box, BuildPart, Cylinder, Locations, Mode

BOTTOM = (Align.CENTER, Align.CENTER, Align.MIN)
corners = [(x, y) for x in (-32, 32) for y in (-22, 22)]   # 6 mm in from the inside faces (+-38, +-28)
with BuildPart() as box:
    Box(80, 60, 30, align=BOTTOM)                                       # z 0..30
    with Locations((0, 0, 3)):
        Box(76, 56, 27, align=BOTTOM, mode=Mode.SUBTRACT)               # 2 mm walls, 3 mm floor
    with Locations(*[(x, y, 3) for x, y in corners]):
        Cylinder(radius=3, height=8, align=BOTTOM)                      # standoffs z 3..11
    with Locations(*[(x, y, 6) for x, y in corners]):
        Cylinder(radius=1.25, height=5, align=BOTTOM, mode=Mode.SUBTRACT)  # blind holes z 6..11

result = box.part
