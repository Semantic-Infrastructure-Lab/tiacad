# TiaCAD Command-Line Interface

**Version:** 3.1.2

The TiaCAD CLI provides a professional command-line interface for building, validating, and inspecting TiaCAD YAML files.

---

## Installation

### Option 1: Direct Script (No Installation)

```bash
cd tiacad
./tiacad --help
```

If the checkout has a `.venv`, `./tiacad` re-runs itself under it, so it uses the pinned stack
(Python >= 3.11, cadquery >= 2.8, manifold3d) even when the shell's `python3` is older. Set
`TIACAD_NO_VENV=1` to use whichever interpreter started it. Run tests the same way:
`.venv/bin/python -m pytest tiacad_core`.

### Option 2: Python Module

```bash
python -m tiacad_core --help
```

### Option 3: Install Package (Future)

```bash
pip install tiacad
tiacad --help
```

---

## Commands

### `tiacad build` - Build YAML to STL/3MF/STEP

Build a TiaCAD YAML file and export to STL, 3MF, or STEP format.

**Usage:**
```bash
tiacad build INPUT [OPTIONS]
```

**Arguments:**
- `INPUT` - Input YAML file path

**Options:**
- `-o, --output FILE` - Output file path (default: same name with `.3mf` extension)
- `-p, --part NAME` - Specific part to export (default: last operation result)
- `-s, --stats` - Show build statistics
- `--validate-schema` - Enable JSON schema validation
- `--show-deps {text,dot,both}` - Print the dependency graph summary (nodes, edges, depth); `dot` and `both` also write `INPUT-stem_deps.dot` to the current directory for Graphviz
- `--set NAME=VALUE` - Override a top-level parameter (repeatable; see [Parameter overrides](#parameter-overrides---set))
- `-v, --verbose` - Verbose output with full traceback

**Output Formats:**
- `.stl` - STL mesh format (universal, good for 3D printing)
- `.3mf` - 3MF multi-material format (best for multi-color printing)
- `.step` - STEP BREP format (best for CAM/manufacturing)

**Examples:**

```bash
# Build to 3MF (default)
tiacad build examples/rounded_mounting_plate.yaml

# Build to specific output file
tiacad build examples/rounded_mounting_plate.yaml --output mounting_plate.stl

# Build to 3MF for multi-material printing
tiacad build examples/multi_material_demo.yaml --output demo.3mf

# Build specific part from file
tiacad build examples/week5_assembly.yaml --part platform

# Build with statistics
tiacad build examples/bracket_with_hole.yaml --stats

# Build with schema validation
tiacad build examples/new_design.yaml --validate-schema
```

**Output Example:**
```
ℹ Building examples/simple_box.yaml
✓ Parsed in 0.00s
ℹ Exporting to simple_box.3mf
✓ Exported in 0.00s
✓ Total time: 0.01s
✓ Output: simple_box.3mf

📊 Statistics:
  Parts: 1
  Parameters: 3
  Operations: 0
```

---

### `tiacad validate` - Validate YAML Files

Validate one or more TiaCAD YAML files without building geometry. Fast way to check syntax and structure.

**Usage:**
```bash
tiacad validate FILES...
```

**Arguments:**
- `FILES...` - One or more YAML files (supports glob patterns)

**Examples:**

```bash
# Validate single file
tiacad validate examples/rounded_mounting_plate.yaml

# Validate multiple files
tiacad validate examples/rounded_mounting_plate.yaml examples/bracket_with_hole.yaml

# Validate all examples (glob pattern)
tiacad validate examples/*.yaml

# Validate specific pattern
tiacad validate examples/bolt_*.yaml
```

**Output Example:**
```
Validating 3 file(s)...
✓ examples/simple_box.yaml
✓ examples/mounting_plate_with_bolt_circle.yaml
✗ examples/broken_design.yaml
  └─ Part 'bolt_hol' not found. Did you mean 'bolt_hole'?

Summary:
  ✓ Valid: 2
  ✗ Invalid: 1
```

**Exit Codes:**
- `0` - All files valid
- `1` - One or more files invalid

---

### `tiacad info` - Show File Information

Display information about a TiaCAD YAML file without building it. Shows metadata, parameters, parts, and operations.

**Usage:**
```bash
tiacad info INPUT [OPTIONS]
```

**Arguments:**
- `INPUT` - Input YAML file path

**Options:**
- `-v, --verbose` - Verbose output with full details

**Examples:**

```bash
# Show file info
tiacad info examples/mounting_plate_with_bolt_circle.yaml

# Show detailed info
tiacad info examples/week5_assembly.yaml --verbose
```

**Output Example:**
```
📄 mounting_plate_with_bolt_circle.yaml

Metadata:
  name: Mounting Plate with Bolt Circle Pattern
  description: Demonstrates circular pattern for bolt holes
  version: 1.0
  author: TIA
  created: 2025-10-25

Parameters (7):
  plate_width: 150
  plate_height: 150
  plate_thickness: 8
  bolt_count: 6
  ...

Parts (12):
  • plate (box)
  • bolt_hole (cylinder)
  • center_hole (cylinder)
  ...
  • final_plate (boolean)

Operations (4):
  • bolt_hole_oriented (transform)
  • center_hole_oriented (transform)
  • bolt_circle (pattern)
  • final_plate (boolean)

Statistics:
  Total parts: 12
  Parameters: 7
  Operations: 4
```

---

### `tiacad render` - Write Trust-Check PNG

Write just the trust-render PNG (8-view: iso front/rear, x-ray, top/bottom/front/rear/side)
for a model, without the rest of the debug bundle. Use this when you only need a quick
visual check — `tiacad debug` remains the entry point when you also want the resolved
model, build trace, or validation report alongside the render.

**Usage:**
```bash
tiacad render INPUT [OPTIONS]
```

**Arguments:**
- `INPUT` - Input YAML file path

**Options:**
- `-o, --output PATH` - Output PNG path
- `--section AXIS=VALUE` - Render a capped cutaway at that plane (mm) instead of the 8-view overview
- `--no-markers` - Hide the validation-issue crosshairs (orange = warning, blue = info) on the overview
- `--validate-schema` - Enable JSON schema validation before build
- `-v, --verbose` - Verbose output with traceback on failure

**Default output path** (written next to the input file; pass `-o` to send it elsewhere):
- Overview: `INPUT` stem + `_trust.png`, e.g. `examples/bracket_with_hole.yaml` → `examples/bracket_with_hole_trust.png`
- `--section`: `INPUT` stem + `_section.png`

**Examples:**

```bash
# Write the trust render next to the model
tiacad render examples/bracket_with_hole.yaml

# Write to an explicit path
tiacad render examples/bracket_with_hole.yaml -o /tmp/bracket_check.png

# Cutaway through a wall/slot at y = 79.5 mm (viewed from +Y; cut face drawn in yellow)
tiacad render examples/sticker_drawer/sticker_bin.yaml --section y=79.5
```

**Notes:**
- Uses the same renderer as `tiacad debug`'s `final_trust.png`, so `render` and `debug` will
  always agree on what a given model looks like.
- In the orthographic panels, surfaces farther from the camera are drawn darker (down to 55%
  brightness), so a pocket floor reads apart from the rim around it. Top/Bottom views of an
  open box are no longer a flat colour.
- `--section` is the quickest way to check wall, floor and slot thickness by eye: the yellow cut
  face is the solid material at that plane. It is a visual aid only — assert thicknesses in an
  `expect:` contract (see [MODEL_VALIDATION.md](MODEL_VALIDATION.md)).

---

### `tiacad section` - Probe Thin Features at a Plane or Line

Reports where a part is solid, so wall, floor and slot-skin thicknesses can be verified by
number instead of by eye.

**Usage:**
```bash
tiacad section INPUT --plane AXIS=VALUE [--step MM] [-p PART] [--set NAME=VALUE] [--json]
tiacad section INPUT --line AXIS@A=V,B=V  [-p PART] [--set NAME=VALUE] [--json]
```

- `--plane y=79.5` scans lines every `--step` mm (default 1.0) across the plane, parallel to
  each in-plane axis, and groups the solid interval lengths: thickness, how many lines saw
  it, and where it was first seen.
- `--line x@y=79.5,z=25.4` lists the solid intervals along one X line.
- Exit code 1 when nothing is solid at the plane or line, or on a bad spec.
- Thickness is the *axis-aligned* interval length: exact for walls, floors and skins
  perpendicular to a scan axis, over-reported for oblique walls. For a whole-part minimum
  that follows surface normals, see the Printability section of `validate-geometry`.

```bash
$ tiacad section examples/sticker_drawer/sticker_bin.yaml --plane y=79.5
  Along X (solid interval lengths):
    thickness mm    lines   first seen at (x, y, z)
    0.80               96   (0.40, 79.50, 2.54)     # the slot skins
    74.00               2   (37.00, 79.50, 0.51)    # across the floor
  Along Z (solid interval lengths):
    2.00               72   (1.50, 79.50, 1.00)     # the floor
    50.80               2   (0.50, 79.50, 25.40)    # the side walls
```

---

### `tiacad debug` - Write AI/Debug Bundle

Build a stable debug bundle for AI-assisted inspection and iterative debugging.

**Usage:**
```bash
tiacad debug INPUT [OPTIONS]
```

**Arguments:**
- `INPUT` - Input YAML file path

**Options:**
- `-b, --bundle DIR` - Output directory for bundle artifacts
- `--json` - Print bundle manifest JSON to stdout
- `--validate-schema` - Enable JSON schema validation before build
- `--no-trust-render` - Skip trust-render generation
- `--compare DIR` - Compare against a previous bundle and emit `compare_report.json`
- `-v, --verbose` - Verbose output with traceback on failure

**Default bundle directory:**
- `INPUT` stem + `.tiacad-debug`
- Example: `examples/bracket_with_hole.yaml` → `examples/bracket_with_hole.tiacad-debug/`

**Bundle contents:**
- `manifest.json`
- `resolved_model.json`
- `build_trace.json`
- `part_summaries.json`
- `validation_report.json`
- `trust_render_manifest.json`
- `final_trust.png` when trust rendering succeeds
- `compare_report.json` when `--compare` is used

**Examples:**

```bash
# Write a debug bundle next to the model
tiacad debug examples/bracket_with_hole.yaml

# Write to an explicit directory
tiacad debug examples/bracket_with_hole.yaml --bundle out/debug-bracket

# Print manifest JSON for an agent/tooling wrapper
tiacad debug examples/bracket_with_hole.yaml --json

# Skip trust render if only structured artifacts are needed
tiacad debug examples/bracket_with_hole.yaml --no-trust-render

# Compare the current model against a previous bundle
tiacad debug examples/bracket_with_hole.yaml --compare out/previous-debug
```

**Notes:**
- The command is designed for AI/debug workflows, not normal export.
- Trust render failures do not prevent bundle creation; inspect `trust_render_manifest.json`.
- `part_summaries.json` contains structured geometry facts such as bounds, extents, backend identity, transform summary, and mesh counts.

---

### `tiacad check` - Build and Report Dimensions

Build a file and print dimensions + volume for every part. No output file written.
With `--contract`, also checks the file's embedded `expect:` block (if any)
against the actual built geometry (see
[VALIDATION_STRENGTHENING.md](VALIDATION_STRENGTHENING.md) section 4.1).

**Usage:**
```bash
tiacad check INPUT [-v] [--contract]
```

```bash
# Report all part dimensions without exporting
tiacad check examples/week5_assembly.yaml

# Also check the embedded expect: contract
tiacad check examples/validation/T0_sphere.tiacad --contract
```

---

### `tiacad measure` - Distance, Angle, and Alignment Between References

Build a file and report the distance, angle, and coaxial alignment between
two named spatial references (e.g. `base.face_top`, `bracket.center`,
`part.axis_z`). Angle and alignment are only reported when both references
carry an orientation vector (faces, axes, edges) — a bare point reference
has none, and the command prints a warning and skips those two fields.

Useful as a fast dev-loop check: "does this face actually sit on that face?",
"are these two holes coaxial?", without writing a Python test.

**Usage:**
```bash
tiacad measure INPUT REF1 REF2 [-v] [--json]
```

**Arguments:**
- `INPUT` - Input YAML file
- `REF1`, `REF2` - Reference specs, e.g. `base.face_top`, `bracket.center`

**Examples:**

```bash
# Distance + angle + alignment between two faces
tiacad measure examples/auto_references_box_stack.yaml base.face_top middle.face_bottom

# Machine-readable output for tooling
tiacad measure examples/auto_references_cylinder_assembly.yaml shaft.axis_z top_cap.axis_z --json
```

**Output Example:**
```
base.face_top  <->  middle.face_bottom
  distance:  7.5000
  angle:     180.0000 deg
  aligned:   yes  (parallel=True, lateral_offset=0.0000)
```

**JSON Output:**
```json
{
  "ref1": "shaft.axis_z",
  "ref2": "top_cap.axis_z",
  "distance": 25.0,
  "angle_deg": 0.0,
  "alignment": {
    "aligned": true,
    "angle_deg": 0.0,
    "parallel": true,
    "lateral_offset": 0.0
  }
}
```

---

### `tiacad convert` - Rewrite a YAML Model in the TiaCAD Language

```bash
tiacad convert examples/simple_box.yaml                 # print the language source
tiacad convert model.yaml -o model.tiacad              # write it (--force to overwrite)
env -u PYTHONPATH .venv/bin/python scripts/compare_models.py model.yaml model.tiacad   # accept it
```

Keeps every part and operation name (names that are built-in words get `_piece`, listed in the
file's header). A construct the converter does not handle yet stops it with a message naming it.
Status and coverage: docs/architecture/LANGUAGE_MIGRATION.md.

### `tiacad describe` - A Language Piece in Words

For TiaCAD language files (docs/architecture/TIACAD_LANGUAGE_SPEC.md). Answers as text the spatial
questions a writer would otherwise answer with a render or a throwaway script:

```bash
tiacad describe examples/sticker_drawer/sticker_tray_numbered.tiacad -p body
tiacad describe model.tiacad -p screws --json         # machine-readable
tiacad describe model.tiacad --set number=118         # default piece: the first export
```

Prints the piece's sides (`left right front back bottom top`, front = -Y), size, centre, volume,
solid count and marks. For a piece written as a join (`a - b + c`) it lists each step: what a cutter
removed, where, and which sides of the part it reached; what an addition added. It flags a cutter that
removes nothing, an addition that lies inside the part, and an addition that floats clear of it.
Last, it says whether the piece touches, overlaps or clears each other exported piece (pieces it is
built from, or that are built from it, are left out). A YAML file is refused; use `tiacad info`.

### `tiacad verify` - Evaluate a Model's Contract (CI-Friendly)

Evaluate a model's embedded `expect:` contract and report the result — the
single-purpose, CI-friendly sibling of `check --contract`: no part-by-part
dimension table, just the contract verdict. Exits non-zero on a contract
violation or a missing `expect:` block, so it can gate a build. With `--json`,
also prints a machine-readable result (`ok`, `part_name`, `violations`) to
stdout for tooling to consume.

**Usage:**
```bash
tiacad verify INPUT [-v] [--json]
```

```bash
# Console summary + exit code only
tiacad verify examples/validation/T0_sphere.tiacad

# Machine-readable result for CI/tooling
tiacad verify examples/validation/T0_sphere.tiacad --json
```

---

### `tiacad audit` - Batch Validate Multiple Files

Build each file and report final-part dimensions; flags failures.

**Usage:**
```bash
tiacad audit FILES... [-v] [--write-contract]
```

```bash
# Audit all examples
tiacad audit examples/*.yaml

# Verbose output with tracebacks on failure
tiacad audit examples/*.yaml --verbose

# Print a starting expect: block (final part, volume, bbox, watertight, components) for each file
tiacad audit examples/simple_box.yaml --write-contract
```

`--write-contract` only prints; it never modifies the files. Review the numbers before pasting
them into the model, since they are frozen from the current build. `examples/dag_test_cycle.yaml`
and the `examples/validation/negative/` models fail on purpose, so an audit of `examples/*.yaml` reports
failures for them.

---

### `tiacad validate-geometry` - Check Printability

Validates that geometry is watertight and has no disconnected parts, then prints an
advisory **Printability** section. The advisory checks never change the exit code.

**Usage:**
```bash
tiacad validate-geometry INPUT [-p PART] [-v] [--bed XxYxZ] [--min-wall MM] [--overhang-angle DEG] [--set NAME=VALUE ...]
```

- `--set NAME=VALUE` - override a top-level parameter (repeatable), so a variant can be
  print-checked directly; same rules as `build --set`.
- `--bed XxYxZ` - printer build volume in mm. Reports whether the part fits as modeled, or
  only when rotated (which model axis goes to which bed axis), or not at all.
- `--min-wall MM` - warn when the thinnest sampled wall is below this (default 0.8).
  Thickness is estimated by casting rays inward from 20,000 sampled surface points, so a
  feature thinner than the sampling density can be missed; treat it as an estimate.
- `--overhang-angle DEG` - faces overhanging more than this from vertical count as needing
  support (default 45). The report gives the area and share of the surface, with +Z up as
  modeled; faces resting on the bed are excluded.

```bash
# Validate geometry of a model
tiacad validate-geometry examples/bracket_with_hole.yaml

# Check a specific part
tiacad validate-geometry examples/week5_assembly.yaml --part rotated_gear

# Will it print on a 250x210x200 bed, and is anything too thin?
tiacad validate-geometry examples/sticker_drawer/sticker_bin.yaml --bed 250x210x200

# Print-check a parameter variant (tray layout B) against a 235 mm bed
tiacad validate-geometry examples/sticker_drawer/sticker_tray.yaml --set tray_w=94 --set slot_l=90.6 --bed 235x235x250
```

---

### `tiacad watch` - Watch and Rebuild on Save

Watch a YAML file and incrementally rebuild on each save. Uses the dependency graph to only recompute changed parts.

**Usage:**
```bash
tiacad watch INPUT [--export PATH]
```

**Options:**
- `--export PATH, -e PATH` - Auto-export final part to STL/3MF/STEP after each successful rebuild

**Examples:**
```bash
# Watch and rebuild (no export)
tiacad watch examples/bracket_with_hole.yaml

# Watch and auto-export to STL
tiacad watch examples/bracket_with_hole.yaml --export /tmp/bracket.stl

# Watch and auto-export to 3MF
tiacad watch examples/week5_assembly.yaml --export /tmp/assembly.3mf
```

**Output:**
```
Watching: examples/bracket_with_hole.yaml
[14:32:07]  changed   ✓   112ms  1 rebuilt, 3 cached  → bracket.stl
[14:32:15]  changed   ✓    89ms  2 rebuilt, 2 cached  → bracket.stl
```

---

## Global Options

Available for all commands:

- `--version` - Show TiaCAD version and exit
- `--no-color` - Disable colored output (useful for CI/scripts)
- `-h, --help` - Show help message

**Examples:**

```bash
# Show version
tiacad --version

# Disable colors for CI
tiacad --no-color build examples/rounded_mounting_plate.yaml

# Show help
tiacad --help
tiacad build --help
```

### Parameter overrides (`--set`)

`build`, `check`, `render`, `verify`, `validate-geometry` and `section` accept `--set NAME=VALUE` (repeatable) to build a
variant of one model without editing the YAML:

```bash
tiacad check examples/sticker_drawer/sticker_clip.yaml --set gap=0.4
tiacad build examples/sticker_drawer/sticker_clip.yaml --set gap=0.2 --set leg_t=1.0 -o clip_g02.stl
```

- Values are read as YAML, so `0.4` is a number, `true` a boolean, anything else a string.
- Overrides replace top-level `parameters:` and go through normal resolution, so derived
  parameters (`${2 * wall + gap}`) recompute.
- An unknown name is an error that lists the valid parameters (a typo never silently builds the default).
- Applied overrides are echoed (`Overrides: gap=0.4`).
- With no `-o`, `build` and `render` add the overrides to the default filename
  (`sticker_clip_gap-0.4.3mf`, `sticker_clip_trust_gap-0.4.png`) so a variant cannot overwrite
  the committed default output.
- Unit suffixes work as values (`--set gap=0.016in`, `--set len=9in`); they convert to mm like
  any `parameters:` value (see YAML_REFERENCE "Units").
- `verify` / `check --contract` evaluate the file's `expect:` block. If it uses literal numbers
  (written for the default values) a variant can legitimately fail it, and `verify` prints a
  reminder. If its values are `${...}` expressions over the parameters (see
  `examples/sticker_drawer/sticker_tray.yaml`), the contract follows the variant, so
  `--set tray_w=94 --set slot_l=90.6` (layout B) is checked against the geometry that variant
  should have.

---

## Features

### 🎨 Color Output

The CLI uses color to make output easier to read:
- ✅ **Green** - Success messages
- ❌ **Red** - Error messages
- ⚠️  **Yellow** - Warning messages
- ℹ️  **Blue** - Info messages
- **Bold** - Headers and important text

Colors automatically disable when:
- Output is redirected to a file
- Terminal doesn't support colors
- `--no-color` flag is used

### 📊 Statistics

Use `--stats` with the `build` command to see:
- Total parts in design
- Number of parameters
- Number of operations
- Parse and export times

### ⚡ Performance

The CLI is designed for speed:
- Parse-only validation is fast (~0.01s for simple files)
- Info command doesn't build geometry
- Progress indicators for slow operations

### 🔍 Enhanced Error Messages

Thanks to QW6, errors show exact line and column numbers:

```
Error at line 23, column 16
At: parts → box1 → primitive
Unknown primitive type 'unknown_primitive' for part 'box1'
```

---

## Integration Examples

### CI/CD Pipeline

```bash
#!/bin/bash
# Validate all designs in CI

set -e  # Exit on error

echo "Validating TiaCAD designs..."
tiacad --no-color validate designs/*.yaml

echo "Building production parts..."
tiacad --no-color build designs/production_part.yaml --output dist/part.stl

echo "✓ Build successful"
```

### Makefile Integration

```makefile
# Makefile for TiaCAD project

DESIGNS = $(wildcard designs/*.yaml)
OUTPUTS = $(DESIGNS:designs/%.yaml=output/%.stl)

all: $(OUTPUTS)

output/%.stl: designs/%.yaml
	tiacad build $< --output $@

validate:
	tiacad validate designs/*.yaml

clean:
	rm -f output/*.stl

.PHONY: all validate clean
```

### Build Script

```bash
#!/bin/bash
# Build all variants of a parametric design

DESIGNS=(
  "bracket_small.yaml"
  "bracket_medium.yaml"
  "bracket_large.yaml"
)

for design in "${DESIGNS[@]}"; do
  echo "Building $design..."
  tiacad build "designs/$design" --output "output/${design%.yaml}.stl" --stats
done

echo "All builds complete!"
```

---

## Troubleshooting

### Command Not Found

**Problem:** `bash: tiacad: command not found`

**Solutions:**
1. Use full path: `./tiacad` or `python -m tiacad_core`
2. Add to PATH: `export PATH="$PATH:/path/to/tiacad"`
3. Install package (future): `pip install tiacad`

### Colors Not Working

**Problem:** Colors show as escape codes like `\033[92m`

**Solutions:**
1. Use `--no-color` flag
2. Check terminal supports ANSI colors
3. Update terminal emulator

### Build Fails on Export

**Problem:** `Part 'finished_plate' not found`

**Solutions:**
1. Specify part explicitly: `--part plate_with_holes`
2. Check operations create parts in registry
3. Use `tiacad info` to see available parts

### Validation Shows Warnings

**Problem:** Warnings about unknown materials or patterns

**Solutions:**
1. Check spelling of material names
2. Ensure all referenced parts exist
3. Use `--verbose` for detailed error info

---

## Exit Codes

The CLI uses standard exit codes:

- `0` - Success
- `1` - Error (validation failed, build failed, etc.)
- `130` - Interrupted by user (Ctrl+C)

This makes the CLI easy to use in scripts:

```bash
if tiacad validate design.yaml; then
  echo "Valid!"
  tiacad build design.yaml
else
  echo "Invalid design"
  exit 1
fi
```

---

## Future Enhancements

Planned features for future CLI versions (watch mode and a render command are already
implemented — see above; `render` ships as the fixed 8-view trust check rather than the
single-view `--view`/`--output` form once sketched here):

### QW8: Interactive Wizard
```bash
tiacad wizard
# Interactive prompts to generate YAML
```

### Batch Export
```bash
tiacad export examples/*.yaml --format stl --output-dir dist/
```

---

## Tips & Best Practices

### 1. Validate Before Building

Always validate first to catch errors quickly:
```bash
tiacad validate design.yaml && tiacad build design.yaml
```

### 2. Use Stats for Performance

Use `--stats` to identify slow operations:
```bash
tiacad build complex_assembly.yaml --stats
```

### 3. Script Your Workflow

Create build scripts for repeatable builds:
```bash
#!/bin/bash
tiacad validate *.yaml || exit 1
tiacad build production.yaml --output final.stl
```

### 4. Disable Colors in Scripts

Always use `--no-color` in CI/scripts:
```bash
tiacad --no-color build design.yaml > build.log
```

### 5. Check Info Before Building

Use `info` to understand complex files:
```bash
tiacad info complex_design.yaml
```

---

## Comparison with Old Method

### Before (Direct Python)

```bash
python -m tiacad_core.parser.tiacad_parser examples/rounded_mounting_plate.yaml
# No options, no feedback, no validation
```

### After (Enhanced CLI)

```bash
tiacad build examples/rounded_mounting_plate.yaml --output plate.stl --stats
# Professional interface, options, progress, statistics
```

**Benefits:**
- ✅ Cleaner interface
- ✅ Better error messages
- ✅ Progress indicators
- ✅ Multiple commands (build/validate/info)
- ✅ File validation
- ✅ Statistics and feedback

---

## Contributing

Want to improve the CLI?

**Feature Requests:**
- Open an issue describing the feature
- Tag with `enhancement` and `cli`

**Bug Reports:**
- Include command used
- Include error output
- Include TiaCAD version (`tiacad --version`)

---

**CLI Version:** 3.1.2
**Last Updated:** 2026-07-11
**Author:** TIA
