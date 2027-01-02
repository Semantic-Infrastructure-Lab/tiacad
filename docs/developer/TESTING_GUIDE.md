---
title: "TiaCAD testing guide"
type: guide
beth_topics:
  - tiacad
  - testing
  - correctness
  - visual-regression
---

# TiaCAD testing guide

How to run the tests, what each group protects, and where a new test goes. How to show that one *model* is right is a
different question: [MODEL_VALIDATION.md](MODEL_VALIDATION.md).

## Running them

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -m "not visual" -n 8     # everything but the image comparisons
env -u PYTHONPATH .venv/bin/python -m pytest -m visual -n 4           # the image comparisons
env -u PYTHONPATH .venv/bin/python -m pytest tiacad_core/tests/test_language -n 4
env -u PYTHONPATH .venv/bin/python -m pytest --lf                     # only what failed last time
```

On a 12-thread laptop the first command takes about three minutes and the second a few seconds. CI runs both on every push to `main`, on Python 3.11, 3.12 and 3.13. Only 3.12 has the pinned packages; the others get the
newest, so code that calls `manifold3d` has to work with 3.5 and 4. To try the newest one here:
`.venv/bin/python -m pip install --no-deps --target /tmp/m4 manifold3d`, then run the tests with `PYTHONPATH=/tmp/m4`. `env -u PYTHONPATH` matters only if you have one set: another package can shadow
a standard module.

To check models without the test suite: `./tiacad verify examples/language/*.tiacad`.

## What protects what

Under `tiacad_core/tests/`:

| Tests | Catch |
|---|---|
| `test_language/test_front_end.py`, `test_nothing_is_misread.py`, `test_checks_you_can_believe.py` | A word that builds the wrong thing, a mistake in a model that gets no error, a check that passes when it should not |
| `test_language/test_differential_language.py` | A piece that a second geometry kernel, with separate code for every word, builds differently. Every language model is covered |
| `test_language/test_reference.py`, `test_docs/` | A word with no help entry, an example in the docs that does not build, a broken link |
| `test_correctness/test_embedded_contracts.py` | A model in `examples/` that fails its own `expect()` |
| `test_correctness/test_determinism.py` | A model whose mesh changed at all since it was recorded in `golden_hashes.json` |
| `test_correctness/test_golden_step.py` | A change in a part's faces and edges, against STEP files |
| `test_correctness/test_metamorphic.py`, `test_property_based.py` | A broken rule that holds for any part: moving keeps the volume, a cut never adds any |
| `test_exporters/test_3mf_is_a_solid.py` | A 3MF file whose pieces are not closed solids. Every example is written and read back |
| `test_visual_regression.py` | A change in how a few basic shapes are drawn ([how it works](../../tiacad_core/tests/VISUAL_REGRESSION_README.md)) |
| `test_every_test_runs.py` | A test that pytest cannot reach, or that skips |
| `test_scripts/`, `test_cli/`, `test_exporters/` | The commands, the printing scripts, the files written |
| `test_validation/` | The warnings `verify` gives, and printability advice |
| `test_language/test_convert.py`, `test_convert_every_feature.py` | `tiacad convert` turning a YAML model into a different solid. What to compare with was recorded from the YAML engine before it was removed |

Only two of these know what is *right* without being told: the second kernel and the rules that hold for any part. The golden
files and pictures only say that something changed. If a picture was taken of a bug, the test defends the bug.

## Where a new test goes

- **A new or changed word of the language:** its meaning in `test_front_end.py`, its mistakes in `test_nothing_is_misread.py`, and
  its second version in `tiacad_core/testing/differential_language.py`. A word with no second version has to be added to the list
  in `test_differential_language.py`, so the gap is a decision and not an accident.
- **A bug:** first the smallest model that shows it. Then look for the same mistake in the neighbouring words and checks.
- **A new check, or a change to one:** test that it *fails* on a part that is wrong. A check that cannot fail proves nothing:
  for its first three weeks `holes_in` passed on parts with no hole at all.
- **Never skip.** Every package is required, so let a missing one fail. `test_every_test_runs.py` refuses a skip.
- **A new example:** put `expect()` in the file. The tests find it by themselves. Record its mesh with
  `scripts/update_determinism_goldens.py --model FILE`.

```python
def test_a_blind_hole_stops_where_it_should(tmp_path):
    path = tmp_path / "m.tiacad"
    path.write_text("plate = box(width=20, depth=20, height=10, bottom=0)\n"
                    "part = plate - drill(plate.top, d=4, depth=6)\n"
                    "expect(holes_in(part, d=4, count=1, depth=6, open=top))\n"
                    "export(part)\n")
    result = check_contract(load_model(str(path)))      # tiacad_core.testing.contracts, tiacad_core.loader
    assert result.ok, result.summary()
```

Work expected numbers out by hand and write them down. A number read off the build only proves that the build has not changed.

`tiacad_core.testing` has helpers for tests in Python: `get_dimensions`, `get_volume`, `get_surface_area`, and `check_pieces` for the second kernel.

## When the geometry is meant to change

1. Look at the part: `./tiacad render FILE`, `./tiacad describe FILE -p NAME`.
2. Record the new mesh: `scripts/update_determinism_goldens.py --model FILE`, then read the diff. Volume and size should have
   changed by what you expect, and no other model's entry should have moved.

## The trust gallery

`examples/trust/` holds 24 of the simplest possible models, about one for each thing the kernel does. Each says in its first lines what
its picture should show. `scripts/trust_render.py --gallery` draws them all into `trust_output/`; someone then looks at every one and
records it in [SIGNOFF.md](../../examples/trust/SIGNOFF.md). Do that after changing the renderer or a word they use.

To turn a part over in your hands: `./tiacad build FILE -o part.stl && f3d part.stl`.
