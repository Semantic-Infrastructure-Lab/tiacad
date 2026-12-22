"""The language's user docs are true: their code builds, and the examples index matches the folder."""

import re
from pathlib import Path

import pytest

from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract
from tiacad_core.validation.assembly_validator import AssemblyValidator

REPO = Path(__file__).resolve().parents[3]
EXAMPLES = REPO / "examples/language"


def python_blocks(doc):
    return re.findall(r"```python\n(.*?)```", (REPO / doc).read_text(), re.S)


def lines(text):
    return [line for line in text.splitlines() if line.strip()]


def test_the_tutorial_builds_the_example_it_links_to():
    assert lines("".join(python_blocks("docs/user/TUTORIAL.md"))) == lines((EXAMPLES / "shelf_bracket.tiacad").read_text())


def test_every_step_of_the_tutorial_builds(tmp_path):
    blocks = python_blocks("docs/user/TUTORIAL.md")
    for n in range(1, len(blocks) + 1):
        path = tmp_path / f"step{n}.tiacad"
        path.write_text("".join(blocks[:n]))
        assert check_contract(load_model(str(path))).ok, f"after code block {n}"


def test_the_quickstart_and_readme_models_hold(tmp_path):
    for doc in ("docs/user/LANGUAGE_QUICKSTART.md", "README.md"):
        path = tmp_path / "m.tiacad"
        path.write_text(python_blocks(doc)[0])
        assert check_contract(load_model(str(path))).ok, doc


def test_the_index_lists_every_example_and_nothing_else():
    listed = re.findall(r"\]\((\w+\.tiacad)\)", (EXAMPLES / "README.md").read_text())
    assert sorted(listed) == sorted(p.name for p in EXAMPLES.glob("*.tiacad"))


@pytest.mark.parametrize("name", sorted(p.name for p in EXAMPLES.glob("*.tiacad")))
def test_an_example_is_one_to_copy(name):
    """Described, checked, exported, and with nothing for the tools to complain about."""
    text = (EXAMPLES / name).read_text()
    doc = load_model(str(EXAMPLES / name))
    assert text.startswith('"""') and "\nexport(" in text and "\nexpect(" in text
    assert check_contract(doc).ok
    assert doc.model_warnings() == []
    assert [i.message for i in AssemblyValidator().validate_document(doc).issues if i.severity.name != "INFO"] == []


def test_the_command_page_covers_every_command_and_option():
    from tiacad_core.cli.parser import create_parser
    page = (REPO / "docs/developer/CLI.md").read_text()
    [commands] = [a.choices for a in create_parser()._actions if isinstance(a.choices, dict)]
    missing = [name for name in commands if not re.search(rf"^## .*\b{re.escape(name)}\b", page, re.M)]
    missing += [f"{name} {flag}" for name, sub in commands.items() for action in sub._actions
                for flag in action.option_strings if flag not in ("-h", "--help") and f"`{flag}" not in page and f" {flag}" not in page]
    assert missing == []
