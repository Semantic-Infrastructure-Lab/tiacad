# YAML engine issues, 2026-07 to 2026-12 (was KNOWN_LIMITATIONS.md)

**Archived 2026-12-23.** Kept because code comments and tests cite its entries by number. Current limits are in
[KNOWN_LIMITATIONS.md](../../KNOWN_LIMITATIONS.md).

This document honestly describes what TiaCAD **cannot do**, with practical workarounds.

---

## What TiaCAD CAN Do (For Context)

Before limitations, here's what works great:

✅ **Solid Math Foundations:**
- Full spatial references (position + orientation + tangent)
- Frame-based transformations (local coordinate systems)
- Auto-generated part references (box.face_top, cylinder.axis_z)
- Proper rotation math (Rodrigues formula, explicit origins)

✅ **Complete Primitives & Operations:**
- All primitives (box, cylinder, sphere, cone, polygon, torus, text)
- Boolean ops (union, difference, intersection)
- Patterns (linear, polar, grid)
- Finishing (fillet, chamfer)
- Sketch ops (extrude, revolve, sweep, loft)
- Advanced ops (hull, gusset, text)

✅ **Component System:**
- Local file imports (`./bracket.yaml`)
- Bundled stdlib (`tiacad://std/hardware/m3_screw`)
- GitHub imports (`github:user/repo/path.yaml`, cached to `~/.tiacad/cache/github/`)
- Hardware stdlib: m3/m4/m5/m6 screws, m3/m4/m5/m6 nuts, m3 washer, m3 standoff, mounting bracket

✅ **Dependency Graph + Watch Mode:**
- Incremental rebuild — only recomputes parts that changed
- `tiacad watch model.yaml` — auto-rebuild on file save
- `tiacad watch model.yaml --export /tmp/model.stl` — auto-export on each rebuild
- Cycle detection at build time

✅ **Project Quality:**
- Broad automated coverage across parser, correctness, DAG, and visualization workflows
  (see `TEST_STATUS.json` in the repo root for current pass/fail/coverage counts)
- 3MF export with color/metadata
- Schema validation

---

## Current Limitations

### 1. Constraint Solver — flush/offset/coaxial/tangent shipped

**What Works (as of 2026-07-19):**
```yaml
constraints:
  - type: flush
    faces: [bracket.face_bottom, base.face_top]   # [reference, moving]
  - type: offset
    faces: [surface.face_top, mount.face_bottom]
    distance: 5mm
  - type: coaxial
    edges:
      - {type: edge, part: bearing, selector: "%CIRCLE and >Z"}
      - {type: edge, part: shaft, selector: "%CIRCLE and >Z"}
  - type: tangent
    face: rail.face_top
    edge: {type: edge, part: roller, selector: "%CIRCLE and <X"}
```
`flush`/`offset`/`coaxial` wrap CadQuery's own `Assembly.constrain()`/`.solve()`; solves once
per build and compiles to ordinary `transform` operations (rigid propagation, not a
live/bidirectional solve). `tangent` (TCAD-1) mates a cylindrical part flush against a
reference plane without their surfaces intersecting — e.g. a roller resting on a rail — by
measuring the cylinder's radius directly off its geometry (`Edge.radius()`) and translating
along the reference normal until the axis sits exactly one radius from the plane. It
deliberately does NOT go through CadQuery's solver: the only fitting constraint kind
(`PointInPlane`) leaves 5 of 6 rigid-body freedoms open, so `.solve()` can rotate the part
into an arbitrary orientation rather than just sliding it — verified empirically. Like
`offset`, it requires the moving part's cylinder axis to already be parallel to the
reference plane (e.g. via a prior `rotate` transform) — no auto-alignment. Scope is
cylinder-face-vs-plane only, not cylinder-cylinder tangency. See
`tiacad_core/parser/constraint_builder.py` and ROADMAP.md "Constraint Solver".

**Fixed 2026-07-19 (`TCAD-CON-4`):** constraint contradiction validation. `ConstraintBuilder`
now catches, before calling `.solve()`, the same moving face mated `flush`/`offset` against
two reference planes that don't actually coincide — previously this reached CadQuery's
solver and either failed to converge with an opaque error or landed on an arbitrary
compromise. Scoped to `flush`/`offset` (both compile to the same `Plane` constraint kind);
`coaxial`'s edge/axis consistency is a different question, not covered.

**Fixed 2026-07-19 (found investigating `TCAD-CON-5`):** `tiacad watch` silently dropped
`constraints:` entirely. `IncrementalBuilder.build()` only rebuilds `parts:`/`operations:` —
it has no `constraints_spec` parameter — and `watcher.py::_rebuild` called it directly
without ever invoking `ConstraintBuilder`, unlike the normal (non-watch) parse pipeline.
Concretely: a model with a `constraints:` block built correctly via `TiaCADParser.parse_file`
but exported every constrained part at its raw, pre-constraint position under
`tiacad watch` — verified live (`base`/`top` flush-mated to `z=7.5` via the normal pipeline,
`z=0` under watch, before the fix). Fixed by re-solving all constraints against the
just-rebuilt registry as an explicit, non-incremental step in `_rebuild` after the
incremental parts/operations build. See `tiacad_core/tests/test_dag/test_watcher.py::
TestFileWatcherIntegration::test_rebuild_applies_constraints`.

**Fixed 2026-07-19 (`TCAD-CON-5`):** ModelGraph/DAG integration for constraints. Constraints
are now real graph nodes (`NodeType.CONSTRAINT`, `constraint:<index>`) with dependency edges
to every part they reference (`graph_builder.py`'s `_add_constraint_nodes`/
`_extract_constraint_dependencies`), so `IncrementalBuilder`'s existing invalidation
machinery marks a constraint dirty exactly when a part it mates changes (or its own spec
does). `watcher.py::_rebuild` uses this (`IncrementalResult.constraints_dirty`) to skip
re-solving entirely when nothing constraint-relevant changed — the common case while
iterating on an unrelated part. This is deliberately coarse, not per-constraint: solving
itself is still all constraints together in one joint `Assembly.solve()` call (constraints
can share a part and are cross-checked for contradictions as a batch — see
`constraint_builder.py`'s module docstring), so the incrementality is "solve vs. don't",
not "solve only the changed ones". A real subtlety this fix had to account for: `BuildCache`
stores *pre*-constraint geometry (parts/operations are cached right after they're built, before
constraints run), so skipping the solve is only safe because `_rebuild` now also re-`put()`s
the constraint-baked geometry for every touched part back into the cache immediately after
solving — otherwise the next clean rebuild would restore stale, unconstrained geometry from
cache the moment `constraints_dirty` went `False`. See
`tiacad_core/tests/test_dag/test_watcher.py::TestFileWatcherIntegration::
test_second_rebuild_skips_unaffected_constraint_solve` (verified non-vacuous: fails if the
skip is forced to always-solve) and `tiacad_core/tests/test_dag/test_graph_builder.py`'s
`test_constraint_*` tests.

**Fixed 2026-07-19 (`TCAD-CON-10`):** `flush`/`offset` arbitrary in-plane rotation. Root
cause: CadQuery's `Plane` constraint kind (Axis + Point) leaves rotation-about-the-aligned-
normal exactly unconstrained for axis-aligned/centered parts — a true flat direction in the
solve objective, not merely loosely constrained. IPOPT's fixed nonzero rotation seed
(`ConstraintSolver.__init__`'s `opti.set_initial(R, (1e-2, 1e-2, 1e-2))`) then decided that
free angle from numerical conditioning rather than geometry — confirmed by forcing a zero
seed via a monkeypatch, which collapsed the spurious rotation to exactly 0° for every size
in a repro sweep (10 through 24, including a 20 vs. 20.0001 comparison ruling out simple
floating-point chaos). Fixed in `ConstraintBuilder._flush_swing_location`
(`constraint_builder.py`): for a moving part touched by exactly one solved constraint in the
batch, its post-solve `Location` is now computed directly from geometry — the shortest-arc
rotation aligning the moving face's normal with the reference's opposed normal (zero
rotation-about-normal by construction) plus the translation bringing the two face centroids
into coincidence — instead of trusting CadQuery/IPOPT's solved rotation. A moving part
touched by more than one constraint in the same batch (chained references, e.g. offset off
an already-flushed part) still goes through CadQuery's joint solve for coupling correctness,
but the shortcut correctly reads such a reference's own *solved* pose (not its pre-solve
registry state) when computing the target plane. Regression test:
`test_constraint_builder.py::TestOffsetConstraint::test_offset_does_not_introduce_arbitrary_rotation`
(the exact 20x20x2/4x4x4 ratio that previously rotated ~50°).

**Rejected 2026-07-19, partially fixed 2026-07-20 (`TCAD-CON-11`):** a part positioned via
two *different* faces by flush/offset constraints in the same batch (e.g. sandwiched between
two independently-fixed reference parts — one mating its bottom face, another its top face)
originally raised `ConstraintBuilderError` naming the part and both faces unconditionally,
instead of silently baking a potentially-arbitrary rotation. This was the exact residual gap
TCAD-CON-10 left untested: reproduced live (a 4x4x4 "mount" offset off a 20x20x2 "surface"
below and flush against a 4x4x2 "cap" above swung up to ~44° depending on unrelated part
sizes — same flat-direction IPOPT bug as TCAD-CON-10, just on the joint-solve path the
geometric shortcut didn't cover).

The common case — exactly two *mutually opposite* faces (e.g. bottom and top) — is now
solved directly instead of rejected: `_multi_face_swing_location` (`constraint_builder.py`)
uses the same single-rotation shortcut as `_flush_swing_location` (TCAD-CON-10), since two
exactly-opposite moving faces mean satisfying the first constraint's normal alignment
automatically satisfies the second's, *if* the two reference planes are themselves mutually
opposite — checked explicitly and raised as a contradiction if not, along with a
position-consistency check (the two references' planes must be exactly the right distance
apart for the part's own geometry plus both declared offsets) since two independently-fixed
references have no way to know about each other. A second subtlety: CadQuery's `solve()`
only locks the very first-added body in a component, so a second, independent reference part
(e.g. "ceiling" when "floor" got the real lock) can't be trusted to bake to its solved
Location the normal way — `_compute_shortcut_locations` pins both of a multi-face part's
references to their true pre-solve pose explicitly instead. The *same* face mated
flush/offset against two coincident reference planes is unaffected — that's a legitimate
redundant double-mate (see `test_same_reference_plane_from_different_parts_does_not_conflict`),
not a second independent constraint, so it doesn't reopen the ambiguity. See
`_check_multi_moving_flush_offset`/`_mov_faces_are_opposite`/`_multi_face_swing_location` in
`constraint_builder.py` and
`test_constraint_builder.py::TestOffsetConstraint::test_sandwiched_between_two_fixed_references_solves`
/ `test_sandwiched_between_inconsistent_references_raises`.

**Still rejected:** 3+ distinct faces, or 2 faces that aren't mutually opposite (e.g.
adjacent faces of an L-shaped mount against two perpendicular walls) — general coupled
multi-axis rotation fitting for those has no reproduced use case and isn't built. See
`test_moving_part_via_two_non_opposite_faces_still_raises` and `tt show TCAD-CON-11`.

**Fixed 2026-07-20 (`TCAD-CON-12`):** multiple *independent* constraint groups in the
same `constraints:` block used to silently corrupt each other's geometry. Root cause:
`apply_constraints` built one shared `cq.Assembly()` across every constraint entry in the
document and called a single joint `assembly.solve()` (the same joint-solve design
`TCAD-CON-5` above describes) — but CadQuery's solver locks only the very first-referenced
part globally as its fixed anchor, not one anchor per disjoint constraint component. Every
subsequent group's "reference" part was therefore left as a free body in IPOPT's shared
optimization and got nudged to help minimize the aggregate residual, even though nothing
in that group's own constraint should move it. Reproduced live: two unrelated `flush` pairs
(`a1`/`a2` flush-mated, `b1`/`b2` flush-mated, no parts shared between the pairs) — `a1`/`a2`
(first-referenced) solved correctly, but `b1`/`b2`'s *declared dimensions* came out
non-round and inflated (e.g. a 20x20x5 box reported as 21.0x21.0x6.6 afterward) even though
neither was the "moving" part conceptually. This was worse than the `TCAD-CON-11` case above:
that one is caught and rejected before `.solve()` runs; this one ran, "succeeded", and
returned quietly-wrong geometry with no validation signal. Confirmed the existing
single-constraint-per-file corpus (`examples/validation/T4_constraint_*.tiacad`) was
unaffected — this only triggered with 2+ constraint entries whose part sets don't overlap,
which is why the demo files added for `TCAD-UX-9` (`examples/constraints_flush.yaml` etc.)
shipped split one-constraint-per-file rather than combined into one assembly (that
restriction is now lifted). Fixed via per-connected-component partitioning in
`apply_constraints`/`_solve_and_bake_component` (`constraint_builder.py`): constraints are
grouped by shared part names (union-find, `_partition_into_components`), and each component
is built and solved in its own `cq.Assembly()`/`.solve()` call, so every component gets a
real fixed anchor. Regression test:
`test_constraint_builder.py::TestConstraintPipelineIntegration::test_independent_constraint_groups_do_not_corrupt_each_other`.
See `tt show TCAD-CON-12`.

**Still missing:**
- Per-constraint partitioning — skipping only the specific constraints affected by a change,
  not the whole batch. Would require splitting constraints into connected components by
  shared part and solving only dirty components; not attempted, since it touches the
  joint-solve/contradiction-detection logic (`TCAD-CON-4`) for a benefit no one has reported
  needing (no perf complaint). See `tt show TCAD-CON-5`.
- Cylinder-to-cylinder tangency, and tangent auto-alignment (forcing the axis parallel to
  the plane instead of requiring it pre-rotated) — no documented use case yet; would need
  hand-rolled solver geometry CadQuery doesn't provide out of the box
- Angular/relative-orientation constraints (`parallel`, `perpendicular`, `angle`,
  `symmetric`) — named and reserved (`TCAD-CON-9`, 2026-07-19) so requesting one errors as
  "reserved for a future revision" rather than "unknown type", but none are implemented
- A part positioned via two *mutually opposite* faces by flush/offset in the same batch now
  solves directly (`TCAD-CON-11`, above); 3+ faces, or 2 faces that aren't mutually opposite,
  are still rejected with a clear error rather than mishandled — general coupled multi-axis
  rotation fitting for those has no reproduced use case. `coaxial` in either shape is
  untested either way (not covered by `_check_multi_moving_flush_offset`, which is scoped to
  flush/offset only, matching `_check_plane_conflicts`'s existing scope).

**Workaround (for anything constraints don't cover yet):**
```yaml
# Use spatial references for relative positioning
parts:
  bracket:
    primitive: box
    size: [50, 50, 10]

operations:
  position_bracket:
    type: transform
    input: bracket
    transforms:
      # Manual positioning to align with base
      - translate:
          to: base.face_top  # Use auto-generated reference
          offset: [0, 0, 5]  # Manual offset for clearance
```

**Best Practice:**
- Define logical anchor points in `references:` section
- Use descriptive names (`motor_mount_point` not `point_1`)
- Comment the intent ("5mm clearance for wiring")
- Test assembly fit with multiple parameter values

---

### 2. Limited Export Formats

**What Works:**
- ✅ STL (widely supported)
- ✅ 3MF (with color and metadata)
- ✅ STEP (via CadQuery, basic)

**What's Missing:**
- ❌ DXF (2D laser cutting profiles)
- ❌ IGES (older CAD interchange)
- ❌ G-code (CNC toolpaths)
- ❌ SVG (2D projections)

**Impact:**
- Limited CAM integration
- No direct laser cutting export
- Manual conversion needed for some workflows
- STL/STEP export is still tied to CadQuery-compatible parts

**Workaround:**
- Export STEP → import to FreeCAD → export to other formats
- Use external tools for CAM (Fusion360, FreeCAD Path)
- Prefer 3MF when the model may come from non-CadQuery-backed geometry with tessellation support

**Future:** Community-driven — add if there's demand

---

### 3. CadQuery Coupling (Internal Issue)

**What It Means:**
- TiaCAD uses CadQuery as its geometry kernel
- The backend boundary is stronger than it was, but the system is still CadQuery-first
- Cannot easily swap to FreeCAD, build123d, or other kernels

**Impact:**
- Tied to CadQuery's capabilities and limitations
- Testing slower than with pure mock backend
- Cannot leverage alternative CAD kernels
- Some runtime surfaces are split:
  - 3MF export and visualization can use backend tessellation
  - STL/STEP export and many advanced operations still require CadQuery-compatible geometry

**For Users:** This doesn't affect YAML usage — you won't notice it

**For Contributors:**
- New code should use `GeometryBackend` abstraction
- Gradual refactoring during feature work
- CadQuery-only paths should be explicit in code and docs rather than implicit
- No plan to support multiple backends (maintenance burden)

**Decision:** Stay with CadQuery — it works well, no strong reason to change

---

### 4. Fixed — GitHub Import Branch Override

**Fixed 2026-07-11.** A trailing `@branch` suffix now selects the branch
(default `main`); branch names may contain slashes:
```yaml
imports:
  - path: github:user/repo/path.yaml         # main branch
  - path: github:user/repo/path.yaml@develop # branch override
  - path: github:user/repo/path.yaml@feature/x
```
Fetches from `raw.githubusercontent.com/{user}/{repo}/{branch}/{path}` and
caches under `~/.tiacad/cache/github/{user}/{repo}/{branch}/{path}`.
See `tiacad_core/parser/component_importer.py::_fetch_github`.

---

### 5. Assembly Parts Not Auto-Positioned

**What It Means:**
- When using component imports in an assembly, parts float at their default origin
- No spatial placement without an explicit `transform` or `constraints:` entry in the
  parent YAML

**Impact:**
- Visual demos may show parts interpenetrating or floating in space
- Functional geometry (volume, dimensions) is correct; visual assembly is not

**Workaround — declarative (preferred since the constraint solver shipped, see #1):**
```yaml
constraints:
  - type: flush
    faces: [bracket.face_bottom, screw.face_top]
```

**Workaround — manual transform (for anything constraints don't cover yet, e.g. no
matching planar/cylindrical reference):**
```yaml
operations:
  place_screw:
    type: transform
    input: screw
    transforms:
      - translate: {to: bracket.hole_1}
```

**Status:** The constraint solver (flush/offset/coaxial/tangent, shipped 2026-07-19 —
see #1) replaces most of what this item originally called out, but it is still opt-in
per part: you write a `constraints:` entry (or a manual `transform`) for each part that
needs placing. There is no default/automatic layout for component imports with zero
specification, and none is planned — no concrete use case has motivated it, and it would
be ambiguous for TiaCAD to guess intended placement without some anchor from the user.

---

### 6. Fixed — `awesome_guitar_hanger.yaml` mounting holes now pierce the plate

**What it was:** The four screw-hole `difference` cuts subtracted from empty air — the
mounting plate shipped with **no holes**. The shafts floated above the plate
(`Z[16.5, 33.5]` vs plate `Z[-7.5, 7.5]`); the countersinks projected past the front
edge (`Y[65, 75]`).

**Root cause:** Axis-mapping mental-model error. The `box` primitive maps `height`→Z
and `depth`→Y, so the parameter named `plate_height` (90) is the plate's **Y** extent
while `plate_thickness` (15) is the **Z** thickness. The screw references put the
vertical positioning value in the Z offset (assuming Z is the tall axis), so the holes
landed off the plate.

**Fix applied:** shaft offsets swap the Y/Z components (verified: volume drops by
exactly two through-holes, `589 mm³ = 2 × π·2.5²·15`). Countersinks retarget from
`face_front` to `face_top` with the vertical value in the face-tangent offset that
maps to world Y — verified numerically (`get_bounds()`) that both countersinks now sit
centered on the shafts' X/Y and straddle the plate's top surface (`Z[4, 8]` vs top face
at `Z=7.5`).

**Why it matters beyond one example:** 1,599 passing tests never caught it — the
`TestGuitarHanger*` contracts check volume *ranges*, not hole presence. The systemic gap
(no assertion that a `difference` actually removes volume) is now closed by
`BooleanEffectRule` — see
[docs/developer/VALIDATION_CASE_STUDY_MOUNTING_HOLES.md](../../docs/developer/VALIDATION_CASE_STUDY_MOUNTING_HOLES.md)
and [MODEL_VALIDATION.md](../../docs/developer/MODEL_VALIDATION.md#best-next-improvements). The
new rule caught a second, independent instance of this exact bug class in
`guitar_hanger_named_points.yaml` the same session it shipped (also fixed).

---

### 7. Fixed — `polygon` primitive's `circumscribed` flag was inverted (all stdlib hex nuts oversized)

**What it was:** `_build_polygon`'s own docstring says `circumscribed: true` (the
default) means "diameter is outer [tip-to-tip] circle." It passed that flag straight
through to `cq.Workplane.polygon(circumscribed=...)` — but CadQuery's flag means the
opposite: `circumscribed=True` makes the *given* diameter the polygon's **inscribed**
(across-flats) circle, with vertices landing *outside* it at `radius/cos(π/N)`.
Result: every part built with `primitive: polygon` came out ~15.5% oversized across
flats (for a hexagon) relative to what its own `diameter` parameter and docstring said.

**Caught by:** building the Tier-0 ladder-corpus `T0_polygon` model
(`examples/validation/T0_polygon.tiacad`) and cross-checking its bbox against the
closed-form regular-hexagon formula — the measured across-corners extent (23.09mm for
`diameter: 20`) didn't match a tip-to-tip diameter of 20mm at all.

**Real-world impact:** all four stdlib hex nuts (`m3_nut.yaml`…`m6_nut.yaml`) — the only
users of the `polygon` primitive — were built with across-flats 6.35/8.08/9.24/11.55mm
instead of the intended ISO 4032 5.5/7.0/8.0/10.0mm. A printed M3 nut from stdlib would
not fit an M3 wrench.

**Fix applied:** invert the flag when calling into CadQuery
(`tiacad_core/parser/parts_builder.py::_build_polygon`), so TiaCAD's own documented
contract holds. Verified all four nuts now build at their ISO across-flats dimensions;
added `test_hex_body_across_flats_matches_iso4032` regression tests to
`test_example_contracts.py` (none of the pre-existing nut tests asserted AF at all).

---

### 8. Fixed — curved geometry (spheres, fillets): mesh-based `watertight` check was a false negative

**What it was:** the `expect: watertight` contract check exported the built solid to
STL (CadQuery default tessellation: `tolerance=0.001`, `angularTolerance=0.1`) and
asked `trimesh` whether the resulting mesh was watertight. This was **always False**
for any solid with curved surfaces sharing a seam or fillet blend:
- The `sphere` primitive — reproduced at radii 1/5/10/18/25mm and at STL tolerances
  down to 1e-4 — because OCCT's sphere tessellation leaves the two pole-seam vertices
  unwelded, producing 3 disconnected mesh islands (`trimesh.split(only_watertight=False)`).
- A box with all 12 edges filleted (`T1_fillet.tiacad`) — 9 disconnected mesh islands,
  presumably one per rounded-corner region not welding to its neighbors.

**Why it was a false negative, not a real defect:** `count_solids` (the exact
BREP-level solid count, not mesh-derived) reports 1 for both cases, and `get_volume`
(also BREP-exact) matches the respective closed-form formula (`4/3·π·r³` for the
sphere; the Minkowski-sum-with-a-ball rounded-box formula for the fillet) to full
kernel precision — the geometry itself was a single valid closed solid in both cases.
Only the STL round-trip used for the mesh watertight check was affected.

**Fix applied (2026-07-18):** `get_manifold_stats` (`tiacad_core/testing/contracts.py`)
now checks watertightness at the BREP level — `Shape.isValid()` per solid (CadQuery's
wrapper over OCCT's `BRepCheck_Analyzer`) — instead of an STL/trimesh round-trip. This
sees through tessellation-only seam/blend artifacts while still catching genuine
topological defects (verified with a solid deliberately built from an open, 5-of-6-face
shell — reports `watertight: False` as expected). `mesh_islands` is retained in the
returned stats for diagnostics only; it no longer drives the `watertight` contract
check. `examples/validation/T0_sphere.tiacad` and `T1_fillet.tiacad` both now assert
`expect: watertight: true`. 2 new tests in
`test_embedded_contracts.py::TestWatertightBrepCheck`.

---

### 9. Fixed — part-level `translate:`/`rotate:` were dead schema syntax

**What it was:** the schema documents `translate:` (and, less formally, `rotate:`)
as valid keys directly on a `parts:` entry — the "auto-generated anchors" feature
demonstrated by `anchors_demo.yaml` and the `auto_references_*.yaml` examples, e.g.
`left_pillar: {translate: {to: platform.face_top, offset: [-30, 0, 0]}}`.
`parts_builder.py::build_part` never read either key — confirmed by inspecting the
raw CadQuery `BoundingBox()` of the built geometry, not just a wrapper measurement.
Every part positioned this way silently built at its untranslated local origin.

**Caught by:** building the Tier-1 ladder-corpus union model
(`examples/validation/T1_union_overlap.tiacad`) — a `box_b` positioned via inline
`translate:` produced the *same* volume as `box_a` alone (8000mm³, not the expected
12000mm³ for two overlapping cubes), because the two boxes were secretly coincident.

**Real-world impact:** 27 usages across 12 example files, including files whose sole
purpose is demonstrating this feature (`anchors_demo.yaml`,
`auto_references_with_offsets/rotation/box_stack/cylinder_assembly.yaml`). E.g.
`anchors_demo.yaml`'s `left_pillar`/`right_pillar` were meant to sit at opposite
edges of a platform; they actually both sat exactly at world origin, fully
overlapping. `pcb_standoff_assembly.yaml` (one of the two examples seeded with an
`expect:` contract in the prior session) had its `pcb` part silently stuck at Z=0
instead of its intended height. None of the existing per-example dimensional
contracts caught any of this — they only ever asserted a part's own local
width/height/depth/volume, never its absolute position relative to siblings
(exactly the class of gap Tier 4 relational contracts exist to close).

**Fix applied:** `OperationsBuilder.apply_inline_part_transforms()` (new method,
`tiacad_core/parser/operations_builder.py`) reuses the exact same
`TransformTracker` + `_apply_translate`/`_apply_rotate` + `spatial_resolver`
machinery that already powers `operations: type: transform`, applied once per part
right after `PartsBuilder.build_parts()` and the document's `SpatialResolver` both
exist (so any part may anchor to any sibling's auto-generated references) and
before `operations:` runs (`parser/parse_pipeline.py`). `PartRegistry.replace()`
(new) swaps each part's geometry in place under its own name. Supports both schema
forms: a single spec (vector / `{to: ...}` / named-point string) and the "sequence
of translation vectors" form. Dedicated regression coverage:
`tiacad_core/tests/test_parser/test_inline_part_transforms.py`.
`TestV3BracketMount.test_bounding_box` (`v3_bracket_mount.yaml`) had asserted the
bug-compatible bbox (`height: 100.0`); corrected to the geometrically-derived true
value (`140.0` — base plate ∪ bracket, whose center now correctly lands on
`base_plate.face_back`). Full non-visual suite (1732 tests at the time of this
fix — current count is higher, see ROADMAP.md) and visual regression
(67 tests) both green after the fix; no visual golden PNGs cover the 12 affected
files.

---

### 10. Fixed — `lego_brick_2x1`/`lego_brick_3x1` cavity floor was 1.5mm, not the declared 1.0mm

**What it was:** `cavity_positioned`'s translate used `[wall_thickness, wall_thickness,
bottom_thickness]` for `[X, Y, Z]`. `brick_cavity` is built with `width` = length-inset
(maps to X), `height` = width-inset (maps to Z), `depth` = height-inset (maps to Y) — box
maps `width->X, depth->Y, height->Z` (`tiacad_core/geometry/base.py`). So this cavity's own
"depth" param (`brick_height - bottom_thickness`, the *vertical* cavity dimension) lands on
Y, and its "height" param (`brick_width - 2*wall_thickness`, the *lateral* inset) lands on
Z — but the translate offset wall_thickness/wall_thickness/bottom_thickness assumed the
opposite (X/Y both lateral insets via wall_thickness, Z vertical via bottom_thickness). The
Y and Z offsets were effectively swapped relative to what those axes actually needed.

**Caught by:** hand-deriving the closed-form inclusion-exclusion volume oracle for
`examples/validation/T3_lego_2x1.tiacad` — the naive formula (`brick_vol - cavity_vol +
studs`) didn't match the measured build until `cavity_positioned`'s actual bounds were
inspected directly: `Y:[1.5, 10.1]` against a brick body whose Y extent is only `[0, 9.6]`
— the cavity undershot the intended floor offset by 0.5mm at the bottom and overshot the
top face by 0.5mm (silently clipped there, since no material exists past the body's own
extent).

**Real-world impact:** every brick printed from these two examples had a 1.5mm floor
instead of the `bottom_thickness: 1.0` parameter's declared value — a genuine dimensional
defect (not a connectivity/printability one; both files were already `components: 1` /
watertight before and after). Volume was off by ~15-27mm³ (2x1: 906.707→891.306mm³; 3x1:
1309.96→1283.109mm³), each within the pre-existing `test_example_contracts.py` tolerance
(`abs=50`/`abs=100`), so no test caught it before this session's Tier 3 work demanded an
exact oracle instead of a wide-tolerance sanity range.

**Fix applied:** swap the translate's Y/Z components to `[wall_thickness, bottom_thickness,
wall_thickness]` in both `examples/lego_brick_2x1.yaml` and `examples/lego_brick_3x1.yaml`.
Both files' `expect: volume:` were updated to the corrected, verified value.
`examples/validation/T3_lego_2x1.tiacad` reproduces the fixed geometry from the start with
a full inclusion-exclusion derivation in its header comment and a hard `components: 1` /
`watertight: true` gate — the exact "measures fine but is secretly disconnected" bug class
this model is named for in `docs/developer/VALIDATION_STRENGTHENING.md` section 3 Tier 3
(confirmed this specific defect was dimensional, not connectivity, but Tier 3's manifold
gate is what forced the exact-oracle derivation that caught it).

---

### 11. Fixed — screw/bolt heads floated disconnected from their own shafts

**What it was, two distinct bugs caught by the Tier 4 assembly relational corpus
(`docs/developer/VALIDATION_STRENGTHENING.md` section 3):**

1. **Component-internal axial gap.** Every fastener component
   (`m3_screw`/`m4_screw`/`m5_screw`/`m6_bolt`, both the `examples/components/`
   copies and their `tiacad_core/stdlib/hardware/` counterparts — 8 files total,
   identical bug in each) builds `shaft` and `head` as separate cylinders, then
   positions the head with `operations: position_head: transforms: [translate:
   [0, 0, '${length}']]`. Since `shaft` is a default-centered cylinder (spans
   `[-length/2, +length/2]`), translating `head` to `Z=length` (the shaft's
   *full* length, not its top) leaves the head floating `length/2 -
   head_height/2` above the shaft's actual tip instead of sitting flush on it.
   Confirmed by direct `get_bounds()` measurement before the fix: m3 (length=8,
   head_height=3) had shaft top at `Z=4.0` and head bottom at `Z=6.5` — a
   2.5mm gap, not contact.
2. **Assembly-level disconnect**, found while extending
   `examples/hardware_assembly_demo.yaml` with a Tier 4 `expect: relations:`
   contract. Its `m3_pos`/`m4_pos`/`m5_pos`/`m6_pos` operations translate only
   each screw's `shaft` sub-part to the fastener's final position on the plate
   — the `head`/`position_head` sub-part was never transformed at all, so it
   stayed stranded at the imported component's local origin (near world
   origin) regardless of where the shaft ended up. A `flush:`/`coaxial:`
   relation between the two (once bug #1 was fixed) still failed — the head
   and shaft were nowhere near each other in the final assembly.

**Caught by:** hand-deriving the Tier 4 `flush:` relation for
`examples/validation/T4_bolted_bracket.tiacad` (a from-scratch model, not
derived from the buggy components) surfaced the correct pattern — `translate:
{to: X.face_top, offset: [0,0,own_half_height]}` — which made the existing
components' `translate: [0,0,length]` pattern look wrong by comparison;
confirmed by direct measurement of the imported components' actual built
geometry.

**Real-world impact:** every screw/bolt built through these components (in any
example, not just `hardware_assembly_demo.yaml`) has a head that visually
floats above its shaft with a gap, and in `hardware_assembly_demo.yaml`
specifically the head never appeared anywhere near its assembled shaft at all.
Neither defect affected volume/bbox of any individual sub-part (the bug is
purely positional), so no dimension-only contract or test caught it —
exactly the class of gap Tier 4 relational contracts exist to close.

**Fix applied:** (1) changed `position_head`'s translate to `[0, 0,
'${length / 2 + head_height / 2}']` in all 8 fastener component files, so the
head's bottom face lands exactly on the shaft's top face. (2) added
`m{3,4,5,6}_head_pos` operations to `hardware_assembly_demo.yaml`, each
translating its screw's `position_head` sub-part by the *same* offset already
used for that screw's `_pos` shaft operation, so the head now travels with
its shaft into the final assembly position. `hardware_assembly_demo.yaml`'s
`expect: relations:` now asserts `coaxial`/`flush` between each
`m{3,4,5,6}_pos` (shaft) and `m{3,4,5,6}_head_pos` (head) with zero gap — this
would have failed before either fix and passes after both. Part count in that
file rose from 25 to 29 (`test_example_contracts.py::TestHardwareAssemblyDemo`
updated accordingly); no other example references the affected `.head`/
`position_head` sub-parts as an input, so the blast radius is contained to
these two files' geometry.

**Known resolver limitation surfaced in the process — fixed 2026-07-11:**
relation endpoints in `expect: relations:` used to require flat (non-dotted)
part/operation names. `SpatialResolver._resolve_name`
(`tiacad_core/spatial_resolver.py`) split a dotted reference on the *first*
dot to get `part.ref` — so a namespaced import part like `m3.shaft` (itself
containing a dot from the `as: m3` namespace) couldn't be combined with a
`.face_top`/`.axis_z` suffix: `"m3.shaft.face_top"` resolved as part `m3`
(not found), ref `shaft.face_top`, and failed. Workaround used at the time:
give the part a flat top-level name via an `operations: type: transform`
(even a same-position no-op) and reference that instead — every Tier 4
relation in `hardware_assembly_demo.yaml` uses `m3_pos`/`m3_head_pos`-style
flat names for exactly this reason; those still work unchanged and were left
as-is (no need to churn a working example). **Fix:** `SpatialResolver` gained
`_split_part_ref`, which tries split points from the last dot backward and
picks the longest prefix that's an actual registered part name, falling back
to the old first-dot split (for its "part not found" error message) only
when no prefix matches. `"m3.shaft.face_top"` now resolves to part
`m3.shaft`, ref `face_top` directly — the flat-name workaround is no longer
required for new models. Covered by
`tiacad_core/tests/test_spatial_resolver.py::TestNamespacedPartLocalReferences`.

---

### 12. Fixed — two silent/opaque-failure gaps found while building the Tier 5 negative-input corpus

**What they were, found while building `examples/validation/negative/` (`docs/developer/VALIDATION_STRENGTHENING.md` section 3, Tier 5) and verifying — by actually running each broken file, not just reading code — that the parser fails loudly and specifically on bad input:**

1. **Message-less error on a negative/zero primitive dimension.** `PartsBuilder._build_box`/`_build_cylinder`/`_build_sphere`/`_build_cone`/`_build_torus`
   (`tiacad_core/parser/parts_builder.py`) passed dimensions straight to the OCCT
   kernel with no positivity check (unlike `_build_polygon`/`_build_text`, which
   already validated). A negative box width raised
   `OCP.OCP.Standard.Standard_DomainError` with an **empty message string**; wrapped
   by `build_parts()`'s generic `except Exception` into a `PartsBuilderError`, the
   final surfaced message was `"Failed to build part 'block': "` — technically a
   typed `TiaCADError`, not a raw traceback, but useless for actually diagnosing the
   problem. Confirmed by running `examples/validation/negative/N3_negative_dimension.tiacad`
   through `TiaCADParser.parse_file()` before any fix.
2. **Duplicate part names silently discarded the first definition.** PyYAML's
   default `SafeLoader` behavior lets a later duplicate mapping key clobber an
   earlier one with **no error and no warning** —
   `tiacad_core/parser/yaml_with_lines.py::construct_mapping_with_lines` inherited
   this. Two `block:` entries under `parts:` parsed and built successfully, silently
   keeping only the second — a "built, plausible, but wrong" bug, not a parse
   failure. Confirmed by running `examples/validation/negative/N6_duplicate_part_name.tiacad`
   before any fix: it parsed with no error at all.

**Fix applied:** (1) added `PartsBuilder._require_positive()`, called from
`_build_box`/`_build_cylinder`/`_build_sphere`/`_build_torus` (plus a
tailored radius/height check in `_build_cone`, since a cone's radii may
legitimately be 0 at the apex but not negative, and torus additionally
checks `minor_radius < major_radius` to reject a self-intersecting tube) —
raises `PartsBuilderError` naming the exact parameter and value, e.g. `"Box
'block' has invalid width: -10 (must be a positive number)"`. (2)
`construct_mapping_with_lines` now tracks keys seen at each mapping level and
raises `yaml.constructor.ConstructorError` (surfaced through `parse_file()`'s
existing `except yaml.YAMLError` handling as a typed `TiaCADParserError`) on
a same-level duplicate key, naming the key and its first-seen line number.
Both verified against the negative corpus (`N3`/`N6`) and against the full
non-visual suite (no examples in this repo rely on merge keys (`<<:`) or
intentional duplicate keys, confirmed by grep — the change is not
regression-risky). See `tiacad_core/tests/test_correctness/test_negative_contracts.py`.

---

### 13. Fixed — `pcb_standoff_assembly.yaml`'s plate/PCB had `height`/`depth` swapped, rendering as a vertical wall instead of a flat plate

**Found while doing the trust-gallery visual sign-off pass** (`docs/developer/VALIDATION_STRENGTHENING.md` section 4.7): the box primitive maps `width→X, depth→Y, height→Z` (`tiacad_core/geometry/cadquery_backend.py::create_box`, `cq.Workplane.box(width, depth, height)`). `examples/trust/pcb_standoff_assembly.yaml`'s `plate` and `pcb` parts assigned their in-plane footprint dimension (`plate_height`/`pcb_height`, meant to be the Y-axis extent) to the box's `height` parameter (which is actually Z, the thickness axis), and the thickness (`plate_thickness`/`pcb_thickness`) to `depth` (Y). The rendered result was a 100×5×80 vertical panel standing on edge, not the documented "flat plate (100×80×5) with PCB centered on top" — a "built, plausible-looking, but wrong" bug that a volume-only check can't catch (volume is identical regardless of axis assignment) but a visual render immediately exposes. The pre-existing hand-written `TestTrustPcbStandoffAssembly.test_plate_dimensions` had encoded the same swapped values, so it silently passed against the bug instead of catching it.

**Fix applied:** swapped `height`/`depth` in both parts' `parameters:` blocks so the plate's thickness (Z) and footprint (Y) map to the correct axes; updated the hand-written dimension test to match the corrected geometry. Confirmed visually (re-rendered trust gallery) and re-ran `test_trust_contracts.py`. See `examples/trust/SIGNOFF.md`.

---

### 14. Fixed — `fillet`/`chamfer` could silently register self-intersecting geometry; documented seam-blend fillet hazard

**Found while spiking a machinist-style turned-part workflow** (revolve exterior → revolve-cut interior bore → linear-pattern grooves → fillet/chamfer → boss/flare, see `examples/duck_call_insert.yaml`): applying a lip fillet *after* the interior bore was already cut hit a case where the top rim's outer edge (r=9) and the bore's entrance edge (r=6.5) both sit on the same z-plane, only 2.5mm apart. A 1.5mm fillet radius on both simultaneously (`edges: {selector: ">Z"}` matched both) made OCCT's `.fillet()` return **without raising**, but the resulting shape was self-intersecting: `Shape.isValid()` was `False`, volume came back *higher* than the un-filleted input (physically nonsensical for a material-removing operation), and it stayed silently registered as a normal part all the way through `check`/`build` — only `validate-geometry`'s separate, easy-to-forget mesh check caught it downstream (`Watertight: No`).

**Fix applied:** `FinishingBuilder._execute_fillet`/`_execute_chamfer` now call a shared `_require_valid_result` right after the geometry op and before registering the part — if OCCT flags the result `isValid() == False`, it raises `FinishingBuilderError` naming the operation, radius/length, and the two likely causes (radius too large for the local wall, or the edge selector swept up two edges whose fillets collide), instead of letting broken geometry propagate. Mirrors the "detect and raise a clear error" approach taken for the constraint solver in section 1 (`TCAD-CON-10`/`TCAD-CON-11`), applied to the finishing-operation domain. See `tiacad_core/parser/finishing_builder.py::_require_valid_result` and
`tiacad_core/tests/test_parser/test_finishing_builder.py::test_fillet_colliding_edges_raises_instead_of_silently_breaking` (+ the chamfer/direct-guard variants).

**Not fixed — separate, harder problem (`TCAD-FIN-1`):** blending an off-axis boss into a curved revolved surface (e.g. an asymmetric thumb bump extruded into a cylindrical body, then unioned) produces a seam edge that OCCT's fillet algorithm rejects outright ("no suitable edges for chamfer or fillet") even when that single edge is isolated and passed directly via a custom CadQuery selector in Python — this reproduces independently of TiaCAD's own code, and is a known-hard case in OCCT-based CAD generally (cylinder-on-curved-surface boss intersections). Workaround for now: fillet the boss's *own* edges before the union rather than the post-union seam, or accept a sharp seam. TiaCAD's YAML `edges:` selector vocabulary (`direction`/`parallel_to`/`perpendicular_to`/raw `selector` string) also has no way to target "the one new edge near point/region X" declaratively — a `near: {part, region}` or radius-from-axis selector would make this class of localized blend fillet reachable from YAML even where OCCT itself can eventually do it. No use case currently needs this; filed as backlog (`TCAD-FIN-1`), not built speculatively.

### 15. Fixed — part-level `transforms:` (the mixed translate/rotate list form) was still dead schema syntax after the #9 fix

**Found while rebuilding Thingiverse models in TiaCAD** (`examples/thingiverse_rebuilds/`, 2026-07-25): item #9 fixed the singular `translate:`/`rotate:` part keys, but `OperationsBuilder.apply_inline_part_transforms()` only ever checked for those two literal keys — it never checked for `transforms:` (a list of `{translate: ...}`/`{rotate: ...}` steps applied in order), even though that form is separately documented in `docs/user/YAML_REFERENCE.md` ("Parts with Transforms") and is the only way to interleave translate/rotate steps in a specific order on a single part rather than always-translate-then-always-rotate. A part written with `transforms:` silently built at its untranslated local origin — no error, no warning — the same failure mode as #9, just a second, undertested entry point into the same underlying gap.

**Fix applied:** `apply_inline_part_transforms()` now also checks for a `transforms:` key and, when present, applies each step through the existing `_apply_transform()` dispatcher (the same one `operations: type: transform` uses), preserving step order. Combined with `translate:`/`rotate:` if a part somehow specifies both. New coverage in `tiacad_core/tests/test_parser/test_inline_part_transforms.py::TestInlineTransformsListKey`.

### 16. Fixed — `-${expr}` (a negated template interpolation) unquoted inside a flow sequence produced an opaque YAML parse error

**Found while rebuilding Thingiverse models in TiaCAD** (2026-07-25): writing `origin: [-${w/2}, -${h/2}]` is invalid YAML — a `-` immediately followed by `{` cannot start a plain scalar inside flow style, since `{` is itself a flow indicator. PyYAML's resulting `ParserError` ("while parsing a flow sequence... expected ',' or ']', but got '{'") gives no hint that the fix is to quote the whole expression, so this reads as a generic YAML mistake rather than a `${...}`-specific gotcha, and cost real debugging time (it broke the `wedge` build in `examples/thingiverse_rebuilds/`).

**Fix applied:** `parse_yaml_with_lines()` (`tiacad_core/parser/yaml_with_lines.py`) now inspects the offending source line on any `yaml.YAMLError` and, if it contains the `-${` pattern, appends a targeted hint to the error message naming both workarounds — quote the whole value (`"${-w/2}"`) or move the negation inside the expression (`${0 - w/2}`). This is a documentation/error-message fix, not a parser change — the underlying YAML flow-scalar restriction is standard and not something TiaCAD should try to override.

### 17. Fixed — `origin: [x, y, z]` (the documented "custom origin point" mode) was silently ignored by every primitive builder

**Found while rebuilding Thingiverse models in TiaCAD** (2026-07-25), and initially misdiagnosed as something far scarier: the `outside` (barrel) rebuild ran +15.6% high on volume, and tracing it down at the raw CadQuery/OCCT level (comparing `outer_solid.intersect(bore).Volume()` against `outer_solid.cut(bore).Volume()`) looked exactly like an OCCT boolean-cut robustness bug — the cut result was internally self-consistent with `.intersect()` but both disagreed with simple geometric expectation, and a `BRepAlgoAPI_Cut` fuzzy-tolerance bump made no difference. A minimal raw-CadQuery repro using the *exact same profile points*, however, produced the *correct* volume — which meant the bug wasn't in the geometry or in OCCT at all, only in however TiaCAD itself had built one of the two input shapes.

Bisecting which shape (`tia_outer` vs `tia_bore`) caused the wrong result by cross-cutting each against a freshly-built raw counterpart isolated it to `bore` — same volume, same face count as a correctly-built cylinder, but a different Z position: `bore`'s YAML sets `origin: [0, 0, "${-margin}"]` (meant to extend the bore below the barrel's base for a clean cut), but `PartsBuilder._build_cylinder` (`tiacad_core/parser/parts_builder.py`) only ever checked `origin` against the literal strings `'center'`/`'base'` — the same gap as items #9/#15, just for a third code path. A list-form origin fell through untouched, so `bore` built centered on Z (spanning roughly `[-h/2, h/2]`) instead of starting at `-margin` — 27mm short of the barrel's top, landing exactly under the bulge where the "missing bore" was observed. Every primitive builder (`_build_box`, `_build_cylinder`, `_build_cone`; `_build_sphere`/`_build_torus` never read `origin` at all) had the identical gap — `origin: [x, y, z]` is documented right in `YAML_REFERENCE.md`'s very first Box Primitive example, alongside `'center'`/`'corner'`.

**Fix applied:** a new `PartsBuilder._resolve_origin_offset()` helper, called from `_build_box`/`_build_cylinder`/`_build_cone`/`_build_sphere`/`_build_torus`. List-form origin generalizes each primitive's own alt-mode reference point rather than naively translating the centered shape — confirmed against `examples/thingiverse_rebuilds/thing38359_wedge.yaml`'s `clip_box`, whose `origin: [-clip_width/2, ..., 0]` only reproduces its documented "0..height slice" (not centered on Z) under corner-placement semantics: a box's origin point is its min corner, a cylinder/cone's is its bottom-center, matching their existing `'corner'`/`'base'` string-mode offsets. Sphere/torus (which have no alt-mode) get a plain translate-to-point. Regression tests in `tiacad_core/tests/test_parser/test_parts_builder.py::TestBox::test_box_list_origin_places_corner_not_centered` and `TestCylinder::test_cylinder_list_origin_places_base_not_center`. `polygon`/`text` primitives still don't handle list-form origin — no reproduced case yet, not fixed.

**Real-world impact of the fix:** `thing38359_outside`'s volume delta dropped from +15.6% to +0.20%; `thing38359_wedge` (which also uses list origin on a box) dropped from +9.6% to +3.65% (its remaining delta is genuinely the unmodeled-fillet gap described in #14/`TCAD-FIN-1`, not this bug). Full non-visual test suite compared before/after via `git stash`: identical 52 pre-existing failures (unrelated, environment-dependent — see Test Health below), zero regressions, zero incidental fixes among existing tests (no shipped example happened to depend on the old ignored-origin behavior).

### 18. Fixed — Sketch DSL had no arc/ellipse/spline primitive

**Found while modeling `examples/egg.yaml`** (2026-08-02, see
`docs/developer/CASE_STUDY_MODELING_AN_EGG.md`): `tiacad_core/sketch.py`
implemented exactly four `Shape2D` subclasses — `Rectangle2D`, `Circle2D`,
`Polygon2D` (straight line segments only), and `Text2D`. There was no
`Ellipse2D` or a way to mix curves into a profile at all, even though the
CadQuery/OCC backend underneath already supports arcs/ellipses/splines
natively — this was a gap in the YAML schema/builder layer, not a backend
capability limit.

**Fix applied (same session):** two additions to `tiacad_core/sketch.py` and
`tiacad_core/parser/sketch_builder.py`:
- **`Ellipse2D`** (`type: ellipse`) — a standalone closed ellipse shape,
  direct analog of `Circle2D`. Verified exact against the analytic
  `pi * x_radius * y_radius` area, and confirmed working through both
  `extrude` (a 15×8mm elliptical boss, volume matched analytically) and the
  existing `revolve` pipeline.
- **`Path2D`** (`type: path`) — a profile built from `line` and `arc`
  (three-point circular arc) segments, e.g.
  `segments: [{line: [x,y]}, {arc: {through: [x,y], to: [x,y]}}]`. This is
  the general mechanism for a profile that mixes straight edges with true
  curves — see `examples/curved_vase.yaml`, a revolved vase with a smoothly
  curved shoulder (impossible with `polygon` alone without hand-faceting).
  Verified exact against analytic areas (a semicircle matched
  `pi*r^2/2` to float precision) and confirmed genuinely watertight when
  extruded/revolved, not just "looks right in 2D."

**Initially scoped out, then shipped same day (`TCAD-DSL-2`):** the first
investigation session tried `spline` and `ellipse_arc` as `Path2D` segments
and did not ship either, believing both hit new geometry defects. A same-day
re-investigation found both diagnoses were wrong:
- **`spline` as a `Path2D` segment.** The original finding — mixing `spline`
  with `line`/`arc` segments produced a non-watertight solid — reproduced,
  but the actual cause is **the axis-touching apex artifact already
  described in #19 below**, not spline. A pure `line`-only or `arc`-only
  profile whose revolve touches the axis at both tips (a bicone, an egg cap)
  produces the identical non-watertight, 3-fragment mesh signature — with
  matching volumes — regardless of whether a spline segment is anywhere in
  the profile. Moving the same spline-mixed profile off the axis (e.g. a
  ring/washer shape) revolves to a clean, watertight, single-component
  mesh. `spline` is now a supported `Path2D` segment
  (`{spline: {points: [[x, y], ...]}}`).
- **`ellipse_arc` as a `Path2D` segment.** The original session's "wildly
  wrong volume" finding was correctly retracted as its own verification
  script's bug (unordered `wire.Edges()` iteration), but it still concluded
  the `angle1`/`angle2`/`sense` derivation for a tangent-perpendicular
  ellipsoid cap needed more iteration than fit in a session. Re-attempted
  with the straightforward convention — model each half as its own ellipse
  centered on the revolve axis, quarter arcs at the standard boundaries
  (pole→equator: `angle1=270, angle2=360`; equator→pole: `angle1=0,
  angle2=90`), same `x_radius` (the shared equatorial radius) across both
  halves — and it produced a correct, tangent-continuous cap on the first
  try: numerically verified perpendicular tangents at both poles and a
  matching tangent direction at the equator join. No cusp, no per-case
  root-finding needed. `ellipse_arc` is now a supported `Path2D` segment
  (`{ellipse_arc: {x_radius, y_radius, angle1, angle2, rotation_angle: 0.0,
  sense: 1}}`, passed straight through to `cq.Workplane.ellipseArc()`).

Both are covered by tests in `tiacad_core/tests/test_sketch.py::TestPath2D`
and `tiacad_core/tests/test_parser/test_sketch_builder_curves.py`, and
demonstrated end-to-end in `examples/ellipsoid_egg.yaml` (an egg profile
built from two `ellipse_arc` segments instead of ~50 hand-computed points).
Full recipe and rationale in `tiacad_core/sketch.py`'s `Path2D` docstring.

**Still missing:** any `segments:`/`tolerance:` knob to control facet
density in the eventual mesh (orthogonal to the segment-type gap above) —
no forcing use case yet.

**Impact:** an ellipse-based egg/ellipsoid profile, or a curve needing a
spline mixed with straight/circular edges, no longer needs hand-faceting
into a `polygon` (see `TCAD-BUG-2` for the related "declared parameter never
used" risk that hand-faceting used to create). Any revolve profile that
touches the axis at a vertex — with or without spline/ellipse_arc segments —
still hits the cosmetic, non-fatal STL apex-tessellation advisory from #19.

### 19. Fixed — `tiacad build` never checked STL watertightness; a degenerate revolve apex silently exported a non-manifold mesh

**Found while modeling `examples/egg.yaml`** (2026-08-02, see
`docs/developer/CASE_STUDY_MODELING_AN_EGG.md`): a revolve profile whose tip
points sit at exactly `r=0` (on the revolve axis) can produce a degenerate
apex in the CadQuery/OCC-generated mesh — confirmed on the egg model as 4
broken faces and 2 open edge loops at the poles. `tiacad build` reported
success with no indication anything was wrong; `tiacad validate` (schema-only)
also passed clean. Only `tiacad validate-geometry`, a separate command not
run by default, would have caught it — and nothing prompted a user to run it.
A minimal repro (a 3-point bicone profile, both tips on the axis) reproduces
the same failure.

**Fix applied:** `tiacad build` now runs a best-effort watertightness check
via `trimesh` immediately after any `.stl` export (`_check_stl_watertight` in
`tiacad_core/cli/build.py`) and prints an advisory warning — never a build
failure — pointing at `tiacad validate-geometry` for detail. Any error inside
the check itself (missing `trimesh`, a mesh format trimesh can't parse) is
swallowed, so this can only add a warning, never break an otherwise-successful
build. `.3mf`/`.step` outputs are intentionally out of scope for now — `.stl`
is the format most directly consumed by slicers, and 3MF's multi-material/
multi-solid semantics need separate handling that wasn't required here. New
coverage in `tiacad_core/tests/test_cli/test_cli_build.py`
(`test_build_stl_watertight_mesh_prints_no_warning`,
`test_build_stl_non_watertight_mesh_warns`), confirmed against the fixed
`examples/egg.yaml` (silent) and the original exact-zero-tip variant
(warns). Tracked as `TCAD-BUG-3`.

**Update (2026-08-02, TCAD-DSL-2 follow-up):** the advisory-warning-only fix
above left a real gap — `examples/ellipsoid_egg.yaml` (the `ellipse_arc`
Path2D demo, which touches the axis at both poles by construction, since the
quarter-arc boundaries required for pole tangency land exactly on `r=0`)
shipped with a genuinely non-watertight STL and only a warning to show for
it. Confirmed the B-Rep solid is always valid in this class of case
(`Shape.isValid() == True`); OCCT's mesher just leaves a degenerate,
zero-volume sliver triangle at the pinch point, which `trimesh` reports as a
disconnected, non-watertight "island". `strip_degenerate_shards`
(`tiacad_core/utils/mesh_repair.py`) now drops exactly that kind of
fragment — only if it's both non-watertight *and* negligible in volume
relative to the largest component, so a real multi-body assembly is never
touched — and both `tiacad build`'s `_check_stl_watertight` and
`tiacad validate-geometry` apply it before deciding whether to warn.
`examples/ellipsoid_egg.yaml` now exports and validates as genuinely
watertight; the advisory warning still fires for meshes the repair can't
fix. New coverage in `tiacad_core/tests/test_utils/test_mesh_repair.py` and
updated tests in `test_cli_build.py`.

### 20. Fixed — the documented sketch-only-design placeholder part permanently triggered 2 spurious "dead work" warnings

**Found while modeling `examples/egg.yaml`** (2026-08-02): `YAML_REFERENCE.md`
("Sketch + Revolve") documents that `parts:` is currently required even for
sketch-only designs, and prescribes a minimal, unexported placeholder part
(the convention used consistently across 17 committed examples, named
`_placeholder` or `_dummy`). But `UnusedPartsRule` and `MissingPositionRule`
each independently flagged that same placeholder as dead work — 2 identical-
looking warnings, permanently, in every sketch-only file
(`examples/bottle_revolve.yaml`, `examples/duck_call_insert.yaml`, and this
egg model all carried them). `tiacad render`'s one-line summary
(`0 errors, 2 warnings, 0 info`) gave no way to tell "2 warnings about a
documented, harmless workaround" from "2 warnings about your actual model"
without opening `validation_report.json`.

**Fix applied:** both rules (`tiacad_core/validation/rules/unused_parts_rule.py`,
`tiacad_core/validation/rules/missing_position_rule.py`) now skip any part
whose name starts with `_` — the convention already in consistent real-world
use, not a new one invented for this fix. Confirmed `examples/egg.yaml` now
reports `0 errors, 0 warnings, 0 info`; spot-checked 8 other placeholder-using
examples, all lost their placeholder warnings with zero change to any
unrelated, legitimate warning (e.g. `text_simple.yaml`'s real "disconnected
groups" warning still fires). This is a narrow exemption, not a blanket
suppression: a genuinely unreferenced non-underscore part is still flagged
exactly as before. New test in
`test_assembly_validator.py::test_underscore_prefixed_placeholder_not_flagged_as_unused_or_unpositioned`,
asserting both the exemption and that it doesn't over-reach. Tracked as
`TCAD-BUG-4`.

**Note:** this treats the symptom, not the root cause named in
`YAML_REFERENCE.md` itself — `parts:` still shouldn't be required at all when
a `revolve`/`extrude`/`sweep`/`loft`/`hull` operation is present. That deeper
schema change is a larger undertaking than this fix and remains open.

### 21. Fixed — no lint for `parameters:` declared but never referenced by `${...}`

**Found while modeling `examples/egg.yaml`** (2026-08-02): the file's first
draft declared `parameters: {length: 58, max_diameter: 44, blunt_fraction:
0.40}` as if it were parametric, but the sketch's `points:` list was 49
hardcoded literal coordinates — none of the three parameters were referenced
by any `${...}` expression anywhere in the document. `tiacad validate` and
`tiacad build --stats` (`Parameters: 3`) both reported this as a normal,
healthy file. A parameter that's declared, plausibly named, and sanely
valued, but functionally inert, is invisible without manually grepping the
whole document — resizing the "parametric" egg by editing `max_diameter`
would silently do nothing.

**Fix applied:** a new `UnusedParametersRule`
(`tiacad_core/validation/rules/unused_parameters_rule.py`), wired into
`AssemblyValidator` alongside the existing `ParameterSanityRule`. It scans
`document.yaml_string` (the raw source — by resolution time there's no trace
left of which `${...}` expressions were written) for every `${...}` span,
and warns on any declared parameter never appearing inside one. A parameter
referenced only from within another parameter's own definition (e.g.
`blunt_length: "${length * blunt_fraction}"`) correctly still counts as
used — that's a real dependency, not dead work; covered by
`test_unused_parameters_rule_flags_dead_parameters_not_live_ones`.

**Real-world impact:** running the new rule directly against every committed
example (bypassing full geometry build/render — seconds, not minutes) found
this wasn't hypothetical: **8 pre-existing shipped files** already had
genuinely dead parameters, including `examples/lego_brick_2x1.yaml`/
`lego_brick_3x1.yaml` (`inner_post_height`, `inner_post_radius` — one with a
whole unused formula), `examples/pcb_standoff_assembly.yaml` (and its
`examples/trust/` copy), `examples/formats_demo.yaml`,
`examples/thingiverse_rebuilds/thing38359_inside.yaml`, and
`examples/week5_assembly.yaml`. None of these are cleaned up as part of this
fix — the rule now exists to catch them; triaging 8 existing files is
follow-on work. Tracked as `TCAD-BUG-2`.

**Follow-on triage (2026-08-02, `TCAD-BUG-5`):** all 8 files resolved. Two
had genuinely dead params, deleted (`lego_brick_2x1`/`3x1`'s `inner_post_*`,
superseded years ago by `connection_tube_*`; `week5_assembly`'s
`gear_spacing`, a single-gear file with nothing to space). Four had the
param declared with a comment showing the exact formula but the dependent
value hardcoded as a literal instead of a real `${...}` expression —
rewired so the value stays parametric (`pcb_standoff_assembly.yaml` + its
`trust/` copy, `formats_demo.yaml`, `thing38359_inside.yaml`). All rewired
values evaluate to the same numbers as before, so no `expect:` contract
changed.

### 22. Fixed (example only, not upstream) — filleting all 12 edges of a box exports a non-watertight STL, even though the underlying solid is topologically valid

**Found while fixing `TCAD-BUG-5`'s wiring of `formats_demo.yaml`'s
`corner_radius`** (2026-08-02): `edges: all` on a box fillet operation
builds a perfectly valid OCCT solid (`BRepCheck_Analyzer` reports valid;
CadQuery itself never errors) — but `Shape.exportStl()` reproducibly
tessellates it into a mesh with 8 disconnected fragments (one per box
corner) plus the body: 9 components, not watertight, regardless of
`tolerance`/`angularTolerance`/`relative`/`parallel` export settings tried,
and regardless of fillet radius (reproduced at radius 1 through 9mm on a
50×50×20mm box). The crack sits at the ~0.01mm seam where three
mutually-perpendicular edge fillets meet at a corner and OCCT's
independent per-face tessellation doesn't produce conforming triangles
across that boundary — a real upstream CadQuery/OCCT STL-export
limitation, not a tiacad bug, and not fixable by adjusting mesh tolerance
(confirmed: finer tolerance changes triangle count, not the crack).
Filleting edges that don't all share a common vertex — e.g. only the 4
edges `{parallel_to: Z}` on a box, the realistic "rounded pillar" case —
tessellates cleanly with zero cracks.

**Fix applied:** `examples/formats_demo.yaml` changed its fillet operation
from `edges: all` to `edges: {parallel_to: Z}` (vertical edges only) —
still demonstrates the fillet finishing operation and all three export
formats, now exports watertight. No code fix exists for the general
"fillet all edges of a box" case; avoid that specific edge-selector
pattern (all edges around a shared vertex) until/unless the upstream OCCT
tessellation limitation is worked around with a mesh-repair pass. Tracked
as `TCAD-4` (closed as this example fix; the general limitation itself is
not separately tracked since there's no forcing use case for it yet).

---

## Test Health

TiaCAD has broad automated coverage for parser behavior, geometry correctness, DAG rebuild behavior, visualization, and example contracts.

Known areas to keep an eye on:
- Geometry regressions around boolean merges in complex examples
- **Booleans that silently do nothing** — `BooleanEffectRule`
  (`tiacad_core/validation/rules/boolean_effect_rule.py`, shipped 2026-07-10) now checks
  every `difference`/`intersection`/`union` for a measurable effect on every model, with
  no per-model contract to write. See
  [MODEL_VALIDATION.md](../../docs/developer/MODEL_VALIDATION.md#best-next-improvements). Known
  gap: the `union` check is whole-result only — an input that fully overlaps an
  already-placed part (contributing nothing) is not flagged per-input.
- Visual/regression scenarios that depend on OCCT behavior
- Example-specific limitations documented in `examples/` and the active test suite

---

## Best Practices for Working Within Limitations

### For Missing Constraints:
1. Use spatial references (`base.face_top`)
2. Create named anchors for assembly points
3. Comment design intent ("5mm clearance")
4. Validate fits with measurement tests

### For Limited Export:
1. Export STEP as CAD interchange format
2. Use FreeCAD for secondary format conversion
3. STL/3MF for direct printing


### 23. Fixed — unknown keys, a sketch origin's normal component and operation colors were silently ignored

**Found reviewing `examples/sticker_drawer/sticker_tray_rim.yaml`** (2026-12-07, TCAD-20/23):
`tapper: 10` on an extrude built the untapered solid with no warning, with or without
`--validate-schema` (the schema's operation entry is one open object for every type). Checking
the whole corpus found the same failure already in use: `center: false` on parts in three
`week5_*` examples (ignored, so they were always centered), `both: true` and `sketch:` in two
parser tests (the "extrude both directions" test was testing nothing), and `color:` on transform
operations in eleven examples (nothing read it). Separately, a sketch's `origin:` component
along the plane's normal was dropped, so `examples/text_engraved.yaml`, whose text sketches sit
at the plate's top face, cut hidden voids inside the plate. Its volume and bbox contract passed,
because a void removes the same volume as an engraving.

**Fix applied:** `tiacad_core/parser/known_keys.py` checks every part, operation, transform step,
sketch and sketch shape against the keys its builder reads, on every parse, and names each
unknown key with the closest valid spelling (`_`-prefixed keys are free for notes); a dimension
written beside a part's `parameters:` is reported as ignored. Sketches are placed at their full
3D origin (`sketch_workplane()` in `tiacad_core/sketch.py`, shared by extrude, revolve and
sweep). An operation's own `color`/`material`/`appearance` now overrides what it inherited.
Tests: `test_known_keys.py` (including "every shipped model uses only known keys"),
`test_sketch_plane_mapping.py::test_engraved_text_example_cuts_the_top_face`.

### 24. The TiaCAD language (`.tiacad` text files): what it cannot say yet

Found by the stress test in
[LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md](../../docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md)
and by writing the silent-failure benchmark ([eval/silent_failure_bench/](../../eval/silent_failure_bench/README.md)).
Each waits for a real model that needs it (TCAD-53; the rule is in
[TIACAD_LANGUAGE_GOALS.md](../../docs/architecture/TIACAD_LANGUAGE_GOALS.md)):

- `edges=where(a, b)` finds the seam where two pieces meet, but not a cut's inner corners (edges
  that lie on the cutter alone). Workaround: an edge word (`edges=circles`, side words) on the
  piece before the join.
- Feature checks cover holes and outward cylinders (`holes_in`, `cylinders_in`); there is no check
  for slots, pockets or bosses of other shapes. Workaround: `bbox=`/side checks on the cutter piece.
- No check states a fillet, and `describe` does not list one: an inside round is a concave partial
  cylinder, neither a hole nor an outward cylinder. Workaround: an exact `volume=` (an R5 fillet 60
  long is 1.07% of the bracket in `eval/silent_failure_bench/models/T3-bracket-fillet.tiacad`).
- `expect(..., tol=)` is a length; there is no relative volume tolerance (decision: TCAD-54).
- `sweep` follows polylines only, so a bent arm is mitred, not curved.
- Outlines cannot be computed (an involute gear's teeth are typed as points). The intended answer
  is a vetted `std/` component, not loops in model files.

---

## How This Document Works

- **Updated:** On releases when capabilities change
- **Honest:** Real limitations, real workarounds
- **Practical:** Focus on "how to work around" not "why we can't"
- **Forward-looking:** Links to ROADMAP.md for future plans

**Not Listed:** Bugs (those go in GitHub issues), planned features (see ROADMAP.md)

---

**Feedback:** If a limitation blocks your work, file an issue with your use case. Real user needs guide priorities.
