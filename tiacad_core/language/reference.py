"""The language reference: one entry per word, shown by `tiacad help WORD` and written to
docs/user/LANGUAGE_REFERENCE.md by `tiacad help --markdown`.

Signatures, defaults and what each argument must be come from the evaluator, so they cannot drift.
What is written here is the meaning, the traps and an example. Tests build every example, and fail
when a built-in word has no entry or the document is out of date (test_reference.py).
Examples may use `plate` and `boss` from PRELUDE.
"""

import ast
import difflib
import functools
import inspect
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional

from . import evaluator as ev

PRELUDE = """plate = box(width=80, depth=60, height=6, left=0, front=0, bottom=0)
boss = cylinder(d=20, length=10, start=plate.top.center)
"""


class Entry(NamedTuple):
    group: str
    says: str                               # one or two sentences
    example: str
    args: Dict[str, str] = {}               # argument -> meaning, where the name does not say it
    notes: List[str] = []
    form: Optional[str] = None              # the heading, for words that are not functions


SOLIDS, PLACING, REPEATING, FEATURES, EDGES, PROFILES, SOLIDIFY, CHECKS, FILE, READING, WORDS, NUMBERS = (
    "Solids", "Placing", "Repeating", "Features", "Choosing edges", "Profiles (flat shapes)", "From profile to solid",
    "Checks", "The file", "Reading a piece", "Direction words, planes and axes", "Numbers")
GROUPS = (FILE, SOLIDS, READING, PLACING, REPEATING, FEATURES, EDGES, PROFILES, SOLIDIFY, CHECKS, WORDS, NUMBERS)

_AT = "where a named plane sits along its third axis; not used on a side"
_2D = "[x, y] in the named plane's two axes ([y, z] on YZ, [x, z] on XZ); on a side, a point [x, y, z] of the model that lies on it"
_CENTER = "[x, y] on a named plane (default [0, 0]); on a side, a point [x, y, z] that lies on it (default the side's centre)"
_PLANE = "XY, YZ, XZ, or a side of a piece such as plate.top"
_ROUND = "diameter; or give r=, the radius"

ENTRIES: Dict[str, Entry] = {
    # ---- the file ----
    "export": Entry(FILE, "Names what the model makes. `tiacad build` writes these pieces and nothing else.",
        'export(plate, color="black")',
        {"color": 'a name ("blue"), "#0066CC", or [r, g, b]; also picks the filament when printing',
         "material": 'a name from the materials library, such as "abs-black"',
         "may_overlap": 'pairs of exported names that are meant to share volume: [["screw", "plate"]]'},
        ["Every exported piece is checked without being asked: a valid solid, one piece, no sealed void, nothing thinner "
         "than 0.05 mm. Two exports may touch but not share volume.",
         "Export a piece the way up it prints."],
        "export(piece, ..., color=, material=, may_overlap=)"),
    "use": Entry(FILE, "Reads another model and gives its public names. Its top-level numbers and text can be set.",
        'dims = use("./dims.tiacad", wall=2)\nlid = box(width=dims.outer_w, depth=30, height=dims.wall)', {},
        ["The path is relative to this file. `std/...` is the library that ships with TiaCAD: `use(\"std/hardware/m3_nut.tiacad\").nut` (screws, nuts, a washer, a standoff).", "Names starting with `_` are private to their file.",
         "Use the same file several times with different numbers to get several sizes of one part."],
        'use("./file.tiacad", name=value, ...)'),
    # ---- solids ----
    "box": Entry(SOLIDS, "A block. Give each axis two of its four words: low side, high side, size, centre. A size alone is centred on 0.",
        "wall = box(width=3, left=plate.left, front=plate.front, back=plate.back, bottom=plate.top, height=20)", {},
        ["Left to right: `left right width cx`. Front to back: `front back depth cy`. Bottom to top: `bottom top height cz`.",
         "There is no `[x, y, z]` size: the order is what people and agents get wrong."],
        "box(width= left= right= cx=, depth= front= back= cy=, height= bottom= top= cz=)"),
    "inset": Entry(SOLIDS, "The space inside a piece's bounding box, for cutting a cavity. Every argument is a thickness.",
        "block = box(width=40, depth=30, height=20)\ntray = block - inset(block, wall=2, floor=3, open=[top])",
        {"wall": "thickness on every side", "floor": "thickness at the bottom (default: wall)",
         "roof": "thickness at the top (default: wall)", "open": "sides left with no wall, such as [top]"},
        ["Use `shell` instead when the outside is not a box."]),
    "cylinder": Entry(SOLIDS, "A round bar. It grows from `start` toward the side word `along`.",
        "pin = cylinder(d=6, length=20, start=plate.top.center)\naxle = cylinder(r=3, length=40, along=back)",
        {"d": _ROUND, "start": "centre of the end it grows from", "center": "its middle, instead of start (default [0, 0, 0])"},
        ["It is `length=`, never `height=`, because it can lie down.", "It carries the marks `start` and `end`."]),
    "cone": Entry(SOLIDS, "A cone or a tapered bar, from diameter d1 at its start to d2 at its end.",
        "tip = cone(d1=12, d2=0, length=15, start=plate.top.center)\nfunnel = cone(d1=30, d2=10, length=20)",
        {"d1": "diameter at the start; or r1=", "d2": "diameter at the end, 0 for a point; or r2="}),
    "sphere": Entry(SOLIDS, "A ball.", "ball = sphere(d=12, center=[0, 0, 6])", {"d": _ROUND}),
    "torus": Entry(SOLIDS, "A ring with a round section, lying flat.", "o_ring = torus(major=20, minor=2)",
        {"major": "radius to the middle of the tube", "minor": "radius of the tube"}),
    "hull": Entry(SOLIDS, "The tightest convex solid around several pieces, like shrink wrap.",
        "post = cylinder(d=10, length=5)\npad = hull(post, move(post, toward=right, by=30))", {},
        ["Round surfaces become many small flats, so `fillet` afterwards usually fails; use `extrude` where the shape is flat."]),
    # ---- placing ----
    "place": Entry(PLACING, "Moves a piece so its sides, centre or a mark land where you say. This is the usual way to position things.",
        "lid = place(box(width=80, depth=60, height=2), on=plate)\ntab = place(box(width=10, depth=10, height=10), left=plate.right, bottom=plate.bottom)",
        {"on": "sit on top of that piece, centred on it unless an axis is given"},
        ["One word per axis; an axis you do not name stays put.", "A mark (`place(bolt, start=bracket.hole_top)`) sets all three axes, so it is given alone."],
        "place(piece, on=, left= right= cx=, front= back= cy=, bottom= top= cz=, MARK=)"),
    "move": Entry(PLACING, "Slides a piece along one side word.", "raised = move(boss, toward=top, by=5)", {"by": "distance in mm"},
        ["Prefer `place` when it should end up against something."]),
    "tilt": Entry(PLACING, "Leans a piece's top toward a side.", "leaning = tilt(boss, toward=back, by=15)",
        {"toward": "front, back, left or right", "by": "degrees", "about": "the point it pivots on (default the piece's centre)"},
        ["Make holes and other features before tilting: a tilted piece's `top` is only its bounding box."]),
    "turn": Entry(PLACING, "Spins a piece about the vertical, so its front turns toward a side.", "angled = turn(plate, toward=right, by=30)",
        {"toward": "left or right", "by": "degrees", "about": "a point on the axis (default the piece's centre)"}),
    "mirror": Entry(PLACING, "The reflection of a piece in the plane x=, y= or z= a value. It gives only the reflection.",
        "arm = box(width=20, depth=5, height=5, left=10)\nboth = arm + mirror(arm, x=0)\njoined = both + box(width=20, depth=5, height=5)",
        {"x": "mirror left to right in the plane at this x", "y": "front to back", "z": "bottom to top"},
        ["It flips handedness, so text comes out backwards. To turn a part over for printing use `tilt(p, toward=back, by=180)`."]),
    "mark": Entry(PLACING, "Names points on a piece. They follow it when it is moved, tilted or mirrored, so another part can be attached to them.",
        "bracket = mark(plate, hole_top=[10, 10, plate.top])\nleaned = tilt(bracket, toward=front, by=30)\nbolt = place(cylinder(d=5, length=20), start=leaned.hole_top)", {},
        ["`a - b + c` keeps the marks of `a` only.", "`row`, `ring` and `copies` keep none."],
        "mark(piece, name=point, ...)"),
    # ---- repeating ----
    "row": Entry(REPEATING, "Copies of a piece in a straight line, joined into one piece.",
        "pegboard = plate + row(cylinder(d=4, length=8, start=[10, 10, plate.top]), count=4, spacing=15)",
        {"spacing": "from one copy to the same point on the next", "toward": "the side word it runs toward"},
        ["Copies that do not touch are several solids: join them to a base, or say `solids=N` in expect()."]),
    "ring": Entry(REPEATING, "Copies of a piece spaced evenly around an axis.",
        "holes = ring(cylinder(d=5, length=6, start=[60, 30, 0]), count=6, center=plate.center)\nflange = plate - holes",
        {"center": "a point on the axis", "along": "the side word the axis points toward; back for a wheel seen from the front"},
        ["The piece goes where the first copy belongs, away from the axis."]),
    "copies": Entry(REPEATING, "One copy of a piece moved by each offset; for spacings that are not regular.",
        "foot = cylinder(d=8, length=3, along=bottom, start=[8, 8, 0])\nstand = plate + copies(foot, offsets=[[0, 0, 0], [64, 0, 0], [32, 44, 0]])",
        {"offsets": "a list of [x, y, z] moves; include [0, 0, 0] to keep the original"}),
    # ---- features ----
    "drill": Entry(FEATURES, "Round cutters going into a side. Subtract the result to make the holes.",
        "drilled = plate - drill(plate.top, d=4.5, at=[[8, 8, plate.top], [72, 8, plate.top]])\nblind = plate - drill(plate.top, d=8, depth=3)",
        {"side": "a real flat face, such as plate.top", "at": "one point or a list of points (default the face's centre)",
         "depth": "how deep, or `through` for the whole piece"},
        ["Counterbore: subtract a second, wider `drill` with a `depth`.", "Check the result with `holes_in`."]),
    "fillet": Entry(FEATURES, "Rounds edges.", "blended = fillet(plate + boss, r=2, edges=where(boss, plate))\nsoft = fillet(plate, r=5, edges=vertical)",
        {"edges": "which edges: see `where`, `vertical`, `top`, `circles`, `parallel`"},
        ["Too large a radius is an error that says what fits.", "Round the big radii first, and before cutting small features."]),
    "chamfer": Entry(FEATURES, "Bevels edges at 45 degrees.", "eased = chamfer(plate, d=1, edges=top)",
        {"d": "how far the bevel runs along each face", "edges": "as for `fillet`"},
        ["Prints better than a fillet on an edge that sits on the bed."]),
    "shell": Entry(FEATURES, "Hollows a piece to a wall thickness, following its shape.",
        "cup = shell(cylinder(d=40, length=50), t=2, open=[top])",
        {"t": "wall thickness, measured inward", "open": "sides left open, such as [top]"},
        ["With no `open` it seals the hollow inside, which an exported piece may not have.", "For a different floor thickness subtract `inset`."]),
    "offset": Entry(FEATURES, "Grows every surface of a piece by d, or shrinks it when d is negative. Useful for clearance.",
        "pocket = plate - offset(place(boss, top=plate.top), 0.3)", {"d": "distance; edges round off as they grow"}),
    # ---- edges ----
    "where": Entry(EDGES, "The edges where two pieces meet: the seam of a join, or the rim of a cut.",
        "bore = drill(boss.top, d=8)\nhub = boss - bore\neased = chamfer(hub, d=0.5, edges=where(bore, hub) & top)", {},
        ["Order does not matter. Combine with a side word using `&`.", "It does not reach the inner corners of a cut, which belong to the cutter alone."]),
    "parallel": Entry(EDGES, "The edges that run along a world axis.", "rounded = fillet(plate, r=2, edges=parallel(X))"),
    "vertical": Entry(EDGES, "The edges that run bottom to top.", "rounded = fillet(plate, r=6, edges=vertical)", form="vertical"),
    "circles": Entry(EDGES, "The circular edges.", "eased = chamfer(boss, d=1, edges=circles & top)", form="circles"),
    "all": Entry(EDGES, "Every edge. This is what `fillet` and `chamfer` use when `edges=` is left out.", "soft = fillet(plate, r=1, edges=all)", form="all"),
    # ---- profiles ----
    "rect": Entry(PROFILES, "A rectangle, by the same words as `box` for the plane's two axes.",
        "pocket = plate - extrude(rect(plate.top, width=30, cx=plate.cx, depth=20, cy=plate.cy), -2)", {"plane": _PLANE, "at": _AT}, [],
        "rect(plane, two words for each of its two axes, at=0)"),
    "circle": Entry(PROFILES, "A circle.", "tube = extrude(circle(XY, d=20) - circle(XY, d=16), 30)",
        {"plane": _PLANE, "d": _ROUND, "center": _CENTER, "at": _AT}),
    "ellipse": Entry(PROFILES, "An ellipse.", "oval = extrude(ellipse(XY, rx=20, ry=12), 4)",
        {"plane": _PLANE, "rx": "half its width along the plane's first axis", "ry": "half its width along the second", "center": _CENTER, "rotation": "degrees", "at": _AT}),
    "ngon": Entry(PROFILES, "A regular polygon.", "hexagon = extrude(ngon(XY, sides=6, d=11.55), 5)",
        {"plane": _PLANE, "d": "across the corners; a hexagon is 1.1547 times its size across the flats", "center": _CENTER, "at": _AT}),
    "slot": Entry(PROFILES, "A stadium: two half circles joined by straight sides.",
        "adjust = plate - extrude(slot(XY, start=[20, 30], end=[50, 30], d=5), 6)\n"
        "groove = plate - extrude(slot(plate.top, start=[20, 30, plate.top], end=[50, 30, plate.top], d=5), -2)",
        {"plane": _PLANE, "start": f"centre of the first round end: {_2D}", "end": "centre of the other", "d": "width of the slot", "at": _AT}),
    "polygon": Entry(PROFILES, "A straight-sided outline through the points, in order around it. It closes itself.",
        "ramp = extrude(polygon(YZ, [0, 6], [60, 6], [60, 30]), 80)", {"plane": _PLANE, "points": _2D, "at": _AT}),
    "path": Entry(PROFILES, "An outline of `line` and `arc` pieces. It closes itself with a straight line.",
        "dee = extrude(path(XY, [0, 0], line([20, 0]), arc([30, 10], [20, 20]), line([0, 20])), 5)",
        {"plane": _PLANE, "start": _2D, "segments": "line(...) and arc(...), in order", "at": _AT}),
    "line": Entry(PROFILES, "A straight piece of a `path`.", "tri = extrude(path(XY, [0, 0], line([20, 0]), line([0, 20])), 5)", {"to": "where it ends, written as the path's start is"}),
    "arc": Entry(PROFILES, "A round piece of a `path`, through one point and on to the next.",
        "half = extrude(path(XY, [-10, 0], line([10, 0]), arc([0, 10], [-10, 0])), 5)", {"through": "any point on the arc, written as the path's start is", "to": "where it ends"}),
    "text": Entry(PROFILES, "Lettering. On a side it reads left to right seen from outside.",
        'raised = plate + extrude(text(plate.top, "M4", size=10), 0.8)\nengraved = plate - extrude(text(plate.front, "A1", size=4), -0.6)',
        {"plane": _PLANE, "s": "the text, or a number", "size": "font size in mm; capitals are about 0.7 of it", "center": _CENTER, "at": _AT,
         "style": '"regular", "bold" or "italic"'},
        ["Capitals under about 5 mm tall do not print readably with a 0.4 nozzle."]),
    # ---- profile to solid ----
    "extrude": Entry(SOLIDIFY, "Pushes a profile into a solid.", "rib = extrude(rect(plate.top, width=60, cx=plate.cx, depth=2, cy=plate.cy), 12)",
        {"length": "out of a side, or toward the plane's positive third axis; negative goes in", "taper": "degrees the sides lean in; negative leans them out"},
        ["Subtract a negative one for a pocket or engraving; add a positive one for a boss or raised text."]),
    "revolve": Entry(SOLIDIFY, "Spins a profile around a world axis, like a lathe.",
        "knob = revolve(polygon(XZ, [0, 0], [15, 0], [12, 20], [0, 20]))",
        {"axis": "X, Y or Z", "angle": "degrees, 360 for a full turn", "about": "a point on the axis"},
        ["Draw half the section, on one side of the axis."]),
    "sweep": Entry(SOLIDIFY, "Carries a profile along straight segments; corners are mitred.",
        "pipe = sweep(circle(XY, d=8) - circle(XY, d=6), path=[[0, 0, 0], [0, 0, 30], [40, 0, 30]])",
        {"path": "a list of [x, y, z] points; the profile is drawn at the first, facing along it"},
        ["Start the path square to the profile: a slanted start makes the bar thinner than it was drawn.",
         "A profile that is not at the path's first point is an error."]),
    "loft": Entry(SOLIDIFY, "Blends from one profile to the next.", "adapter = loft(rect(XY, width=30, depth=30), circle(XY, d=16, at=25))",
        {"ruled": "True for straight sides between them"},
        ["The profiles are solid outlines, apart from each other (`at=`). For a hollow shape loft the outside and the inside, then subtract."]),
    # ---- checks ----
    "expect": Entry(CHECKS, "States what must be true of a piece. `tiacad verify` measures the finished solid and fails if it is not.",
        "expect(plate, bbox=[80, 60, 6], solids=1)\nexpect(boss, bottom=6, top=16, cx=40)",
        {"bbox": "[width, depth, height] of the whole piece", "volume": "mm^3, within 1% (and never tighter than 1 mm^3)", "volume_tol": "how many mm^3 the volume may be off instead", "solids": "how many separate solids, or [low, high]",
         "watertight": "True", "thickness_min": "the thinnest wall allowed, between surfaces that face each other within 45 degrees (sampled); a knife edge counts, an ordinary corner does not", "left right front back bottom top cx cy cz": "where that side or centre is",
         "tol": "how far a length may be off (default 0.1 mm)"},
        ["Write the numbers out. A check computed from the model's own parameters moves with the mistake, and `verify` warns about it.",
         "Prefer checks that say what is meant: `holes_in`, `touching`, `clearance`, `no_overlap`.",
         "To check one spot, intersect with a thin column: `probe = part & box(cx=5, width=0.2, cy=9, depth=0.2, bottom=0, top=99)`, then `expect(probe, top=2)`."],
        "expect(piece, check=value, ...)  or  expect(relation(...))"),
    "touching": Entry(CHECKS, "The two pieces touch, with no gap.", "expect(touching(boss, plate))"),
    "clearance": Entry(CHECKS, "The smallest gap between two pieces. Give `min=`, `max=` or both to expect().",
        "lid = place(box(width=80, depth=60, height=2), bottom=plate.top + 0.3)\nexpect(clearance(lid, plate), min=0.2, max=0.4)"),
    "no_overlap": Entry(CHECKS, "The two pieces share no volume. A failure says how much they share and where.", "expect(no_overlap(boss, plate))", {},
        ["Model what has to fit as a piece of its own (a bolt, a connector, a display) and check it against the part."]),
    "coaxial": Entry(CHECKS, "Two pieces with a `start` and `end` mark, such as cylinders, share one axis.",
        "shaft = cylinder(d=8, length=30, start=[40, 30, 0])\nexpect(coaxial(boss, shaft))"),
    "holes_in": Entry(CHECKS, "The holes of one diameter in the finished piece, however they were made.",
        "drilled = plate - drill(plate.top, d=4.5, at=[[8, 8, 6], [72, 8, 6]])\nexpect(holes_in(drilled, d=4.5, through=True, at=[[8, 8, 0], [72, 8, 0]]))",
        {"at": "points the axes pass through", "count": "how many (default: as many as `at`, or at least one; 0 for none)", "through": "True or False",
         "depth": "of a blind hole", "along": "which way the axes run", "open": "the side a blind hole opens on"}),
    "cylinders_in": Entry(CHECKS, "The round outsides of one diameter in the finished piece: pins, shafts, hubs.",
        "part = plate + boss\nexpect(cylinders_in(part, d=20, length=10))",
        {"at": "points the axes pass through", "count": "how many (default 1, or as many as `at`)", "along": "which way they run"}),
    # ---- words ----
    "left right front back bottom top": Entry(WORDS, "The six side words. Each names a side of a piece, a direction, and the edges on that side.",
        "tab = box(width=10, left=plate.right, depth=20, front=plate.front, height=3, bottom=plate.bottom)\neased = chamfer(tab, d=1, edges=top)", {},
        ["Front faces you: it is the low-Y side. Left is low X, bottom is low Z."], form="left  right  front  back  bottom  top"),
    "through": Entry(WORDS, "The depth of a `drill` that goes all the way.", "holed = plate - drill(plate.top, d=5, depth=through)", form="through"),
    "XY YZ XZ": Entry(WORDS, "The planes a profile is drawn on, when it is not on a side of a piece. A positive `extrude` goes toward +Z, +X and +Y in turn.",
        "sign = extrude(rect(XZ, width=40, height=20), 3)", form="XY  YZ  XZ"),
    "X Y Z": Entry(WORDS, "The world axes, for `revolve` and `parallel` only. Everything else uses side words.",
        "ring_part = revolve(circle(XZ, d=4, center=[20, 0]), axis=Z)", form="X  Y  Z"),
    # ---- numbers ----
    "point": Entry(NUMBERS, "A point, the same as `[x, y, z]`. Points add and subtract; `.x .y .z` read one number.",
        "corner = point(8, 8, plate.top)\nother = corner + [64, 0, 0]\nhigh = corner.z + 5", form="point(x, y, z)"),
    "sin cos tan atan": Entry(NUMBERS, "Trigonometry, in degrees.", "rise = 40 * tan(35)", form="sin(a)  cos(a)  tan(a)  atan(v)"),
    "sqrt min max abs round": Entry(NUMBERS, "Arithmetic.", "side = max(plate.width, plate.depth)", form="sqrt(v)  min(a, b)  max(a, b)  abs(v)  round(v)"),
    "pi": Entry(NUMBERS, "3.14159...", "around = pi * 20", form="pi"),
    "mm cm in ft": Entry(NUMBERS, "Units, written onto a number with no space. A plain number is millimetres.", "w = 2.5in\nh = 1.2cm\nbolt = 3/8in", {},
        ["`3/8in` is three eighths of an inch. For one and a half, write `1.5in`."], form="2.5in  3/8in  12cm  1ft  3mm"),
    "True False": Entry(NUMBERS, "Yes and no.", "expect(plate, watertight=True)", form="True  False"),
}

READ = """Every piece answers where it is. All of these are of its bounding box.

| Written | Gives |
|---|---|
| `plate.left` `.right` `.front` `.back` `.bottom` `.top` | where that side is; also the surface to draw or drill on |
| `plate.width` `.depth` `.height` | its size left to right, front to back, bottom to top |
| `plate.cx` `.cy` `.cz`, `plate.center` | its centre on one axis, or as a point |
| `plate.top.center` | the centre of that side (any side) |
| `bolt.start` | a mark: see `mark` |

Pieces join with `a + b` (together), `a - b` (cut b out of a) and `a & b` (only what they share), read left to
right. Put `&` in parentheses when it is mixed with the others."""


def _default(v):
    if v is ev.ALL: return "all"
    if v is ev.THROUGH: return "through"
    if isinstance(v, ev.Dir): return v.word
    if isinstance(v, ev.Axis): return v.name
    if isinstance(v, tuple): return str(list(v))
    return repr(v).replace("'", '"')


def _params(word):
    return [p for p in inspect.signature(ev.FUNCS[word]).parameters.values() if p.kind is not p.VAR_KEYWORD]


def form(word) -> str:
    """The call as it is written: what comes first by position, the rest labelled, defaults shown."""
    entry = ENTRIES[word]
    if entry.form: return entry.form
    shown = []
    for i, p in enumerate(_params(word)):
        if p.kind is p.VAR_POSITIONAL: shown.append(f"{p.name}, ...")
        elif p.default is p.empty:
            shown.append(p.name if i == 0 and word not in ("cylinder", "cone", "torus") or word in ev.RELATIONS and p.name in "ab"
                         or word in ("where", "arc", "line", "extrude") or p.name == "start" and word == "path" or p.name == "s" else f"{p.name}=")
        elif p.default is None: shown.append(f"{p.name}=")
        else: shown.append(f"{p.name}={_default(p.default)}")
    return f"{word}({', '.join(shown)})"


def arguments(word) -> List[str]:
    """`name: what it must be; what it means` for each argument worth a line."""
    entry, lines = ENTRIES[word], []
    if word not in ev.FUNCS or entry.form:
        return [f"{name}: {means}" for name, means in entry.args.items()]
    for p in _params(word):
        kind = ev.ARG_KINDS.get(f"{word}.{p.name}", ev.ARG_KINDS.get(p.name))
        said = [t for t in (ev.KIND_TEXT.get(kind), entry.args.get(p.name)) if t]
        if said: lines.append(f"{p.name}: {'; '.join(said)}")
    return lines


_EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "language"


@functools.lru_cache(maxsize=None)
def _calls_by_model() -> Dict[str, set]:
    """model -> the words it calls, shortest model first; empty when the examples are not installed."""
    calls = {}
    for path in sorted(_EXAMPLES.glob("*.tiacad"), key=lambda p: (p.stat().st_size, p.name)):
        calls[path.stem] = {n.func.id for n in ast.walk(ast.parse(ev.with_units(path.read_text())))
                            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
    return calls


def in_use(word, most=3) -> List[str]:
    """The simplest complete models that call this word."""
    return [model for model, words in _calls_by_model().items() if word in words][:most]


def lookup(word) -> Optional[str]:
    """The entry that explains a word: `top` is under the side words, `cm` under units."""
    return word if word in ENTRIES else next((k for k in ENTRIES if word in k.split()), None)


def explain(word) -> str:
    """What `tiacad help WORD` prints. Raises KeyError with advice for an unknown word."""
    word = word.strip().rstrip("()").lstrip(".") or word
    key = lookup(word)
    if key is None and word in ev.PIECE_ATTRS + ["center"]:
        return READ
    if key is None:
        if word in ev.HINTS: raise KeyError(f"'{word}' is not a TiaCAD word; write {ev.HINTS[word]}")
        known = [w for k in ENTRIES for w in k.split()]
        near = difflib.get_close_matches(word, known, 3)
        raise KeyError(f"no help for '{word}'" + (f"; did you mean {', '.join(near)}?" if near else "") + " (`tiacad help` lists every word)")
    entry = ENTRIES[key]
    lines = [form(key), "", "  " + entry.says]
    if arguments(key): lines += [""] + [f"  {a}" for a in arguments(key)]
    lines += ["", "  Example:"] + [f"    {line}" for line in entry.example.split("\n")]
    if entry.notes: lines += [""] + [f"  - {n}" for n in entry.notes]
    if in_use(key): lines += ["", "  In use: " + "  ".join(f"examples/language/{m}.tiacad" for m in in_use(key))]
    return "\n".join(lines)


def index() -> str:
    """What `tiacad help` prints: every word, by what it is for."""
    lines = ["TiaCAD language: `tiacad help WORD` explains one.", ""]
    for group in GROUPS:
        if group == READING:
            lines.append(f"  {group}: .left .right .front .back .bottom .top  .width .depth .height  .cx .cy .cz .center  .top.center")
            continue
        lines.append(f"  {group}: " + " ".join(k for k, e in ENTRIES.items() if e.group == group))
    return "\n".join(lines + ["", "Every piece answers where it is (`tiacad help top`, `tiacad help width`). Pieces join with + - &.",
                              "Words from other tools are answered too: `tiacad help countersink`, `hexagon`, `rotate`, `union`, `thread`.",
                              "Start with docs/user/LANGUAGE_QUICKSTART.md; complete models are in examples/language/."])


HEADER = """---
title: "TiaCAD language reference"
type: reference
beth_topics:
  - tiacad
  - tiacad-language
  - language-reference
---

# TiaCAD language reference

<!-- Generated from tiacad_core/language/reference.py by `tiacad help --markdown`. Edit that file, not this one. -->

Every word in the language. The same text is on the command line: `tiacad help fillet`. To learn the language start with
[LANGUAGE_QUICKSTART.md](LANGUAGE_QUICKSTART.md); complete models are in [examples/language/](../../examples/language/README.md).
The rules behind it are in [TIACAD_LANGUAGE_SPEC.md](../architecture/TIACAD_LANGUAGE_SPEC.md).

A model is a list of `name = expression` lines, plus `expect(...)` and `export(...)`. A name is given once, before it is used.
Text on the first line describes the model. Sizes are millimetres and angles degrees. `x=` means the argument is written with
its label. The examples start from these two pieces:

```python
""" + PRELUDE + "```\n"


def markdown() -> str:
    out = [HEADER]
    for group in GROUPS:
        out.append(f"## {group}\n")
        if group == READING:
            out.append(READ + "\n")
        for key, entry in ENTRIES.items():
            if entry.group != group: continue
            out.append(f"### `{form(key)}`\n\n{entry.says}\n")
            if arguments(key): out.append("\n".join("- `{}`: {}".format(*a.split(": ", 1)) for a in arguments(key)) + "\n")
            out.append(f"```python\n{entry.example}\n```\n")
            if entry.notes: out.append("\n".join(f"- {n}" for n in entry.notes) + "\n")
            if in_use(key): out.append("In use: " + ", ".join(f"[{m}](../../examples/language/{m}.tiacad)" for m in in_use(key)) + "\n")
    return "\n".join(out)
