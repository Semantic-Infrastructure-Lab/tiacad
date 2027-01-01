"""The TiaCAD language front end (version 2 vocabulary): goldens, contracts, errors, exports, overrides.

The models are examples/language/ and the test shapes in docs/architecture/language_prototype/v2/. Every golden volume below was checked against the YAML build
of the same model, against the version 1 prototype, or by hand (spec section 18;
docs/architecture/TIACAD_LANGUAGE_V2.md section 5). negative/ holds models that must fail, each
with a message that names the fix or a failed expect()."""

import re
from pathlib import Path

import pytest

from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract
from tiacad_core.utils.exceptions import TiaCADParserError

REPO = Path(__file__).resolve().parents[3]
GOLDENS = REPO / "docs/architecture/language_prototype/v2"      # test shapes, and the models that must fail
MODELS = {p.name: p for d in (REPO / "examples/language", GOLDENS) for p in d.glob("*.tiacad")}
CUBE = "box(width=10, depth=10, height=10)"


def volume(doc, name):
    return doc.get_part(name).geometry.val().Volume()


@pytest.mark.parametrize("model, part, expected", [
    ("sticker_bin.tiacad", "bin", 80107.904),                # sticker_bin.yaml
    ("bolt_circle_plate.tiacad", "final", 168354.116),           # mounting_plate_with_bolt_circle.yaml
    ("duck_call.tiacad", "insert", 7471.65),              # duck_call_insert.yaml (revolve, fillet, chamfer)
    ("square_to_round.tiacad", "transition", 5371.429),
    ("hull_fairing.tiacad", "enclosure", 40768.794),
    ("sticker_fit_check.tiacad", "assembly", 167338.608),    # fit_check.yaml: 3 marked components
    ("bolted_bracket.tiacad", "bracket", 6973.805),          # T4_bolted_bracket.tiacad's bracket, tilted
    ("bolted_bracket.tiacad", "bolt_in", 944.991),
    ("toy_brick.tiacad", "brick", 866.946),
    ("pcb_assembly.tiacad", "pcb", 9600.0),
    ("sticker_divider.tiacad", "divider", 6688.8),
    ("sticker_clip.tiacad", "clip", 434.0),
    ("guitar_hanger.tiacad", "plate_drilled", 74681.914),   # guitar_hanger_named_points.yaml's plate
    ("bent_pipe.tiacad", "pipe", 3141.593),              # pipe_sweep_simple.yaml
    ("shapes.tiacad", "cone_pt", 3141.593),          # by hand: pi r^2 h / 3
    ("shapes.tiacad", "frustum", 5497.787),
    ("shapes.tiacad", "ring", 9869.604),             # 2 pi^2 R r^2
    ("shapes.tiacad", "stadium", 296.548668),     # (20 * 6 + pi 3^2) * 2
    ("shapes.tiacad", "cup", 7152.0),
    ("shapes.tiacad", "fat", 1698.437),
    ("pipe_flange.tiacad", "body", 60796.476),           # where(hub, plate): only the seam is blended
    ("pipe_flange.tiacad", "flange", 47028.97),
])
def test_golden_volumes(model, part, expected):
    assert volume(load_model(MODELS[model]), part) == pytest.approx(expected, rel=1e-6)


@pytest.mark.parametrize("model", sorted(MODELS))
def test_every_model_meets_its_contracts(model):
    doc = load_model(MODELS[model])
    if doc.expect:
        result = check_contract(doc)
        assert result.ok, result.summary()


@pytest.mark.parametrize("model", sorted(p.name for p in (GOLDENS / "negative").glob("*.tiacad")))
def test_every_negative_model_fails(model):
    """A build error naming its line, or a failed expect(): never a model that quietly builds."""
    try:
        doc = load_model(GOLDENS / "negative" / model)
    except TiaCADParserError as e:
        assert f"{model}:" in str(e), str(e)
        return
    assert doc.expect and not check_contract(doc).ok, f"{model} built and met its contracts"


def write(tmp_path, text, name="m.tiacad"):
    p = tmp_path / name
    p.write_text(text)
    return p


@pytest.mark.parametrize("text, message", [
    (f"cavity = {CUBE}\nb = cavty - cavity\n", r"m.tiacad:2: unknown name 'cavty'; did you mean 'cavity'"),
    ("a = box(widht=10, depth=10, height=10)\n", r"m.tiacad:1: box\(\) has no 'widht'; did you mean 'width'"),
    ("a = 1\na = 2\n", r"m.tiacad:2: 'a' is already defined \(line 1\)"),
    ("for i in [1]:\n    a = i\n", r"m.tiacad:1: 'for' is not part of the language; repeat a piece with row"),
    (f"a = {CUBE} + 3\n", r"cannot mix a piece and a number"),
    ("pi = 3\n", r"'pi' is a fixed built-in name"),
    (f"box = 3\na = {CUBE}\n", r"'box' is your name \(line 1\), so the built-in box\(\) can't be used"),
    ("p = [1, 2, 3]\nx = p[0]\n", r"indexing is not part of the language"),
    ("a = box(left=5, right=2, depth=1, height=1)\n", r"left 5 must be below right 2"),
    (f"a = place({CUBE}, z0=0)\n", r"place\(\) has no 'z0'; write bottom="),
    (f"a = move({CUBE}, x=1)\n", r"move\(\) has no 'x'; write move\(p, toward=right, by=5\)"),
    (f"a = {CUBE}\nb = face(a, top)\n", r"unknown function 'face'; write a side of the piece"),
])
def test_errors_name_the_line_and_suggest(tmp_path, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load_model(write(tmp_path, text))


def test_a_built_in_word_can_name_a_piece(tmp_path):
    """R8: `top` and `ring` are ordinary names until the file calls them as built-ins."""
    p = write(tmp_path, f"top = {CUBE}\nring = place(top, bottom=top.top)\nboth = top + ring\nexport(both)\n")
    assert load_model(p).get_part("both").geometry.val().BoundingBox().zlen == pytest.approx(20)


def test_front_is_minus_y_and_tilt_says_which_way(tmp_path):
    """front is the side facing the viewer (-Y); tilt(toward=back) leans the top back (+Y)."""
    p = write(tmp_path, "post = box(width=2, depth=2, height=20, bottom=0)\n"
                        "leaned = tilt(post, toward=back, by=30, about=[0, 0, 0])\n"
                        "plate = box(width=10, depth=10, height=1, front=0, bottom=0)\nexport(leaned)\n")
    doc = load_model(p)
    assert doc.get_part("leaned").geometry.val().BoundingBox().ymax > 9
    assert doc.get_part("plate").geometry.val().BoundingBox().ymin == pytest.approx(0)


def test_turn_spins_the_front_toward_the_named_side(tmp_path):
    """turn(toward=right) about the vertical: the front face's centre ends up on the right."""
    p = write(tmp_path, "slab = box(width=10, depth=2, height=4)\n"
                        "tagged = mark(slab, nose=slab.front.center)\n"
                        "turned = turn(tagged, toward=right, by=90)\n"
                        "expect(turned, bbox=[2, 10, 4])\nexport(turned)\n")
    doc = load_model(p)
    assert check_contract(doc).ok
    from tiacad_core.language.evaluator import run
    env, _ = run(str(p))
    assert env["turned"].mark("nose") == pytest.approx((1, 0, 0), abs=1e-9)


def test_parameter_override_and_unknown_override(tmp_path):
    p = write(tmp_path, "w = 10\nplate = box(left=0, width=w, depth=5, height=2)\nexport(plate)\n")
    doc = load_model(p, param_overrides={"w": 30})
    assert doc.parameters["w"] == 30
    assert doc.get_part("plate").geometry.val().BoundingBox().xlen == pytest.approx(30)
    with pytest.raises(TiaCADParserError, match="no parameter named"):
        load_model(p, param_overrides={"width": 30})


def test_override_must_name_a_parameter(tmp_path):
    """--set replaces a number or text; replacing a piece would fail later, far from the cause."""
    p = write(tmp_path, "w = 10\nplate = box(left=0, width=w, depth=5, height=2)\nexport(plate)\n")
    with pytest.raises(TiaCADParserError, match="'plate' is a piece, not a parameter"):
        load_model(p, param_overrides={"plate": 3})


def test_number_override_used_as_text(tmp_path):
    """The YAML format fails here (TCAD-19); text() takes the number as its digits."""
    p = write(tmp_path, 'number = "49"\nlabel = extrude(text(XY, number, size=5), 1)\nexport(label)\n')
    assert volume(load_model(p, param_overrides={"number": 50}), "label") > 0


def test_exports_set_default_part_and_colour(tmp_path):
    p = write(tmp_path, f'a = {CUBE}\nb = box(width=5, depth=5, height=5)\n'
                        'export(b, color="blue")\nexport(a, color="#FF0000")\n')
    doc = load_model(p)
    assert doc.default_part_name() == "b"
    assert doc.export_config["exports"] == ["b", "a"]
    assert doc.get_part("b").metadata["color"] == pytest.approx((0, 0, 1, 1))
    assert doc.get_part("a").metadata["color"] == pytest.approx((1, 0, 0, 1))


@pytest.mark.parametrize("text, message", [
    (f"a = {CUBE}\nexport(a, colour='blue')\n", r"has no option \['colour'\]"),
    (f"export({CUBE})\n", r"export\(\) takes piece names"),
])
def test_export_errors(tmp_path, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load_model(write(tmp_path, text))


def test_every_named_piece_is_a_part_and_references_are_not_inputs(tmp_path):
    p = write(tmp_path, f"base = {CUBE}\npin = place(cylinder(d=2, length=5), bottom=base.top)\n"
                        "both = base + pin\nexport(both)\n")
    doc = load_model(p)
    assert doc.parts.list_parts() == ["base", "pin", "both"]
    assert doc.dependencies == {"base": [], "pin": [], "both": ["base", "pin"]}   # pin only reads base.top
    assert doc.consumed_part_names() == {"base", "pin"}
    assert doc.get_part("pin").metadata["source_line"] == 2


def test_relation_contract_fails_with_line_and_amount(tmp_path):
    p = write(tmp_path, "pin = cylinder(d=4, length=10)\nhole = cylinder(d=6, length=12, center=[0.5, 0, 0])\n"
                        "expect(coaxial(pin, hole))\nexpect(clearance(pin, hole), min=0.9)\n"
                        "expect(pin, volume=125.664, solids=1)\nexport(pin)\n")
    result = check_contract(load_model(p))
    assert not result.ok
    messages = [f"[{v.check}] {v.message}" for v in result.violations]
    assert any(m.startswith("[coaxial] line 3 coaxial(pin, hole): off by 0.5") for m in messages), messages
    # the pin lies inside the solid 6 mm cylinder, so their true distance is 0, below min 0.9
    assert any(m.startswith("[clearance] line 4 clearance(pin, hole): 0.0000 < min 0.9") for m in messages), messages
    assert len(result.violations) == 2     # the volume check on line 5 passes


def test_side_words_check_positions(tmp_path):
    """A part turned the wrong way keeps its size; expect(p, top=...) is what catches it."""
    p = write(tmp_path, "arm = box(width=30, height=10, depth=70, back=0, bottom=0)\n"
                        "up = tilt(arm, toward=back, by=10, about=arm.back.center)\n"
                        "down = tilt(arm, toward=front, by=10, about=arm.back.center)\n"
                        "expect(up, top=22.079, front=-69.81)\nexpect(down, top=22.079)\nexport(up)\n")
    result = check_contract(load_model(p))
    messages = [f"[{v.check}] {v.message}" for v in result.violations]
    assert messages == ["[top] line 5 (down): actual=9.9240 expected=22.079 (tol 0.1)"], messages


@pytest.mark.parametrize("text, message", [
    (f"a = {CUBE}\nexpect(a, components=1)\n", r"has no \['components'\]; did you mean 'solids'"),
    (f"a = {CUBE}\nexpect(a, z1=10)\n", r"has no \['z1'\]; did you mean 'top'"),
    (f"a = {CUBE}\nb = box(width=5, depth=5, height=5)\nexpect(clearance(a, b))\n", r"needs min= and/or max="),
    (f"a = {CUBE}\nexpect(coaxial(a, a), min=1)\n", r"has no \['min'\]"),
    (f"a = {CUBE}\nb = {CUBE}\nexpect(touching(a, b), max=1)\n", r"has no \['max'\]"),
    (f"a = {CUBE}\nexpect(move(a, toward=right, by=1), volume=1)\n", r"checks a named piece or a relation"),
])
def test_expect_errors(tmp_path, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load_model(write(tmp_path, text))


# Default checks on every exported piece (TCAD-42; TIACAD_LANGUAGE_V2.md section 8 item 2, R10).

def _failures(doc):
    return [(v.check, v.message) for v in check_contract(doc).violations]


def test_exported_piece_without_expect_gets_default_checks(tmp_path):
    p = write(tmp_path, f"a = {CUBE}\nexport(a)\n")
    doc = load_model(p)
    assert [e["final"] for e in doc.expect if e.get("defaults")] == ["a"]
    assert check_contract(doc).ok


def test_cutter_short_of_a_face_leaves_a_membrane(tmp_path):
    """1 um short of the top: still one valid solid, so only the membrane check catches it."""
    p = write(tmp_path, "outer = box(width=20, depth=20, height=10, left=0, front=0, bottom=0)\n"
                        "cut = box(left=2, right=18, front=2, back=18, bottom=2, top=9.999)\n"
                        "cup = outer - cut\nexport(cup)\n")
    (check, message), = _failures(load_model(p))
    assert check == "membrane" and "0.0010 mm thick" in message and "(cup, exported)" in message


def test_flush_cutter_and_slit(tmp_path):
    flush = write(tmp_path, "outer = box(width=20, depth=20, height=10, left=0, front=0, bottom=0)\n"
                            "cup = outer - box(left=2, right=18, front=2, back=18, bottom=2, top=10)\n"
                            "export(cup)\n", name="flush.tiacad")
    assert check_contract(load_model(flush)).ok
    slit = write(tmp_path, "outer = box(width=20, depth=20, height=10, left=0, front=0, bottom=0)\n"
                           "slotted = outer - box(left=5, right=15, front=-1, back=21, bottom=4, top=4.03)\n"
                           "export(slotted)\n", name="slit.tiacad")
    assert [c for c, _ in _failures(load_model(slit))] == ["slit"]


def test_several_solids_must_be_declared(tmp_path):
    two = "a = box(width=5, depth=5, height=5, left=0)\nb = box(width=5, depth=5, height=5, left=10)\nab = a + b\n"
    (check, message), = _failures(load_model(write(tmp_path, two + "export(ab)\n", name="two.tiacad")))
    assert check == "solids" and "actual=2 expected=1" in message and "solids=N" in message
    assert check_contract(load_model(write(tmp_path, two + "expect(ab, solids=2)\nexport(ab)\n",
                                           name="two_ok.tiacad"))).ok


def test_solids_range(tmp_path):
    base = 'n = "49"\nlabel = extrude(text(XY, n, size=5), 1)\n'
    ok = write(tmp_path, base + "expect(label, solids=[1, 3])\nexport(label)\n")
    assert check_contract(load_model(ok)).ok
    assert check_contract(load_model(ok, param_overrides={"n": "8"})).ok
    (check, message), = _failures(load_model(ok, param_overrides={"n": "1234"}))
    assert check == "solids" and "expected=1 to 3" in message


@pytest.mark.parametrize("value", ["0", "[3, 1]", "[1, 2, 3]", "2.5", '"two"'])
def test_solids_must_be_a_count_or_a_range(tmp_path, value):
    p = write(tmp_path, f"a = {CUBE}\nexpect(a, solids={value})\nexport(a)\n")
    with pytest.raises(TiaCADParserError, match=r"solids= takes a count such as 1, or a range"):
        load_model(p)


@pytest.mark.parametrize("join, why", [("a & b", "share no volume"), ("a - box(width=30, depth=30, height=30)",
                                                                       "removes all of the left piece")])
def test_empty_join_is_an_error_at_its_line(tmp_path, join, why):
    """An empty piece has no sides or size; it used to crash in the kernel ('Bnd_Box is void')."""
    p = write(tmp_path, "a = box(width=5, depth=5, height=5, left=0)\nb = box(width=5, depth=5, height=5, left=10)\n"
                        f"nothing = {join}\n")
    with pytest.raises(TiaCADParserError, match=f"m.tiacad:3: the result .*{why}"):
        load_model(p)


# ---- where(a, b): edges where two pieces meet -------------------------------------------------

BASE = "base = box(width=60, depth=40, height=5, left=0, front=0, bottom=0)\n"
UPRIGHT = "upright = box(width=60, depth=5, height=45, left=0, back=base.back, bottom=0)\n"


def test_where_rounds_only_the_inside_corner_of_an_l(tmp_path):
    """The outer corner where base and upright are flush is an edge of both, not a seam."""
    doc = load_model(write(tmp_path, BASE + UPRIGHT +
                           "l = fillet(base + upright, r=3, edges=where(base, upright))\nexport(l)\n"))
    # 60 x 40 x 5 + 60 x 5 x 40 = 24,000; a 3 mm round in a 90 degree corner adds (1 - pi/4) 9 x 60
    assert volume(doc, "l") == pytest.approx(24000 + (1 - 3.14159265 / 4) * 9 * 60, rel=1e-4)


@pytest.mark.parametrize("pair", ["where(hub, plate)", "where(plate, hub)", "where(hub, joined)"])
def test_where_finds_one_seam_in_either_order_and_from_the_result(tmp_path, pair):
    from tiacad_core.language.evaluator import run, _edges
    env, _ = run(write(tmp_path, "plate = cylinder(d=80, length=8)\n"
                                 "hub = cylinder(d=36, length=20, start=plate.top.center)\n"
                                 f"joined = plate + hub\nsel = {pair}\n"))
    seam = _edges(env['joined'], env['sel']).vals()
    assert len(seam) == 1 and seam[0].Center().z == pytest.approx(env['plate'].bb().zmax)


def test_where_on_a_cut_is_the_rim_and_top_picks_one_end(tmp_path):
    from tiacad_core.language.evaluator import run, _edges
    env, _ = run(write(tmp_path, "plate = cylinder(d=80, length=8)\n"
                                 "bore = cylinder(d=24, length=8, start=plate.bottom.center)\n"
                                 "bored = plate - bore\nboth = where(bore, plate)\nupper = where(bore, bored) & top\n"))
    assert len(_edges(env['bored'], env['both']).vals()) == 2
    [rim] = _edges(env['bored'], env['upper']).vals()
    assert rim.Center().z == pytest.approx(env['plate'].bb().zmax)


def test_where_leaves_out_edges_on_a_face_the_pieces_share(tmp_path):
    """A label pocket in a face the two pieces have in common is not where they meet."""
    from tiacad_core.language.evaluator import run, _edges
    env, _ = run(write(tmp_path, BASE + "pad = box(width=20, depth=20, height=5, left=0, front=0, bottom=0)\n"
                       "label = extrude(text(base.top, \"8\", size=8, center=[40, 20, base.top]), -1)\n"
                       "part = base + pad - label\nsel = where(pad, base)\n"))
    with pytest.raises(TiaCADParserError, match="no edges match where"):
        _edges(env['part'], env['sel'])


def test_where_follows_a_curved_seam(tmp_path):
    """A branch pipe into a main pipe: the seam is a 3D saddle curve, not a circle or a line."""
    doc = load_model(write(tmp_path, "pipe = cylinder(d=30, length=60, start=[0, 0, 0])\n"
                                     "branch = cylinder(d=16, length=30, start=[0, 0, 30], along=front)\n"
                                     "tee = fillet(pipe + branch, r=2, edges=where(branch, pipe))\nexport(tee)\n"))
    plain = load_model(write(tmp_path, "pipe = cylinder(d=30, length=60, start=[0, 0, 0])\n"
                                       "branch = cylinder(d=16, length=30, start=[0, 0, 30], along=front)\n"
                                       "tee = pipe + branch\nexport(tee)\n", "plain.tiacad"))
    assert volume(doc, "tee") > volume(plain, "tee") + 1


@pytest.mark.parametrize("text, message", [
    ("a = box(width=2, depth=2, height=2, left=10)\nb = box(width=2, depth=2, height=2, left=20)\n"
     "c = fillet(a + b, r=0.5, edges=where(a, b))\n",
     r"m.tiacad:3: no edges match where\(\.\.\.\); do the two pieces meet in this one"),
    (f"a = {CUBE}\nc = fillet(a, r=1, edges=where(a, 3))\n", r"m.tiacad:2: where\(\): b needs a piece, got 3"),
])
def test_where_errors(tmp_path, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load_model(write(tmp_path, text))


# ---- ring() about any side word; kernel failures; hints that fit ------------------------------

def test_ring_along_a_side_word_turns_about_that_axis(tmp_path):
    """A wheel whose axle runs front to back: the spokes stay in the wheel's plane."""
    doc = load_model(write(tmp_path, "spoke = box(width=4, depth=8, bottom=8, top=34, front=0, cx=0)\n"
                                     "spokes = ring(spoke, count=6, along=back)\nexport(spokes)\n"))
    bb = doc.get_part("spokes").geometry.val().BoundingBox()
    assert bb.ylen == pytest.approx(8) and bb.zlen > 60


def test_kernel_failure_names_the_line_and_what_to_try(tmp_path):
    with pytest.raises(TiaCADParserError,
                       match=r"m.tiacad:2: fillet: r=20 is too large for these edges; .* about r=4\.9"):
        load_model(write(tmp_path, f"a = {CUBE}\nb = fillet(a, r=20, edges=vertical)\n"))


@pytest.mark.parametrize("text, message", [
    (f"a = ring({CUBE}, count=3, axis=Y)\n", r"ring\(\) has no 'axis'; write along="),
    (f"a = row({CUBE}, count=3, spacing=12, axis=Y)\n", r"row\(\) has no 'axis'; write toward="),
])
def test_keyword_hints_name_a_keyword_the_function_takes(tmp_path, text, message):
    with pytest.raises(TiaCADParserError, match=message):
        load_model(write(tmp_path, text))



def test_closed_void_is_a_default_failure(tmp_path):
    """A cutter entirely inside the part: valid, one solid, right outside size, and wrong."""
    p = write(tmp_path, f"b = box(width=20, depth=20, height=20)\nv = b - {CUBE}\nexport(v)\n")
    (check, message), = _failures(load_model(p))
    assert check == "void" and "1 closed void" in message


# ---- holes_in(): checked from the finished geometry ------------------------------------------------

PLATE = ("plate = box(width=60, depth=40, height=6, left=0, front=0, bottom=0)\n"
         "part = plate - drill(plate.top, d=4.5, at=[[10, 10, 0], [50, 10, 0]])"
         " - drill(plate.top, d=8, at=[10, 10, 0], depth=2)\n")


def _contract(tmp_path, checks):
    return check_contract(load_model(write(tmp_path, PLATE + checks + "export(part)\n")))


@pytest.mark.parametrize("checks", [
    "expect(holes_in(part, d=4.5, count=2, through=True, along=top))\n",
    "expect(holes_in(part, d=4.5, at=[[10, 10, 0], [50, 10, 99]]))\n",      # along the axis is ignored
    "expect(holes_in(part, d=8, count=1, through=False, depth=2))\n",        # the counterbore
    "expect(holes_in(part, d=8, open=top))\n",                              # cut from the top
    "expect(holes_in(part, d=3, count=0))\n",                               # there must be none
])
def test_holes_as_built_pass(tmp_path, checks):
    result = _contract(tmp_path, checks)
    assert result.ok, result.summary()


@pytest.mark.parametrize("checks, message", [
    ("expect(holes_in(part, d=4.5, count=3))\n", r"2 holes of d 4.5, expected 3"),
    ("expect(holes_in(part, d=4.5, at=[[10, 10, 0], [50, 12, 0]]))\n", r"no hole of d 4.5 at \[50, 12, 0\] \(nearest axis 2.000 away\)"),
    ("expect(holes_in(part, d=8, through=True))\n", r"expected through"),
    ("expect(holes_in(part, d=8, depth=3))\n", r"depth 2, expected 3"),
    ("expect(holes_in(part, d=2.25, count=2))\n", r"0 holes of d 2.25.*holes found: d 8 blind"),   # radius for diameter
    ("expect(holes_in(part, d=4.5, count=2, along=right))\n", r"0 holes of d 4.5 along X, expected 2"),
    ("expect(holes_in(part, d=8, open=bottom))\n", r"open at the top.*expected open at the bottom"),
    ("expect(holes_in(part, d=3))\n", r"no hole of d 3 \(count=0"),                    # nothing found is not a pass
    ("expect(holes_in(part, d=3, through=True))\n", r"no hole of d 3"),
    ("expect(holes_in(part, d=4.5, along=right))\n", r"no hole of d 4.5 along X"),
    ("expect(holes_in(part, d=4.5, depth=3))\n", r"through.*expected blind, because depth="),   # meant to stop, goes through
    ("expect(holes_in(part, d=4.5, open=top))\n", r"through.*expected blind, because open="),
    ("expect(holes_in(part, d=4.5, through=True, depth=3))\n", r"expected blind, because depth="),    # contradicts itself
])
def test_holes_that_differ_fail_and_list_what_was_found(tmp_path, checks, message):
    result = _contract(tmp_path, checks)
    assert not result.ok
    assert re.search(message, result.summary(), re.S), result.summary()


def test_a_rounded_inside_corner_is_not_a_hole(tmp_path):
    from tiacad_core.language.evaluator import run
    from tiacad_core.language.features import find_holes
    env, _ = run(write(tmp_path, "b = box(width=30, depth=30, height=10, bottom=0)\n"
                                 "pocket = fillet(box(width=20, depth=20, height=6, top=10), r=3, edges=vertical)\n"
                                 "tray = b - pocket\n"))
    assert find_holes(env['tray'].shape) == []


def test_holes_in_is_only_a_check(tmp_path):
    with pytest.raises(TiaCADParserError, match=r"holes_in\(\) is a check; use it inside expect"):
        load_model(write(tmp_path, f"a = {CUBE}\nh = holes_in(a, d=3)\n"))



# ---- cylinders_in(): outward cylinders, one per stretch along the axis --------------------------

SHAFT = ("seat_a = cylinder(d=30, length=20, start=[0, 0, 0])\n"
         "middle = cylinder(d=40, length=80, start=seat_a.end)\n"
         "seat_b = cylinder(d=30, length=20, start=middle.end)\n"
         "shaft = seat_a + middle + seat_b\n")


def test_cylinders_in_counts_the_two_seats_of_a_stepped_shaft(tmp_path):
    """Both seats share an axis and a diameter; they are two cylinders, not one 120 mm long."""
    result = check_contract(load_model(write(tmp_path, SHAFT +
        "expect(cylinders_in(shaft, d=40, length=80))\nexpect(cylinders_in(shaft, d=30, length=20, count=2))\n"
        "export(shaft)\n")))
    assert result.ok, result.summary()


@pytest.mark.parametrize("checks, message", [
    ("expect(cylinders_in(shaft, d=30, length=25, count=2))\n", r"0 cylinders of d 30, 25 long, expected 2.*cylinders found: d 40, 80 long"),
    ("expect(cylinders_in(shaft, d=40))\nexpect(cylinders_in(shaft, d=30))\n", r"2 cylinders of d 30, expected 1"),
    ("expect(cylinders_in(shaft, d=40, along=right))\n", r"0 cylinders of d 40 along X"),
])
def test_cylinders_in_failures(tmp_path, checks, message):
    result = check_contract(load_model(write(tmp_path, SHAFT + checks + "export(shaft)\n")))
    assert not result.ok and re.search(message, result.summary(), re.S), result.summary()


def test_a_hole_split_by_a_cross_hole_is_two_holes(tmp_path):
    from tiacad_core.language.evaluator import run
    from tiacad_core.language.features import find_holes
    env, _ = run(write(tmp_path, "tube = cylinder(d=30, length=60, start=[0, 0, 0]) - cylinder(d=24, length=60, start=[0, 0, 0])\n"
                                 "cross = tube - cylinder(d=6, length=40, start=[0, -20, 30], along=back)\n"))
    six = [h for h in find_holes(env['cross'].shape) if abs(h.d - 6) < 1e-6]
    assert len(six) == 2 and all(h.through for h in six)
