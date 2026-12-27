"""The standard library: every part meets its own checks, is documented, and can be read with use("std/...")."""

import re
from pathlib import Path

import pytest

from tiacad_core.language import evaluator as ev
from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract
from tiacad_core.utils.exceptions import TiaCADParserError

STD = Path(ev.STD)
FILES = sorted(STD.rglob("*.tiacad"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_a_library_part_is_right(path):
    """The four nuts shipped for months with a bore that stopped halfway: their tests asked only whether it removed something."""
    doc = load_model(str(path))
    result = check_contract(doc)
    assert result.ok, result.summary()
    assert doc.model_warnings() == []
    text = path.read_text()
    assert text.startswith('"""') and "expect(" in text and "\nexport(" in text
    assert "drill(" not in text or "holes_in(" in text, "a library part with a hole has to check it"


def test_the_list_names_every_file():
    listed = re.findall(r"\]\(([\w/]+\.tiacad)\)", (STD / "README.md").read_text())
    assert sorted(listed) == sorted(p.relative_to(STD).as_posix() for p in FILES)


def test_use_reads_the_library_from_any_folder(tmp_path):
    path = tmp_path / "m.tiacad"
    path.write_text("""plate = box(width=20, depth=20, height=6, bottom=0)
part = plate - drill(plate.top, d=3.4)
bolt = place(use("std/hardware/m3_screw.tiacad", length=12).screw, seat=plate.top.center)
nut = place(use("std/hardware/m3_nut.tiacad").nut, end=plate.bottom.center)
expect(bolt, top=9, bottom=-6)
expect(coaxial(bolt, nut))
expect(no_overlap(bolt, part))
expect(touching(nut, part))
export(part)
""")
    result = check_contract(load_model(str(path)))
    assert result.ok, result.summary()


@pytest.mark.parametrize("name, says", [("std/hardware/m3_scew.tiacad", "did you mean 'std/hardware/m3_screw.tiacad'"),
                                        ("std/hardware/m3_screw", "did you mean 'std/hardware/m3_screw.tiacad'"), ("std/zzz", "it has std/hardware/")])
def test_a_library_part_that_does_not_exist(tmp_path, name, says):
    path = tmp_path / "m.tiacad"
    path.write_text(f'a = use("{name}")\n')
    with pytest.raises(TiaCADParserError, match=says):
        load_model(str(path))
