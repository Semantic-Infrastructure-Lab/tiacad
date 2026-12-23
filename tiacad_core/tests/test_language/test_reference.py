"""The reference covers the whole language, its examples build, and the written copy is current."""

from pathlib import Path

import pytest

from tiacad_core.cli import main
from tiacad_core.language import EXPORT_OPTIONS, PIECE_CHECKS
from tiacad_core.language import evaluator as ev
from tiacad_core.language import reference as ref
from tiacad_core.loader import load_model
from tiacad_core.testing.contracts import check_contract

REPO = Path(__file__).resolve().parents[3]
BUILT_IN = {*ev.FUNCS, *ev.MATH, *ev.SHADOWABLE, *ev.STATEMENTS, *ev.UNITS, "use",
            *(k for k in ev.FIXED if not k.startswith("_"))}


def test_every_built_in_word_has_an_entry():
    assert sorted(w for w in BUILT_IN if ref.lookup(w) is None) == []


def test_every_entry_is_a_built_in_word():
    assert sorted(w for k in ref.ENTRIES for w in k.split() if w not in BUILT_IN) == []


@pytest.mark.parametrize("word", [w for w in ref.ENTRIES if w in ev.FUNCS])
def test_explained_arguments_exist(word):
    assert set(ref.ENTRIES[word].args) <= set(ev.signature(ev.FUNCS[word])) | {"points", "segments", "pieces", "profiles"}


def test_every_check_and_export_option_is_explained():
    assert PIECE_CHECKS <= {w for k in ref.ENTRIES["expect"].args for w in k.split()}
    assert EXPORT_OPTIONS == set(ref.ENTRIES["export"].args)


@pytest.mark.parametrize("word", ref.ENTRIES)
def test_example_builds_and_holds(word, tmp_path):
    (tmp_path / "dims.tiacad").write_text("wall = 3\nouter_w = 60\n")
    path = tmp_path / "m.tiacad"
    path.write_text(ref.PRELUDE + ref.ENTRIES[word].example + "\n")
    doc = load_model(str(path))
    result = check_contract(doc)
    assert result.ok, result.summary()
    assert doc.model_warnings() == []


def test_the_written_reference_is_current():
    """If this fails: ./tiacad help --markdown > docs/user/LANGUAGE_REFERENCE.md"""
    assert (REPO / "docs/user/LANGUAGE_REFERENCE.md").read_text() == ref.markdown()


@pytest.mark.parametrize("word, says", [
    ("fillet", "Rounds edges"), ("fillet()", "Rounds edges"), ("top", "six side words"), ("cm", "Units"), (".width", "its size left to right"),
])
def test_help_explains(word, says, capsys):
    assert main(["help", word]) == 0
    assert says in capsys.readouterr().out


@pytest.mark.parametrize("word, says", [("rotate", "write tilt("), ("filet", "did you mean fillet"), ("countersink", "write cone("), ("hexagon", "ngon(")])
def test_help_for_a_word_it_does_not_have(word, says, capsys):
    assert main(["help", word]) == 1
    assert says in capsys.readouterr().err


@pytest.mark.parametrize("word", sorted(ev.FUNCS))
def test_a_complete_model_shows_every_word(word):
    """polygon() on a side was wrong for two weeks because no sample used one: a new word comes with a model that needs it."""
    assert ref.in_use(word), f"no model in examples/language/ calls {word}()"


def test_help_points_to_the_models(capsys):
    assert main(["help", "loft"]) == 0
    assert "In use: examples/language/square_to_round.tiacad" in capsys.readouterr().out


def test_help_lists_every_word(capsys):
    assert main(["help"]) == 0
    listed = capsys.readouterr().out
    assert all(word in listed for word in BUILT_IN)
