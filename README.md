---
project: tiacad
type: software
status: active
beth_topics:
- tiacad
- tiacad-language
- software
tags:
- cad
- parametric-design
- 3d-modeling
- 3d-printing
---

# TiaCAD

Parametric CAD as short, checkable text files. A model is a list of named pieces joined with
`+ - &`, placed by their sides (`left right front back bottom top`), with the checks that prove it
right (`expect(...)`) written next to the geometry. It builds with CadQuery/OpenCascade and exports
3MF (with colours), STL and STEP.

It is written for models that an AI agent writes and a person reviews: every size is labelled,
every direction is a word, every misspelling is an error, and the tools describe geometry in words
so a mistake can be found without opening a viewer.

```python
"""Mounting plate with four corner holes and a central boss. Units mm."""
plate   = box(width=80, depth=60, height=6, left=0, front=0, bottom=0)
corners = [[8, 8, plate.top], [72, 8, plate.top], [8, 52, plate.top], [72, 52, plate.top]]
boss    = cylinder(d=20, length=10, start=plate.top.center)
mount   = fillet(plate + boss, r=2, edges=where(boss, plate)) - drill(plate.top, d=4.5, at=corners)

expect(mount, bbox=[80, 60, 16], solids=1)
expect(holes_in(mount, d=4.5, through=True, at=[[8, 8, 0], [72, 8, 0], [8, 52, 0], [72, 52, 0]]))
export(mount, color="gray")
```

## Status

- **The TiaCAD language** (`.tiacad` files) is the format going forward. It is used in production
  for the numbered sticker trays and is the format for every new model.
- **The older YAML format** still loads (the tool picks the format from the file's content) and is
  in maintenance: no new features. Existing YAML models are being converted, after which the YAML
  parser is removed. Plan: [ROADMAP.md](ROADMAP.md) and
  [docs/architecture/LANGUAGE_MIGRATION.md](docs/architecture/LANGUAGE_MIGRATION.md).
- Open work is tracked in [TASKS.md](TASKS.md) (`tt list`); what changed is in
  [CHANGELOG.md](CHANGELOG.md); current limits are in [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).

## Quick start

Requires Python 3.11 or newer.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

./tiacad verify examples/language/mounting_plate.tiacad     # build and check every expect()
./tiacad build  examples/language/mounting_plate.tiacad     # writes mounting_plate.3mf
./tiacad build  examples/language/mounting_plate.tiacad -o plate.stl
```

`./tiacad` re-runs itself under the repo's `.venv` when there is one, without your `PYTHONPATH`, so
other packages cannot shadow its own. The scripts and tests are plain Python: run those with
`env -u PYTHONPATH .venv/bin/python ...` if you have one set.

Then read [docs/user/LANGUAGE_QUICKSTART.md](docs/user/LANGUAGE_QUICKSTART.md), or follow the
[tutorial](docs/user/TUTORIAL.md). `./tiacad help` lists every word of the language and `./tiacad help fillet`
explains one. Complete models: [examples/language/](examples/language/README.md).

## Commands

| Command | What it does |
|---|---|
| `help [WORD]` | Explain a word of the language, or list them all |
| `build FILE [-p NAME] [-o OUT]` | Build what the model exports to 3MF (default), STL or STEP; `-p` builds any named piece |
| `verify FILE...` | Build and evaluate every `expect()`; exits non-zero on a failure (`--json` for tools) |
| `check FILE` | Size and volume of every piece |
| `describe FILE -p NAME` | A piece in words: sides, holes, rounds, what each join step removed or added |
| `render FILE` | An 8-view PNG for a visual check (`--section y=40` for a cutaway) |
| `section FILE` | Where a part is solid at a plane or along a line (thin walls, floors) |
| `convert FILE.yaml` | Rewrite a YAML model in the language |
| `watch FILE` | Rebuild on every save |
| `validate-geometry`, `audit`, `debug`, `measure`, `info` | Printability checks, batch builds, debug bundles |

`build`, `verify`, `check`, `describe`, `render`, `section` and `validate-geometry` take
`--set NAME=VALUE` to override a top-level parameter.

## Documentation

| Read | For |
|---|---|
| [docs/user/LANGUAGE_QUICKSTART.md](docs/user/LANGUAGE_QUICKSTART.md) | Writing models in the language |
| [docs/user/TUTORIAL.md](docs/user/TUTORIAL.md) | A part built step by step |
| [docs/user/LANGUAGE_REFERENCE.md](docs/user/LANGUAGE_REFERENCE.md) | Every word, with an example of each |
| [docs/architecture/TIACAD_LANGUAGE_SPEC.md](docs/architecture/TIACAD_LANGUAGE_SPEC.md) | The full language definition (sections 1-15) and its implementation plan (section 20) |
| [docs/architecture/TIACAD_LANGUAGE_GOALS.md](docs/architecture/TIACAD_LANGUAGE_GOALS.md) | Who the language is for and how features are judged |
| [docs/developer/MODEL_VALIDATION.md](docs/developer/MODEL_VALIDATION.md) | How to check a model is right, not only that it builds |
| [docs/developer/PRINTERS.md](docs/developer/PRINTERS.md) | Printers, slicer settings and print results |
| [docs/user/YAML_REFERENCE.md](docs/user/YAML_REFERENCE.md) | The older YAML format, for existing models |
| [docs/DOCUMENTATION_MAP.md](docs/DOCUMENTATION_MAP.md) | Every document, by task |

## Layout

```
tiacad                  CLI launcher
tiacad_core/
  language/             the language: evaluator, describe, feature finding, YAML converter
  parser/               the YAML format (removed after migration)
  cli/                  commands
  testing/              contracts, determinism, differential tests
  tests/                the test suite
examples/               models (examples/README.md); start in examples/language/
scripts/                tray batches, slicing, model comparison, migrations
eval/                   a prepared, unrun evaluation against build123d
docs/                   user, developer and architecture documentation
```

## Tests

```bash
env -u PYTHONPATH .venv/bin/python -m pytest -m "not visual" -n auto
```

`-m "not visual"` skips the image-comparison tests; CI runs them separately. Every example with
`expect()` is also built and compared against recorded hashes
(`tiacad_core/tests/test_correctness/test_determinism.py`); after a deliberate geometry change, run
`scripts/update_determinism_goldens.py --model FILE` and review the diff. What each group of tests protects:
[TESTING_GUIDE](docs/developer/TESTING_GUIDE.md).

## License

Apache 2.0; see [LICENSE](LICENSE). Built on [CadQuery](https://github.com/CadQuery/cadquery).
