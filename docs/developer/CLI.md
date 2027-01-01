---
title: "TiaCAD command line"
type: reference
beth_topics:
  - tiacad
  - cli
  - command-line
---

# TiaCAD command line

Every command takes a model file. `.tiacad` files are the TiaCAD language; YAML models still load. `./tiacad COMMAND --help`
lists a command's options. To look up a word of the *language*, use `./tiacad help WORD`.

| I want to | Command |
|---|---|
| know what a word means | [`help`](#help) |
| know whether the model is right | [`verify`](#verify) |
| know where something is, or what a step did | [`describe`](#describe), [`measure`](#measure) |
| see it | [`render`](#render) |
| know whether it will print | [`validate-geometry`](#validate-geometry), [`section`](#section) |
| make the file for the slicer | [`build`](#build) |
| slice it for the Creator 5 Pro | `scripts/print_part.py`, in [PRINTERS.md](PRINTERS.md) |
| work with instant feedback | [`watch`](#watch) |

## Installation

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./tiacad --help
```

`./tiacad` re-runs itself under the checkout's `.venv`, without your `PYTHONPATH`, so it always uses the pinned packages. Set
`TIACAD_NO_VENV=1` to use the interpreter that started it. `python -m tiacad_core` is the same program.

## Common options

- `--set NAME=VALUE` overrides a parameter for one run, and can be repeated: `--set H=80 --set wall=2.4`. The file is not
  changed. An unknown name is an error. It works with `build`, `verify`, `check`, `describe`, `render`, `section` and
  `validate-geometry`. Checks are written for the default values, so `verify --set` may fail for that reason alone.
- `-p NAME` (`--part`) picks a piece. Any named piece can be built, drawn or described, not only exported ones.
- `--json` prints a result for tools (`verify`, `describe`, `measure`, `section`, `debug`).
- `-v` (`--verbose`) adds the traceback to an error.
- `--no-color`, before the command, turns colour off. `--version` prints the version.

**Exit codes:** 0 success; 1 a failed check, a failed build or a bad request; 130 stopped with Ctrl+C.

## help

```bash
./tiacad help                   # every word of the language, by purpose
./tiacad help fillet where      # what these mean, with examples
```

Each word ends with the simplest models in `examples/language/` that use it. It also answers words from other tools: `help rotate`
says to write `tilt` or `turn`, and `help countersink` gives the two cutters. `--markdown` prints the whole
reference, which is how [LANGUAGE_REFERENCE.md](../user/LANGUAGE_REFERENCE.md) is made.

## verify

Builds each model and measures the finished solids against every `expect(...)`. Exits 1 if any check fails or a file is missing, so
it suits CI. `--json` prints one record for one file, a list for several.

```bash
./tiacad verify examples/language/box_with_lid.tiacad
./tiacad verify examples/language/*.tiacad                 # several: each is checked, then a count
```

It also warns, without failing, about steps that are probably mistakes: a cut that misses, an addition that adds nothing, a
later cut that removes something just added, and an `expect` whose numbers come from the model's own parameters.

## describe

A piece of a language model in words: sides, size, holes, rounds, marks, what each join step removed or added, and what it
touches. The quickest way to find out why something is not where you meant it. Without `-p` it describes the first export.

```bash
./tiacad describe examples/language/shelf_bracket.tiacad -p drilled
```

## measure

The distance between two pieces, sides or points.

```bash
./tiacad measure examples/language/box_with_lid.tiacad base.top closed_lid.bottom
./tiacad measure examples/language/bolted_bracket.tiacad bracket.hole_top bolt_in.start
```

Two pieces give the gap between the solids; two parallel sides, the distance between them; two points, the offset as well.
For YAML models it takes reference names such as `base.face_top`, and reports angle and alignment.

## check

The size and volume of every named piece. `--contract` runs the model's checks too.

## render

Writes an 8-view picture, `NAME_trust.png`, of what the model exports.

- `-p NAME`, repeatable, draws those pieces instead: `-p base -p closed_lid` shows a box with its lid on.
- `--section AXIS=VALUE` draws one capped cutaway, `NAME_section.png`: `--section x=40`.
- `-o OUTPUT` (`--output`) names the picture. `--no-markers` hides the markers on validation warnings.
- `--validate-schema` is for YAML models.

## build

Writes `NAME.3mf` holding every exported piece with its colour. `-o plate.stl` or `-o plate.step` (`--output`) writes the other
formats, which hold one piece: the first export, or the one named with `-p`.

`-s` (`--stats`) prints counts. For YAML models only: `--show-deps text|dot|both` and `--validate-schema`.

## validate-geometry

Meshes each exported piece and checks that it is watertight and in one part, then gives printing advice that never changes the
exit code:

- `--bed 256x256x256` says whether it fits the printer, as modelled or turned.
- `--min-wall MM` warns about walls thinner than this (default 0.8). It is an estimate from 20,000 sampled points,
  between surfaces that face each other within 45 degrees, so a corner is not mistaken for a thin wall.
- `--overhang-angle DEG` sets what counts as needing support (default 45).

## section

Where a piece is solid along a plane or a line, in numbers.

```bash
./tiacad section examples/language/box_with_lid.tiacad --plane z=15            # wall thicknesses at that height
./tiacad section examples/language/box_with_lid.tiacad --line x@y=25,z=15      # solid stretches along one line
```

`--step MM` sets the spacing of the lines `--plane` scans (default 1.0). Thickness is measured along the axes, so a sloping wall
reads thicker than it is.

## watch

Rebuilds on every save. A language model's checks are run each time, and the files it reads with `use()` are watched too.
`-e out.stl` (`--export`) also writes the part on each good build.

## validate, info, audit

- `validate FILES...` loads each model and reports errors, without writing anything.
- `info` lists a model's description, parameters and pieces.
- `audit FILES...` builds many models and prints one line for each. `--write-contract` seeds an `expect:` block in a copy of a YAML model's
  text for review; it does not change files.

## debug

Writes a folder of JSON about a model for a tool or an agent to read: each step with its source line, the size of every piece,
the result of its checks, validation warnings and the picture.

```bash
./tiacad debug examples/language/box_with_lid.tiacad --bundle before/
./tiacad debug examples/language/box_with_lid.tiacad --bundle after/ --compare before/
```

`--compare` reports what changed since an earlier folder. `--no-trust-render` leaves the picture out. `-b` is short for
`--bundle`. See [AI_DEBUG_WORKFLOW.md](AI_DEBUG_WORKFLOW.md).

## convert

Rewrites a YAML model in the language, and prints it or writes it with `-o` (`--force` to overwrite). It handles the common
constructs and names the first one it cannot. Compare the two with `scripts/compare_models.py` before trusting the result
([LANGUAGE_MIGRATION.md](../architecture/LANGUAGE_MIGRATION.md)).
