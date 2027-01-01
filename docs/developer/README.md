# Working on TiaCAD

Set up, then run the tests once to see that everything works:

```bash
git clone https://github.com/Semantic-Infrastructure-Lab/tiacad.git && cd tiacad
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -m "not visual" -n auto
```

| To | Read |
|---|---|
| Find what to work on | [ROADMAP](../../ROADMAP.md) for the order, `tt list --actionable` for the tasks |
| Change the language | [TIACAD_LANGUAGE_GOALS](../architecture/TIACAD_LANGUAGE_GOALS.md) first (how a feature is judged), then [TIACAD_LANGUAGE_SPEC](../architecture/TIACAD_LANGUAGE_SPEC.md) |
| Write or run tests | [TESTING_GUIDE](TESTING_GUIDE.md) |
| Show that a model is right | [MODEL_VALIDATION](MODEL_VALIDATION.md) |
| Look up a command | [CLI](CLI.md) |
| Print something | [PRINTERS](PRINTERS.md) |
| See how the YAML models were moved over | [LANGUAGE_MIGRATION](../architecture/LANGUAGE_MIGRATION.md) |

Everything else is in the [documentation map](../DOCUMENTATION_MAP.md).

## Adding or changing a word of the language

1. Name the real model that needs it. The goals page says why an imagined need waits.
2. Write the function in `tiacad_core/language/evaluator.py`, with its argument kinds. A mistake in using it must be an error that says what to
   write instead.
3. Add its entry to `tiacad_core/language/reference.py`, then
   `./tiacad help --markdown > docs/user/LANGUAGE_REFERENCE.md`.
4. Give it a second version in `tiacad_core/testing/differential_language.py`, or list it as having none.
5. Use it in a model in `examples/language/`, and add the model to the table there.

The tests fail until steps 3 to 5 are done.

## The code

The [README](../../README.md#layout) shows the layout. New work goes in `language/`, `cli/`, `testing/` and `scripts/`. `language/convert.py` reads the
retired YAML format, and goes one release after it: fix what is broken there, add nothing.

Run `ruff check` on the files you touch. Update the docs in the same change.
