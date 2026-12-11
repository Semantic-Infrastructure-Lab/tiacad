# Reference solution for T3-pipe-tee (grader calibration only, never shown to the agent).
from build123d import Align, BuildPart, Cylinder, Mode

UP = (Align.CENTER, Align.CENTER, Align.MIN)
with BuildPart() as tee:
    Cylinder(radius=15, height=100, rotation=(0, 90, 0))                 # run along X, axis at z = 0
    Cylinder(radius=15, height=60, align=UP)                             # branch, open end at z = 60
    Cylinder(radius=12, height=100, rotation=(0, 90, 0), mode=Mode.SUBTRACT)
    Cylinder(radius=12, height=60, align=UP, mode=Mode.SUBTRACT)         # bores cut after the union

result = tee.part
