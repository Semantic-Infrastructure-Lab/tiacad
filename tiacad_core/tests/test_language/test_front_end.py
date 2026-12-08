"""The TiaCAD language front end (version 2 vocabulary): goldens, contracts, errors, exports, overrides.

The models live in docs/architecture/language_prototype/v2/ until migration (spec section 20.2,
phase 5) moves them into examples/. Every golden volume below was checked against the YAML build
of the same model, against the version 1 prototype, or by hand (spec section 18;
docs/architecture/TIACAD_LANGUAGE_V2.md section 5). negative/ holds models that must fail, each
with a message that names the fix or a failed expect()."""

from pathlib import Path

import pytest

from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract
from tiacad_core.utils.exceptions import TiaCADParserError

MODELS = Path(__file__).resolve().parents[3] / "docs/architecture/language_prototype/v2"
CUBE = "box(width=10, depth=10, height=10)"


def volume(doc, name):
    return doc.get_part(name).geometry.val().Volume()


@pytest.mark.parametrize("model, part, expected", [
    ("bin.tiacad", "bin", 80107.904),                # sticker_bin.yaml
    ("plate.tiacad", "final", 168354.116),           # mounting_plate_with_bolt_circle.yaml
    ("duck.tiacad", "insert", 7471.65),              # duck_call_insert.yaml (revolve, fillet, chamfer)
    ("loft.tiacad", "transition", 5371.429),
    ("fairing.tiacad", "enclosure", 40768.794),
    ("fit_check.tiacad", "assembly", 167338.608),    # fit_check.yaml: 3 marked components
    ("bolted.tiacad", "bracket", 6973.805),          # T4_bolted_bracket.tiacad's bracket, tilted
    ("bolted.tiacad", "bolt_in", 944.991),
    ("lego.tiacad", "brick", 866.946),
    ("pcb.tiacad", "pcb", 9600.0),
    ("divider.tiacad", "divider", 6688.8),
    ("clip.tiacad", "clip", 434.0),
    ("guitar.tiacad", "plate_drilled", 74681.914),   # guitar_hanger_named_points.yaml's plate
    ("sweep.tiacad", "pipe", 3141.593),              # pipe_sweep_simple.yaml
    ("shapes.tiacad", "cone_pt", 3141.593),          # by hand: pi r^2 h / 3
    ("shapes.tiacad", "frustum", 5497.787),
    ("shapes.tiacad", "ring", 9869.604),             # 2 pi^2 R r^2
    ("shapes.tiacad", "stadium", 296.548668),     # (20 * 6 + pi 3^2) * 2
    ("shapes.tiacad", "cup", 7152.0),
    ("shapes.tiacad", "fat", 1698.437),
])
def test_golden_volumes(model, part, expected):
    assert volume(load_model(MODELS / model), part) == pytest.approx(expected, rel=1e-6)


@pytest.mark.parametrize("model", sorted(p.name for p in MODELS.glob("*.tiacad")))
def test_every_model_meets_its_contracts(model):
    doc = load_model(MODELS / model)
    if doc.expect:
        result = check_contract(doc)
        assert result.ok, result.summary()


@pytest.mark.parametrize("model", sorted(p.name for p in (MODELS / "negative").glob("*.tiacad")))
def test_every_negative_model_fails(model):
    """A build error naming its line, or a failed expect(): never a model that quietly builds."""
    try:
        doc = load_model(MODELS / "negative" / model)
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
    ("for i in [1]:\n    a = i\n", r"m.tiacad:1: For is not part of the language"),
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
