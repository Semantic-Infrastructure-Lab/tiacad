---
project: tiacad
schema_version: '1.0'
id_prefix: TCAD
next_id: 90
archival: inline
areas:
  VAL: 19
  UX: 16
  API: 3
  ARCH: 10
  CON: 13
  FIN: 2
  BUG: 6
  DSL: 7
  DOC: 2
  EX: 2
---

## TASK-TCAD-VAL-1 · CI validation as required gate — make expect: contract checking a required CI gate

```yaml
status: done
priority: high
tags: [validation]
created: '2026-07-18T02:32:53Z'
updated: '2026-07-18T02:46:06Z'
session: electric-glaze-0717
links:
  commits:
  - 800075c589ac2ccafc78a9da5ae4a1e8898ac594
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T02:46:06Z session:electric-glaze-0717] Enabled GitHub branch protection on main: 4 CI checks (test x3 Python versions + visual-regression) now required for merge; force-push/deletion blocked. No PR-review requirement (kept direct-push-to-main workflow). Applied via gh api (repo setting, not a workflow file).


## TASK-TCAD-VAL-2 · Differential testing blocked — route geometry code through GeometryBackend so MockBackend/kernel-vs-kernel testing works

```yaml
status: done
priority: high
tags: [validation, architecture]
created: '2026-07-18T02:32:53Z'
updated: '2026-07-18T20:43:25Z'
session: electric-glaze-0717
links:
  commits:
  - 01b2fe505cf197dac48c22cf919417c2c64bb8af
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T20:43:25Z session:yozove-0718] Shipped via manifold3d as a genuine second kernel, not by routing production code through GeometryBackend as originally titled (MockBackend is a stub, would not have delivered real differential coverage). 12/24 trust models eligible; see VALIDATION_STRENGTHENING.md's differential-testing note.


## TASK-TCAD-VAL-3 · Pinned CI lockfile — exact dependency versions, regenerated on review

```yaml
status: done
priority: medium
tags: [ci]
created: '2026-07-18T02:32:53Z'
updated: '2026-07-18T02:52:00Z'
session: electric-glaze-0717
links:
  commits:
  - 4a9b6ecd5d053da6a950fc66db0ef5237dd047d4
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T02:52:00Z session:electric-glaze-0717] Generated requirements-lock.txt via pip-compile against a clean Python 3.12 venv; verified by installing into that venv and running the contract-suite tests (59 passed). Wired tests.yml's 3.12 leg to install from the lockfile; 3.11/3.13 legs unchanged (still resolve from requirements.txt floors, preserving cross-version compat signal).


## TASK-TCAD-VAL-4 · Trust-gallery sign-off and golden STEP set (out of scope for T0-T5 ladder)

```yaml
status: done
priority: medium
tags: [validation]
created: '2026-07-18T02:32:53Z'
updated: '2026-07-18T20:09:20Z'
session: electric-glaze-0717
links:
  commits:
  - 75874678d66efd188412254c879971a53a5acd55
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T20:09:20Z session:yozove-0718] Golden STEP topology gate + trust-gallery sign-off ledger shipped; also fixed pcb_standoff_assembly axis-swap bug (b2c616a) found during the visual review


## TASK-TCAD-VAL-5 · Curved-geometry watertight false negative on spheres/fillets — switch to BREP-level check (BRepCheck_Analyzer)

```yaml
status: done
priority: high
tags: [validation, bug]
created: '2026-07-18T02:32:53Z'
updated: '2026-07-18T02:41:01Z'
session: electric-glaze-0717
links:
  relates_to:
  - TCAD-VAL-2
  commits:
  - 7f48d32675f4554a57fb8ca484ded399174965b4
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T02:41:01Z session:electric-glaze-0717] Replaced STL/trimesh mesh check with BREP-level Shape.isValid() (BRepCheck_Analyzer) in get_manifold_stats(). Fixes false negative on spheres/fillets; verified still catches genuine defects (open-shell test). T0_sphere/T1_fillet now assert watertight: true. 2 new tests.


## TASK-TCAD-UX-1 · Reconcile MODEL_VALIDATION.md item 2 (model-local contracts) against shipped expect: engine

```yaml
status: done
priority: low
tags: [docs]
created: '2026-07-18T02:32:58Z'
updated: '2026-07-18T04:25:28Z'
session: electric-glaze-0717
links:
  commits:
  - f8132bec0a9402d8a5c763aa8c2efff1c5a8f24c
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T04:25:28Z session:electric-glaze-0717] Reconciled: item 2 (model-local contracts) is superseded by the already-shipped expect: contract engine. Updated MODEL_VALIDATION.md accordingly.


## TASK-TCAD-UX-2 · tiacad verify CLI command — evaluate model-local contracts, emit JSON + console summary

```yaml
status: done
priority: medium
tags: [cli]
created: '2026-07-18T02:32:58Z'
updated: '2026-07-18T04:25:29Z'
session: electric-glaze-0717
links:
  commits:
  - f8132bec0a9402d8a5c763aa8c2efff1c5a8f24c
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T04:25:29Z session:electric-glaze-0717] Added 'tiacad verify INPUT [--json]' CLI command: evaluates expect: contract, console summary + JSON output, non-zero exit on failure/missing contract. 5 tests in test_cli/test_cli_verify.py. Documented in CLI.md.


## TASK-TCAD-UX-3 · Reference-based measurements CLI/testing utility — distances/angles/alignment between named spatial references

```yaml
status: done
priority: medium
tags: [cli]
created: '2026-07-18T02:32:58Z'
updated: '2026-07-18T22:12:18Z'
session: electric-glaze-0717
links:
  commits:
  - c9ba0c3cfaea82d2c69eb0906f3618bb40644387
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T22:12:18Z session:vermilion-corona-0718] Shipped tiacad measure CLI: distance/angle/coaxial-alignment between named spatial references, --json for tooling. See docs/developer/CLI.md.


## TASK-TCAD-UX-4 · Stepwise summaries attached to operations in build_trace.json

```yaml
status: done
priority: low
created: '2026-07-18T02:32:58Z'
updated: '2026-07-18T22:58:09Z'
session: electric-glaze-0717
links:
  commits:
  - 5dc3b3cd461212b704a8440d0019a5cfa7959589
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T22:58:09Z session:arctic-drizzle-0718] Added summary_text field to each build_trace.json node: parts get 'primitive (key=value, ...)' from declared spec/parameters, operations get 'type: input1, input2 -> output' from already-computed inputs/outputs. Purely additive (no existing fields changed/removed). Verified against real examples (auto_references_box_stack.yaml, simple_guitar_hanger.yaml) and unit-tested (5 new tests for _summarize_part_node/_summarize_operation_node). Docs updated in AI_DEBUG_WORKFLOW.md's Build Trace section.


## TASK-TCAD-UX-5 · Annotated trust renders — point at measured failures directly on the rendered image

```yaml
status: done
priority: low
created: '2026-07-18T02:32:58Z'
updated: '2026-07-19T06:45:38Z'
session: electric-glaze-0717
links:
  relates_to:
  - docs/developer/MODEL_VALIDATION.md
  commits:
  - 9b938ab822b0cf726b79506e146a95bb3ada720c
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T23:27:10Z session:zatuhipi-0718] Scoped (zatuhipi-0718): tiacad_core/visual/trust_renderer.py (684 lines) already imports PIL ImageDraw and uses it for legend annotations (_draw_parts_legend/_draw_axes_legend/_draw_voids_legend), so image-annotation plumbing exists -- but only for a static legend, not for pointing at a specific failure location on the 3D render. Real gap: ValidationIssue.location (validation_types.py:28) is typed for YAML line:column tracking only, not 3D world coordinates -- rule files compute bboxes/positions internally but don't currently surface a 3D point on the issue object. Implementing this needs (1) rules to attach a 3D failure location, (2) projecting that point through pyvista's active camera transform to a 2D pixel, (3) an ImageDraw arrow/marker at that pixel. Well-defined but nontrivial; low priority is appropriate.
- [#2 2026-07-19T06:24:26Z session:unsettled-storm-0718] Shipped for HoleEdgeProximityRule only; other rules don't yet compute world_position — see MODEL_VALIDATION.md item 6 for scope.
- [#3 2026-07-19T06:45:38Z session:descending-asteroid-0718] Extended world_position coverage to BooleanEffectRule + DisconnectedPartsRule (commit 8de1d2e), via shared ValidationRule._bbox_center/_part_center helper. Now 3 of 9 rules populate world_position; remaining 6 (FeatureBoundsRule, ParameterSanityRule, MissingPositionRule, BooleanGapsRule, UnusedPartsRule, BoundingBoxRule) still don't -- see MODEL_VALIDATION.md item 6.


## TASK-TCAD-UX-6 · Negative trust scenarios — intentionally-bad models that must fail visual/trust-render validation

```yaml
status: done
priority: medium
tags: [validation]
created: '2026-07-18T02:32:58Z'
updated: '2026-07-18T04:30:51Z'
session: electric-glaze-0717
links:
  commits:
  - 09a851cb93003e2a560e91a7bb297478b1230b02
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T04:30:51Z session:electric-glaze-0717] Added examples/validation/negative_trust/ (NT1 mounting-hole regression, NT2 disconnected parts) with 4 tests proving AssemblyValidator's BooleanEffectRule/DisconnectedPartsRule catch real defect classes. First-ever committed regression coverage for DisconnectedPartsRule.


## TASK-TCAD-API-1 · Limited export formats — no DXF/IGES/G-code/SVG (community-driven, add on demand)

```yaml
status: future
priority: low
tags: [api]
created: '2026-07-18T02:33:00Z'
updated: '2027-01-02T04:28:44Z'
session: electric-glaze-0717
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T23:27:10Z session:zatuhipi-0718] Reviewed (zatuhipi-0718): no new scoping needed -- 'community-driven, add on demand' is already the resolution, not a placeholder awaiting a decision. Leave as backlog until a specific export format is actually requested.
- [#2 2027-01-02T04:28:44Z session:saturated-watercolor-0101] Nothing to start until someone asks for a format. KNOWN_LIMITATIONS.md gives the way round: export STEP and convert it in FreeCAD.


## TASK-TCAD-ARCH-1 · Backend global state — Part/backend selection still falls back to process-global state (get_default_backend/set_default_backend) in parts_builder.py, backend_utils.py

```yaml
status: done
priority: medium
tags: [architecture]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-18T23:22:48Z'
session: electric-glaze-0717
links:
  relates_to:
  - TCAD-VAL-2
  commits:
  - 02e97e2c6f2d8e4000193b6f671db44e462b93ee
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T22:58:32Z session:arctic-drizzle-0718] Investigated (arctic-drizzle-0718): confirmed this is live in production, not test-only. CLI (cli.py) never passes backend= anywhere, so get_default_backend() IS hit on every CLI run, lazily creating/caching a module-global CadQueryBackend in tiacad_core/geometry/__init__.py's _default_backend. There's a SECOND, separate module-global cache in parser/backend_utils.py (_cadquery_backend) used by 7 CadQuery-native builders (hull/loft/sweep/text/gusset/extrude/revolve builders) via get_cadquery_backend() — its fallback logic re-derives from get_default_backend() first, only using its own cache when the default has been swapped to a non-CadQuery backend (e.g. MockBackend in tests). Only 2 test files mutate the global via set_default_backend/reset_default_backend. A real fix means deciding: (a) keep the singleton-with-test-override pattern as intentional/documented (like visual/visualization ARCH-4 turned out to be), or (b) thread an explicit backend/context object through PartsBuilder + all 7 builders + CLI — a cross-cutting signature change touching every builder module. Did not change code — this is a design call, not a mechanical fix. Recommend scoping (a) vs (b) with Scott before starting.
- [#2 2026-07-18T23:22:37Z session:zatuhipi-0718] Fixed (zatuhipi-0718): threaded the resolved backend from PreparedBuildContext through _apply_transforms_and_operations -> OperationsBuilder -> the 7 sketch-based builders (extrude/revolve/sweep/loft/hull/text/gusset). Each now takes an optional backend param and falls back to get_cadquery_backend()/get_default_backend() only when none is given, mirroring PartsBuilder's existing pattern. Global remains as the CLI-path default (CLI still doesn't pass backend=) -- this was a plumbing gap, not a redesign. Verified end-to-end: explicit backend passed to TiaCADParser.parse_string() is now the exact instance stamped on operation-produced parts (identity-checked against hull_simple.yaml), not a separately-fetched global. test_parser/ (727 passed), test_geometry_backends.py + test_dag/ (144 passed).
- [#3 2026-07-18T23:22:48Z session:zatuhipi-0718] resolving commit


## TASK-TCAD-ARCH-2 · Part coupling hub — part.py (237 lines) is #1 fan-in file in repo (21 importers in tiacad_core/, 59 repo-wide)

```yaml
status: done
priority: medium
tags: [architecture]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-18T23:30:19Z'
session: electric-glaze-0717
links:
  commits:
  - ccb255328c775309865a1964699f474e87ede30d
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T23:27:10Z session:zatuhipi-0718] Scoped (zatuhipi-0718): part.py is a small, cohesive dataclass module (237 lines, 17 simple methods -- Part + PartRegistry, mostly getters/bounds/clone). The high fan-in isn't a symptom of the file doing too much; it's the natural result of Part/PartRegistry being the central domain data types every builder and operation touches, similar to a core model class in an app. Recommend closing this as 'investigated, not a defect' (same resolution as ARCH-4) rather than attempting a split -- there's no internal-cohesion problem to fix, and splitting a data model to reduce fan-in just moves the coupling around. Needs Scott's confirmation before closing since it reverses the original framing.
- [#2 2026-07-18T23:30:19Z session:cunning-chimera-0718] Investigated: high fan-in is expected — part.py is the central domain type (Part + PartRegistry), 237 lines / 17 cohesive methods, same resolution class as ARCH-4. Not a defect; closing.


## TASK-TCAD-ARCH-3 · cli.py monolith — #1 quality hotspot (1201 lines, 57 functions, 59/100); create_parser() alone 122 lines

```yaml
status: done
priority: medium
tags: [architecture]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-18T23:38:29Z'
session: electric-glaze-0717
links:
  commits:
  - 8d56ca6c9393a79cd4c218999fb954ab3625090c
notes_next: 3
```

cli.py monolith — #1 quality hotspot (1,260 lines, 58 functions); create_parser() alone 132 lines

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T05:05:22Z session:electric-glaze-0717] Numbers refreshed 2026-07-18 (were 1201/57/122 when filed) — this session's tiacad verify addition grew the file further, confirming the direction (still #1 hotspot, needs splitting), just updating the exact counts.
- [#2 2026-07-18T23:38:29Z session:cunning-chimera-0718] Split into tiacad_core/cli/ package: output.py + _common.py (shared helpers) + one module per subcommand (build/validate/info/validate_geometry/check/measure/verify/audit/watch/debug) + parser.py (argparse wiring). Largest file now 211 lines vs original 1329. __init__.py re-exports for backward compat; updated one test patch target (_measure_part_dimensions now resolved in cli.audit's namespace, not cli's re-export) since mock.patch targets where a name is looked up, not where it's re-exported. Verified: test_cli/ 33 passed, live python -m tiacad_core build/check/info/audit runs against examples/.


## TASK-TCAD-ARCH-4 · tiacad_core.visual vs tiacad_core.visualization overlap — no canonical-boundary decision documented

```yaml
status: done
priority: low
tags: [architecture]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-18T22:52:03Z'
session: electric-glaze-0717
links:
  commits:
  - 3fa989c89fd88d0c20381dc50f888167a9139751
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T22:52:03Z session:arctic-drizzle-0718] Investigated: real functional overlap (both render CadQuery parts to PNG via PyVista) but not ambiguous in practice — visual.trust_renderer is the sole production path (CLI tiacad debug/trust, debug_bundle.py); visualization.renderer.ModelRenderer has zero production callers, only 2 demo scripts + its own tests. Documented the canonical boundary in both __init__.py docstrings. Also surfaced (not removed): visual_debug.py is dead __main__-guarded example code with no callers anywhere — flagged for a future explicit removal decision, not deleted here.


## TASK-TCAD-ARCH-5 · OperationsBuilder dispatch — execute_operation() routes via 12-branch if/elif on op_type, not a registry

```yaml
status: done
priority: low
tags: [architecture]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-18T21:31:47Z'
session: electric-glaze-0717
links:
  commits:
  - 654d4bbbd42d24a1c1ce406e7bd2ca9b0e692328
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T21:31:47Z session:fuchsia-tint-0718] Replaced if/elif dispatch with a dict in OperationsBuilder.__init__


## TASK-TCAD-ARCH-6 · Parse orchestration hotspot — parse_pipeline.py's parse_tiacad_dict is 110 lines / depth 4 doing 6 distinct jobs

```yaml
status: done
priority: low
tags: [architecture]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-18T22:43:25Z'
session: electric-glaze-0717
links:
  commits:
  - 76eda96f2db9ef900a97b87f63db2c0fcf94c24d
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T22:43:25Z session:arctic-drizzle-0718] Split parse_tiacad_dict (110 lines/6 jobs) into _validate_and_extract_sections, _build_parts_registry, _apply_transforms_and_operations. parse_tiacad_dict now 65-line orchestrator. Full test_parser suite (727 tests) passes, no regressions.


## TASK-TCAD-ARCH-7 · Validation heuristic vs semantic — 5 of 9 assembly validation rule files still lean on bbox/bounds heuristics

```yaml
status: done
priority: low
tags: [validation]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-19T01:27:23Z'
session: electric-glaze-0717
links:
  references:
  - tiacad_core/validation/rules/hole_edge_proximity_rule.py
  commits:
  - f96112ae839376ac61269ed6c36fe3939241b978
notes_next: 5
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T23:27:10Z session:zatuhipi-0718] Scoped (zatuhipi-0718): confirmed 5 of 9 rule files in tiacad_core/validation/rules/ use bbox/bounds heuristics -- boolean_gaps_rule.py, bounding_box_rule.py, disconnected_parts_rule.py, feature_bounds_rule.py, hole_edge_proximity_rule.py (grep-verified bbox/bounding_box/get_bounds reference counts). Concrete example: hole_edge_proximity_rule.py's _estimate_hole_radius(bbox) infers a hole's radius from its axis-aligned bounding box rather than querying the actual BREP cylindrical face -- same class of heuristic-vs-actual-geometry gap that TCAD-VAL-5 already fixed for watertight checks (switched to BREP-level checks). A real fix means rewriting each of the 5 rules to query CadQuery/BREP face-level geometry instead of estimating from bbox -- real, non-trivial rework across 5 files, not a mechanical change. Priority/low is appropriate; needs design input on how much BREP-query infrastructure to build once vs. per-rule.
- [#2 2026-07-19T00:23:45Z session:volatile-glacier-0718] Web research validates the plan (2026-07-18, volatile-glacier-0718). Checked against installed cadquery==2.8.0 directly (python -c imports), not just docs.

  API findings:
  - Face.geomType() returns PLANE/CYLINDER/CONE/SPHERE/etc -- selecting "the cylindrical face" is public, one-line: face.geomType() == "CYLINDER" or selector string "%CYLINDER".
  - Face has NO public .radius() in 2.8.0 (verified: dir(Face) has no 'radius'). Getting a cylindrical face's radius via Face._geomAdaptor() -> raw OCCT Geom_Surface -> downcast to Geom_CylindricalSurface -> .Radius() works but leans on a `_`-prefixed CadQuery internal -- avoid.
  - Better public path (verified Edge.radius() exists in 2.8.0): get the face's circular boundary edges (face.edges() filtered by geomType()=="CIRCLE") and call edge.radius() on one of them. This is the pattern to use for hole_edge_proximity_rule.py's _estimate_hole_radius() replacement.

  Design validation: build123d (CadQuery's OCCT-based successor) solved this exact "avoid bbox, query real geometry" problem with a composable filter layer: part.faces().filter_by(GeomType.CYLINDER).filter_by(lambda f: f.radius == r). Independent confirmation that a small shared query-helper module (not per-rule ad hoc geometry math) is the standard shape of this fix, not a TiaCAD-specific idea.

  Performance: no evidence BREP face/edge queries themselves are a bottleneck in CadQuery. Known slowness is in tessellation and multi-part assembly constraint solving (github.com/CadQuery/cadquery issues #1868, #705), not topology/geometry queries -- and the 5 validation rules run per-part, not full-assembly solving, so this class of slowdown shouldn't apply. Worth one timing check against the largest example assembly once implemented, not a reason to design around preemptively.

  Recommended implementation: new tiacad_core/validation/brep_queries.py (or similar) with 2-3 helpers -- cylindrical_faces(solid), face_radius(face) implemented via boundary-edge .radius() not the private adaptor route -- shared across the 5 rule files (boolean_gaps_rule.py, bounding_box_rule.py, disconnected_parts_rule.py, feature_bounds_rule.py, hole_edge_proximity_rule.py). Still needs Scott's go-ahead to start, but the technical unknowns from note #1 (how much infra to build once vs per-rule, and whether the CadQuery API even supports this cleanly) are now resolved -- build the shared module.
- [#3 2026-07-19T00:57:00Z session:breezy-glacier-0718] Session breezy-glacier-0718: implemented the hole-radius fix only (1 of 5 files), scoped down after review -- the other 4 flagged files (boolean_gaps_rule, feature_bounds_rule, disconnected_parts_rule, bounding_box_rule) use bbox for legitimately bbox-shaped part-to-part spatial questions (gap distance, overlap, adjacency, overall size), not radius estimation. Converting those to real solid-solid BREP intersection would be a separate, much bigger, unresearched rework -- not the same class of fix as this one. Shipped: GeometryBackend.get_cylindrical_radius() (CadQueryBackend + MockBackend), used by hole_edge_proximity_rule.HoleEdgeProximityRule._get_hole_radius() with bbox fallback. Commit edf9453, NOT pushed. 7 new tests added (test_geometry_backends.py, test_assembly_validator.py), full 1984-test suite passes.
- [#4 2026-07-19T01:27:22Z session:breezy-glacier-0718] Session breezy-glacier-0718 (part 2, 'adult it'): completed the remaining 3 files -- boolean_gaps_rule, disconnected_parts_rule, feature_bounds_rule -- all genuinely had the same heuristic-vs-real gap as the hole-radius fix. bounding_box_rule (4th) confirmed correct as-is: pure size-sanity check, not a heuristic standing in for something more precise, left untouched. Added GeometryBackend.get_distance()/get_overflow_volume() (real via CadQuery Shape.distance()/.cut(), approximated in MockBackend). Caught and fixed a real correctness gap during implementation: bbox proximity/containment is a sound lower bound but not complete for non-convex parts (an L-shaped part's bbox includes its own empty notch) -- verified with concrete L-shape+notch fixtures that the naive 'only check real geometry when bbox already flags something' design would have silently missed connectivity/overflow errors in that notch. Also caught and fixed a 3x full-suite slowdown (210s->669s) from an unconditional real-query version; final version uses bbox as a sound fast-reject filter (skip real query when bbox already proves the answer) and lands at 196s, faster than pre-session baseline. Commit f96112a (stacked on edf9453 from part 1), NOT pushed. All 5 rule files from the original scope are now resolved -- closing this ticket.


## TASK-TCAD-ARCH-8 · parameter_resolver.py high coupling — 3rd-highest fan-in in repo; _check_cycles() mixes DFS+regex+error formatting (complexity 10, depth 6)

```yaml
status: done
priority: low
tags: [architecture]
created: '2026-07-18T02:33:07Z'
updated: '2026-07-18T23:43:49Z'
session: electric-glaze-0717
links:
  commits:
  - fb6d689252041f86b1b1c2c5c6db67b8bfb9e79b
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T21:36:39Z session:fuchsia-tint-0718] Partial progress (fb6d689): split _check_cycles into _extract_dependencies/_find_cycle/_check_cycles, resolving the complexity/depth complaint. Fan-in (3rd-highest importer count) is unaddressed — that's a coupling question needing a broader design decision, not a mechanical split.
- [#2 2026-07-18T23:43:49Z session:volatile-glacier-0718] Non-issue, same resolution class as ARCH-2/ARCH-4: 16 production importers are all parser/*_builder.py modules resolving YAML parameter expressions -- the shared domain function every builder needs, not accidental coupling. Complexity/depth already fixed via fb6d689 (_check_cycles split); reveal --check now clean except trivial Optional[]/line-length lint. No further action needed.


## TASK-TCAD-VAL-6 · CI 3.13 leg red: T0_torus.tiacad golden_mesh_hash mismatch (pre-existing, predates this session — confirmed failing on commit 0801822 from 2026-07-11 too). Newly-added branch protection (main) now requires this check, so it silently blocks PR merges until fixed. Root cause: 3.13 leg resolves requirements.txt floors fresh each run, so a CadQuery/OCP point release drifted the torus tessellation hash vs the committed golden_hashes.json baseline -- exactly the kernel-drift scenario test_determinism.py's docstring warns about. Fix: regenerate the torus entry with scripts/update_determinism_goldens.py from a real Python 3.13 env (review the diff -- should touch only T0_torus), or extend the requirements-lock.txt pinning (TCAD-VAL-3) to the 3.11/3.13 legs too so this class of drift can't recur silently.

```yaml
status: done
priority: high
tags: [ci, bug]
created: '2026-07-18T04:51:40Z'
updated: '2026-07-18T06:17:37Z'
session: electric-glaze-0717
links:
  commits:
  - 6bb3c45d783829f554e1c3db230e23e1f2022b21
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T06:17:37Z session:electric-glaze-0717] Fixed via canonical_mesh_hash - point-cloud fingerprint immune to parallel-tessellation triangle-connectivity nondeterminism. Verified on real CI (all 3 legs green).


## TASK-TCAD-VAL-7 · CI job reports failure: TEST_STATUS.json auto-commit-back-to-main step blocked by branch protection (GH006), even though real tests pass

```yaml
status: done
priority: high
tags: [ci, bug]
created: '2026-07-18T06:26:59Z'
updated: '2026-07-18T17:28:49Z'
session: electric-glaze-0717
links:
  commits:
  - a5750d4a3b4c572c8c0616f6539ea9aa9e1a170e
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T17:28:49Z session:electric-glaze-0717] Made TEST_STATUS.json auto-commit best-effort instead of job-fatal — branch protection can never let a same-run commit land, so this was a structural false-failure, not a real test regression. Verified: CI run 29653737936 all 3 legs green.


## TASK-TCAD-ARCH-9 · Remove dead visual_debug.py

```yaml
status: done
priority: low
tags: [cleanup]
created: '2026-07-18T23:26:06Z'
updated: '2026-07-18T23:32:21Z'
session: zatuhipi-0718
links:
  commits:
  - e918060760e369958be0be6cac5d5e33924e97d0
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-18T23:26:11Z session:zatuhipi-0718] Confirmed dead across two sessions (arctic-drizzle-0718, zatuhipi-0718): tiacad_core/visual/visual_debug.py has zero callers anywhere in the codebase (grep-verified), is __main__-guarded example code hardcoded to one demo, and is not imported by tiacad_core/visual/__init__.py's public surface. Safe to delete outright; not scoping-blocked like the other ARCH items -- just needs an explicit go-ahead since I didn't author it. One-line PR: git rm the file, confirm no import errors via a full parser test run.
- [#2 2026-07-18T23:32:21Z session:cunning-chimera-0718] Deleted visual_debug.py and its __init__.py re-export; confirmed zero external callers, full test suite (visual/parser/dag/geometry_backends) green after removal.


## TASK-TCAD-CON-1 · Constraint solver MVP — wrap cadquery.Assembly.constrain()/solve() instead of building from scratch

```yaml
status: done
priority: medium
tags: [feature, constraints]
created: '2026-07-19T01:52:47Z'
updated: '2026-07-19T02:28:22Z'
session: flux-lens-0718
depends_on: [TCAD-CON-2]
links:
  references:
  - ROADMAP.md
  commits:
  - 74100605905ff274e7604c4750b16f80263873ad
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T01:53:12Z session:flux-lens-0718] Investigation (session flux-lens-0718, 2026-07-18): CadQuery's Assembly.constrain()/.solve() is a real 6-DOF rigid-body geometric constraint solver (casadi+IPOPT, exact Hessian), already a transitive dependency (casadi==3.7.2 via cadquery-ocp) -- confirmed importable and correct in this repo's venv with zero new installs. Its constraint types (Plane, Point, Axis, PointInPlane, PointOnLine, Fixed/FixedPoint/FixedAxis/FixedRotation) map almost directly onto TiaCAD's flush/coaxial/offset/tangent vocabulary from ROADMAP.md. Verified live: a Plane constraint correctly placed a 5mm cube flush on a 10mm cube (Z=7.5 exactly, X/Y/rotation undisturbed) -- the exact ROADMAP worked example. Academic DOF-graph-reduction solvers and hand-rolled options (SolveSpace-style symbolic+Newton, FreeCAD's OndselSolver) were surveyed and rejected as unnecessary engineering for TiaCAD's assembly sizes -- CadQuery's face/edge-selector-based constraints also match TiaCAD's existing face_top/axis_z spatial-reference model more closely than mate-connector-based systems (Onshape/FreeCAD Assembly3) would.
- [#2 2026-07-19T01:53:16Z session:flux-lens-0718] MVP design: parse constraints: block into cq.Assembly.constrain() calls (reuse SpatialResolver's existing face/edge/axis resolution to get underlying OCCT shapes), call .solve() once per build, compile resulting Locations into the existing transform operation machinery (operations_builder.py/_execute_transform, transform_tracker.py). No DAG execution-model change needed -- matches ROADMAP's original MVP framing (compile constraints to transforms at build time), just reuses a tested solver instead of hand-written propagation. Two structural gaps to fill first: (1) Part has no persisted orientation state (part.py current_position is position-only) -- constraint math needs full pose in/out. (2) axis_x/y/z part-local refs in spatial_resolver.py always point along WORLD axes regardless of a part's actual rotation -- filed separately as TCAD-CON-2, a latent bug independent of this milestone but blocking for it. Known CadQuery solver rough edges (upstream GH issues): crash on .solve() with zero constraints (trivial guard), ambiguity bug with two overlapping planar constraints on same pair, repeated-solve angle drift under iterative/animation use (N/A here, TiaCAD solves once per build). None architecture-blocking. Revised effort estimate: ~2-4 weeks for MVP, down from ROADMAP's original 10-16 week from-scratch estimate. Not yet prioritized/started -- Scott has not committed to building this, this is scoping only.
- [#3 2026-07-19T02:28:22Z session:polar-drought-0718] MVP implemented: 'flush' and 'offset' constraint types, both via cq.Assembly.constrain()/.solve() ('Plane' kind). ConstraintBuilder (tiacad_core/parser/constraint_builder.py) resolves face refs via SpatialResolver/FACE_SELECTOR_MAP, builds an ad-hoc Assembly, solves, and bakes the result into parts via TransformTracker (consistent with TCAD-CON-2's orientation tracking). Wired into parse_pipeline.py after parts+operations build. 17 new tests in tiacad_core/tests/test_parser/test_constraint_builder.py, reproducing the exact ROADMAP.md worked example (Z=7.5) plus a rotation case, offset, inline face specs, and error paths. 'coaxial'/'tangent' deliberately deferred (schema-recognized, raise a clear not-yet-implemented error) since they need edge/axis-selector support this session didn't validate -- filed as TCAD-CON-3.


## TASK-TCAD-CON-2 · axis_x/y/z part-local spatial references always point along world axes, ignore part's actual rotation

```yaml
status: done
priority: low
tags: [bug, spatial-resolver]
created: '2026-07-19T01:53:01Z'
updated: '2026-07-19T02:15:50Z'
session: flux-lens-0718
links:
  commits:
  - 3dbc150e885f83c5fde5463c1f6d942b8cb230ba
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T01:53:21Z session:flux-lens-0718] Found during constraint-solver scoping (session flux-lens-0718, 2026-07-18): spatial_resolver.py's _resolve_part_local() handles axis_x/axis_y/axis_z by returning world X/Y/Z unit vectors through the part's bbox center, never consulting the part's actual applied rotation (Part has no persisted orientation state to consult -- see TCAD-CON-1 note #2). Currently latent because nothing rotates a part and then chains an axis_ reference off it in a way that would expose the discrepancy, but it will produce silently wrong results the moment (a) the constraint solver rotates a part and something downstream reads its axis_z, or (b) any existing manual rotate + axis_ chain that happens to rely on this today. Needs Part to track a real pose (position+orientation), then axis_* to derive from that pose rather than hardcoded world unit vectors.
- [#2 2026-07-19T02:15:50Z session:polar-drought-0718] Fixed by tracking current_orientation (3x3 rotation matrix) on Part/TransformTracker, accumulated across rotate transforms and inline part rotate:, applied in SpatialResolver._resolve_part_local for axis_x/y/z. Regression tests in tiacad_core/tests/test_part_orientation.py.


## TASK-TCAD-CON-3 · Implement coaxial/tangent constraints

```yaml
status: done
priority: low
tags: [feature, constraints]
created: '2026-07-19T02:28:15Z'
updated: '2026-07-19T02:56:31Z'
session: polar-drought-0718
depends_on: [TCAD-CON-1]
links:
  commits:
  - 2f805db3ba61edf1e70b1b41c5defde4dd205d55
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T02:56:31Z session:maritime-blizzard-0718] Implemented coaxial (Axis+Point on edges via part@edges@selector, validated empirically that CadQuery's Assembly._query grammar already supports edges). tangent split out as follow-up — needs radius-aware offset math.


## TASK-TCAD-1 · Implement tangent constraint (radius-aware offset)

```yaml
status: done
priority: low
tags: [feature, constraints]
created: '2026-07-19T02:56:31Z'
updated: '2026-07-19T04:18:43Z'
session: maritime-blizzard-0718
parent: TCAD-CON-3
links:
  commits:
  - a1cee056bbe2d26f9c052b51750b94a6eca67ca8
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T04:18:43Z session:molten-ultimatum-0718] Implemented via direct radius measurement (no CadQuery solve) rather than PointInPlane solve — see constraint_builder.py module docstring


## TASK-TCAD-2 · Extend trust-render world_position to remaining rules: ParameterSanityRule, MissingPositionRule, UnusedPartsRule, BoundingBoxRule

```yaml
status: done
priority: low
tags: [trust-render, validation]
created: '2026-07-19T06:59:16Z'
updated: '2026-07-19T08:03:16Z'
session: earthly-unicorn-0718
links:
  references:
  - docs/developer/MODEL_VALIDATION.md
  commits:
  - 2dc9e4b585cf0fb630cf99d90a4fc3771a063e5e
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T08:03:16Z session:sapphire-stone-0719] Shipped world_position for the 2 rules that fit (MissingPositionRule, BoundingBoxRule). ParameterSanityRule and UnusedPartsRule excluded — see MODEL_VALIDATION.md item 6 and TCAD-VAL-8.


## TASK-TCAD-CON-4 · Constraint contradiction validation — detect conflicting constraints before .solve() fails opaquely

```yaml
status: done
priority: low
tags: [constraints]
created: '2026-07-19T07:53:52Z'
updated: '2026-07-19T09:01:42Z'
session: sapphire-stone-0719
links:
  references:
  - KNOWN_LIMITATIONS.md
  commits:
  - 4435ea8c37b8a7ed4ba358c54b929e9553ed9196
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T09:01:42Z session:garnet-gem-0719] Plane-conflict pre-solve check shipped; ROADMAP.md + VALIDATION_STRENGTHENING.md updated


## TASK-TCAD-CON-5 · ModelGraph/DAG integration for constraints — currently a standalone post-operations pass, not real DAG edges

```yaml
status: done
priority: low
tags: [constraints, architecture]
created: '2026-07-19T07:53:53Z'
updated: '2026-07-19T19:49:11Z'
session: sapphire-stone-0719
links:
  references:
  - KNOWN_LIMITATIONS.md
  commits:
  - 4ce3527fc05b29b4a98f25f71852fbb7eb0a1332
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T19:49:11Z session:umber-gem-0719] Constraints are now ModelGraph nodes/edges; watch skips re-solve when nothing constraint-relevant changed. Per-constraint partitioning left explicitly out of scope (no perf need).


## TASK-TCAD-VAL-8 · UnusedPartsRule doesn't check per-part usage — stub since initial commit, only checks for missing export: section

```yaml
status: done
priority: medium
tags: [validation, bug]
created: '2026-07-19T08:02:29Z'
updated: '2026-07-19T08:35:22Z'
session: sapphire-stone-0719
links:
  commits:
  - d6d11ba6f03520c36846183c4f25eedbbe1f5a8a
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T08:35:22Z session:whispered-demon-0719] Fixed real per-part/per-operation usage detection; also fixed a shared dict-vs-attribute bug in MissingPositionRule/_get_used_parts/_get_exported_parts and restored dropped export.parts parsing. See docs/developer/MODEL_VALIDATION.md item 6.


## TASK-TCAD-CON-6 · tiacad watch silently dropped constraints: entirely (IncrementalBuilder has no constraints_spec, watcher.py never called ConstraintBuilder)

```yaml
status: done
priority: high
tags: [constraints, watch, bug]
created: '2026-07-19T09:11:38Z'
updated: '2026-07-19T09:11:49Z'
session: garnet-gem-0719
links:
  commits:
  - 10b8c2cdd0e4a97bf148b7f616822c2bc0533e10
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T09:11:49Z session:garnet-gem-0719] Fixed: constraints now re-solved every watched rebuild; see KNOWN_LIMITATIONS.md #1 and ROADMAP.md


## TASK-TCAD-3 · Add examples/validation model exercising constraints: with an expect: block

```yaml
status: done
priority: low
tags: [constraints, examples]
created: '2026-07-19T19:21:16Z'
updated: '2026-07-19T19:21:27Z'
session: umber-gem-0719
links:
  commits:
  - c822b2c8d7a3ecb4bf59ec838ead2e6b47463e78
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T19:21:27Z session:umber-gem-0719] Added T4_constraint_flush.tiacad (ROADMAP.md worked example) + golden hash


## TASK-TCAD-CON-7 · tiacad-schema.json: tangent constraint schema is stale/incomplete — still says 'reserved for a future revision, not yet implemented' despite shipping, and doesn't declare tangent's actual face/edge fields (schema silently accepts malformed tangent specs)

```yaml
status: done
priority: high
tags: [schema, constraints]
created: '2026-07-19T20:39:51Z'
updated: '2026-07-19T21:36:14Z'
session: astral-sun-0719
links:
  commits:
  - f2ed0fc3687a81a187820387dba75550ced8e931
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T21:36:14Z session:astral-sun-0719] Fixed stale tangent schema text + added face/edge field declarations; added TestConstraintSchema coverage (flush/tangent/unknown-type).


## TASK-TCAD-CON-8 · Dead 'reserved for future revision' error branch in ConstraintBuilder._parse_constraint — RESERVED_CONSTRAINT_TYPES is now empty (tangent shipped) but branch still exists, printing empty list on unknown-type errors

```yaml
status: done
priority: low
tags: [cleanup, constraints]
created: '2026-07-19T20:39:51Z'
updated: '2026-07-19T21:38:52Z'
session: astral-sun-0719
links:
  commits:
  - 730556833b29d865eab93a7db36bbb3fe4600ffa
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T21:38:52Z session:astral-sun-0719] Resolved together with TCAD-CON-9: RESERVED_CONSTRAINT_TYPES is now populated (parallel/perpendicular/angle/symmetric), so the branch is live again instead of dead.


## TASK-TCAD-CON-9 · No angular/parallel/perpendicular/symmetric constraint family, and not even scoped as reserved — RESERVED_CONSTRAINT_TYPES is empty so requesting type: parallel errors as unknown rather than planned

```yaml
status: done
priority: low
tags: [constraints, scoping]
created: '2026-07-19T20:39:51Z'
updated: '2026-07-19T21:38:52Z'
session: astral-sun-0719
links:
  commits:
  - 730556833b29d865eab93a7db36bbb3fe4600ffa
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T21:38:52Z session:astral-sun-0719] Named+reserved parallel/perpendicular/angle/symmetric in constraint_builder.py and schema enum; added test_reserved_type_raises_distinct_error; documented in KNOWN_LIMITATIONS.md #1.


## TASK-TCAD-VAL-9 · CLI command entrypoints mostly untested — cmd_build (primary user path: parse->export->stats), cmd_watch, cmd_info, cmd_check, cmd_validate/cmd_validate_geometry have no direct tests

```yaml
status: done
priority: high
tags: [testing, cli]
created: '2026-07-19T20:39:51Z'
updated: '2026-07-19T22:11:36Z'
session: astral-sun-0719
links:
  commits:
  - 4b4d28b38f37184ec9bbe5611bc9493e1fc51bdc
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T22:11:36Z session:astral-sun-0719] Added test_cli_build/info/check/validate/validate_geometry/watch.py (29 tests). cmd_watch tested via mocked FileWatcher since the real loop blocks on a filesystem observer; test_dag/test_watcher.py already covers FileWatcher/IncrementalBuilder directly.


## TASK-TCAD-VAL-10 · Confidence-ladder validation corpus covers only flush constraint — no oracle-backed Tier example for offset/coaxial/tangent; tangent is highest-risk since it bypasses CadQuery's solver with hand-rolled geometry

```yaml
status: done
priority: high
tags: [testing, constraints]
created: '2026-07-19T20:39:51Z'
updated: '2026-07-19T21:57:39Z'
session: astral-sun-0719
links:
  commits:
  - c1c28a26fc1aa1eb89740f78c4634c6539623afe
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T21:57:39Z session:astral-sun-0719] Added T4_constraint_offset/coaxial/tangent.tiacad to examples/validation/, all with expect: oracle contracts, discovered by test_embedded_contracts.py's auto-discovery. Golden hashes regenerated. Also surfaced and filed TCAD-CON-10 (flush/offset arbitrary in-plane rotation for some size ratios).


## TASK-TCAD-VAL-11 · No integration test for constraints -> DAG incremental build -> export in the normal (non-watch) cmd_build pipeline — only watch mode is covered, and build/watch use separately-patched code paths (root cause of a prior watch-mode constraint bug)

```yaml
status: done
priority: high
tags: [testing, constraints, dag]
created: '2026-07-19T20:39:51Z'
updated: '2026-07-19T21:41:02Z'
session: astral-sun-0719
links:
  commits:
  - 1e9bd8fda91c5734c0d284bba9986a731b297849
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T21:41:02Z session:astral-sun-0719] Added TestConstraintsIntegration in test_tiacad_parser.py: multi-constraint (flush+offset) full-pipeline test via parse_string, and parse_file->export_stl->trimesh bbox check. Verified both fail when constraint application is disabled (non-vacuous).


## TASK-TCAD-VAL-12 · Tier-5 negative-input corpus has no malformed/contradictory constraint case, despite TCAD-CON-4's contradiction detector being unit-tested only in isolation

```yaml
status: done
priority: medium
tags: [testing, constraints]
created: '2026-07-19T20:39:51Z'
updated: '2026-07-19T22:05:21Z'
session: astral-sun-0719
links:
  commits:
  - 41b84acf55e1d1ccf3c3031d66a06993780a750b
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-19T22:05:21Z session:astral-sun-0719] Added N7_contradictory_constraints.tiacad + TestContradictoryConstraints, folded into cross-cutting typed-error sweep. Also found and fixed a real bug while doing this: ConstraintBuilderError subclassed bare Exception instead of TiaCADError like every sibling builder error — fixed.


## TASK-TCAD-CON-10 · flush/offset constraint solve can converge to an arbitrary in-plane rotation for certain moving-part/reference-size combinations (e.g. 20x20x2 surface + 4x4x4 mount), inflating the AABB and misaligning non-square parts, even though the physical position/gap is still correct — CadQuery's Plane constraint kind leaves rotation-about-normal unconstrained and IPOPT doesn't reliably land on zero. Discovered building the TCAD-VAL-10 offset validation example (20/4 size ratio triggered it; 10/5 and 12/4 did not).

```yaml
status: done
priority: medium
tags: [constraints, solver, bug]
created: '2026-07-19T21:57:11Z'
updated: '2026-07-20T01:18:03Z'
session: astral-sun-0719
links:
  commits:
  - 3d02925a8a43310688dbdbf4e0d5290c929a7365
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T01:18:03Z session:icy-elysium-0719] Fixed: swing-twist post-solve correction in constraint_builder.py's _flush_swing_location; root cause was CadQuery's Plane constraint leaving rotation-about-normal exactly unconstrained + IPOPT's fixed nonzero seed. See KNOWN_LIMITATIONS.md section 1.


## TASK-TCAD-CON-11 · Multi-face flush/offset coupling on same moving part: currently rejected, not solved (coupled least-squares rotation fit needed)

```yaml
status: done
priority: low
tags: [constraints, solver]
created: '2026-07-20T02:04:14Z'
updated: '2026-07-20T23:45:35Z'
session: kojucese-0719
links:
  references:
  - KNOWN_LIMITATIONS.md
  commits:
  - c540d48c104cf2c257716aa4f75113eb98cbdabe
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T23:45:35Z session:icy-leviathan-0720] Solved the common shape: two mutually-opposite flush/offset faces against two independently-fixed references, via _multi_face_swing_location (reuses TCAD-CON-10's shortest-arc shortcut) plus a position-consistency check. 3+ faces or non-opposite face pairs remain rejected (no reproduced use case for general coupled multi-axis fitting). 4 new regression tests, KNOWN_LIMITATIONS.md updated.


## TASK-TCAD-FIN-1 · Localized 'near'/radius edge selector for blend fillets on curved-surface boss seams

```yaml
status: done
priority: low
tags: [finishing, selector, backlog]
created: '2026-07-20T03:40:55Z'
updated: '2026-12-11T01:38:50Z'
session: revealed-dimension-0719
links:
  references:
  - KNOWN_LIMITATIONS.md
  commits:
  - be8f76e151e2a5077ab65a2aba322c017ca8cafc
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T01:08:54Z session:rainy-isobar-1208] 2026-12-10: prototype of a name-based selector, edges=where(a, b) (edges on both pieces' surfaces, minus shared flush edges), picked the intended edges in 6/6 cases without a near/radius point. Details and untested cases: docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md (step B). Not yet accepted by Scott.
- [#2 2026-12-11T01:38:50Z session:rainy-isobar-1208] Superseded by where(a, b) (spec section 10): seams picked by the pieces that make them, incl. curved boss and saddle seams; no point/radius selector needed.


## TASK-TCAD-VAL-13 · check/audit CLI 'W x H x D' table swaps H and D columns vs box primitive's width/height/depth axis convention

```yaml
status: done
priority: high
tags: [bug]
created: '2026-07-20T21:03:00Z'
updated: '2026-07-20T21:50:44Z'
session: cerulean-gradient-0720
links:
  commits:
  - b8ca20204e985a103c96665d422766fc672d0a4f
notes_next: 2
```

get_dimensions() in tiacad_core/testing/dimensions.py:87-91 labels Y-extent as 'height' and Z-extent as 'depth', but the box primitive (cadquery_backend.py:31-33, create_box) maps width->X, depth->Y, height->Z per docs/user/YAML_REFERENCE.md. Result: 'tiacad check'/'tiacad audit' print H and D swapped relative to the part's own declared width/height/depth parameters. Confirmed via a box with height=100,depth=6 (intending tall/thin) printing as '100.0 x 6.0 x 100.0' (H and D reversed). Only affects check/audit's human-readable table -- debug bundle's geometry_summary.py uses raw bbox arrays, not this labeling, so it's unaffected. Fix get_dimensions to use the same X/Y/Z->width/depth/height convention as create_box.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T21:50:44Z session:descending-protostar-0720] Fixed axis mapping in get_dimensions(); tests updated and repro verified


## TASK-TCAD-UX-7 · tiacad render computes validation issues (for PNG annotation) but never prints them to console

```yaml
status: done
priority: medium
tags: [usability]
created: '2026-07-20T21:03:00Z'
updated: '2026-07-20T21:55:03Z'
session: cerulean-gradient-0720
links:
  commits:
  - 7868cda1a72ceee115b7d85d8a6a9c5240198776
notes_next: 2
```

cli/render.py:29 runs AssemblyValidator().validate_document(doc) and passes issues into render_trust() purely for image annotation -- but cmd_render never prints a validation summary line the way 'tiacad debug' does ("Validation failed: N errors, N warnings"). Verified by building a model where a difference operation's subtract tool was mispositioned (removed 0mm^3): 'tiacad render' printed only '✓ Trust render written to ...' with no indication anything was wrong; the only signal was a subtle color change on a small crosshair marker in the PNG, easy to miss. Since render.py already computes 'issues', it should print the same summary debug.py does (or a one-line variant) so a caller isn't silently handed a picture of a failed build.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T21:55:03Z session:descending-protostar-0720] render now prints validation pass/fail summary, matching debug's output


## TASK-TCAD-API-2 · boolean 'operation: difference' requires field 'subtract:' -- accept 'subtract'/'cut' as operation-name aliases

```yaml
status: done
priority: low
tags: [dx]
created: '2026-07-20T21:03:00Z'
updated: '2026-07-20T21:56:05Z'
session: cerulean-gradient-0720
links:
  commits:
  - 4eb8f0b8a9cb5dbf0b14f400106cb839f805c7eb
notes_next: 2
```

The natural guess from common CAD vocabulary is 'operation: subtract' with a 'tool:' field; actual required shape is 'operation: difference' with 'base:'+'subtract: [...]' (boolean_builder.py:238-452). The operation-name (difference) not matching its own operand field name (subtract) costs an extra failed round-trip for anyone (human or agent) guessing from standard terminology. Accept 'subtract'/'cut' as aliases for 'difference' at the operation-type level.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T21:56:05Z session:descending-protostar-0720] subtract/cut now accepted as difference aliases


## TASK-TCAD-UX-8 · translate 'to: {from: X}' requires explicit offset even for zero-offset moves -- default missing offset to [0,0,0]

```yaml
status: done
priority: low
tags: [dx]
created: '2026-07-20T21:03:00Z'
updated: '2026-07-20T21:57:08Z'
session: cerulean-gradient-0720
links:
  commits:
  - c7acdf4cbe0494d0c2121fba6322bb20517d8dfe
notes_next: 2
```

Omitting 'offset:' under a derived reference ({from: part.anchor}) errors with "Derived reference must have both 'from' and 'offset' keys" instead of defaulting to [0,0,0]. This is a needless failure on the most common case (move a part flush to a reference point, no additional offset).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T21:57:08Z session:descending-protostar-0720] offset now defaults to [0,0,0] when omitted from a derived reference


## TASK-TCAD-UX-9 · add a constraints: (flush/offset/coaxial/tangent) example to the main examples/ gallery

```yaml
status: done
priority: low
tags: [docs]
created: '2026-07-20T21:03:00Z'
updated: '2026-07-20T22:02:59Z'
session: cerulean-gradient-0720
links:
  commits:
  - 90963e1fe8edc86274a89b2dc5ea0d41c39c0369
notes_next: 2
```

The constraint solver shipped 2026-07-19 but its only working examples live in examples/validation/*.tiacad (test-corpus files, .tiacad extension, heavily annotated for internal verification, not a teaching example) -- not discoverable via examples/*.yaml. Since constraints are now the preferred way to position assembly parts (KNOWN_LIMITATIONS.md #5), add a plain examples/*.yaml demo.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T22:02:59Z session:descending-protostar-0720] 4 single-concept example files added, verified via check + render + visual inspection; combined-file attempt surfaced TCAD-CON-12


## TASK-TCAD-CON-12 · Multiple independent constraint groups in one document corrupt each other's geometry (solve() only locks first group's reference)

```yaml
status: done
priority: high
tags: [bug, constraints]
created: '2026-07-20T22:01:07Z'
updated: '2026-07-20T22:29:54Z'
session: descending-protostar-0720
links:
  commits:
  - f76f74a283c50be269a8482b54a297d6cedeee5e
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-07-20T22:01:24Z session:descending-protostar-0720] Repro: two independent flush groups in one document (a1/a2 flush + b1/b2 flush) -- b1/b2's bounding box comes out non-round (21.0x6.6x21.0 instead of declared 20x5x20). Root cause: apply_constraints() in constraint_builder.py builds one shared cq.Assembly() across every constraint entry in the file and calls a single assembly.solve() -- CadQuery locks only the first-referenced part globally as the fixed anchor, not one anchor per disjoint constraint component, so every subsequent group's reference part is left as a free body in IPOPT's joint optimization and gets silently perturbed. Single-constraint-per-document files (the existing T4_constraint_*.tiacad corpus) are unaffected -- this only triggers with 2+ constraint entries whose part sets don't overlap. Fix needs per-connected-component partitioning: group constraints by shared parts (union-find), solve each component in its own cq.Assembly(). Verified via /tmp/test_two_flush.yaml and /tmp/test_three_flush.yaml during TCAD-UX-9 example-writing work (not committed, reproducible from this note).
- [#2 2026-07-20T22:29:54Z session:icy-leviathan-0720] Fixed via per-connected-component partitioning: constraints grouped by shared part (union-find), each component solved in its own cq.Assembly(). Regression test added, KNOWN_LIMITATIONS.md updated.


## TASK-TCAD-BUG-1 · python -m tiacad_core.cli fails (no __main__.py); tiacad console script not runnable in dev venv

```yaml
status: rejected
priority: medium
effort: 30m
tags: [cli, dx]
created: '2026-08-02T18:26:21Z'
updated: '2026-08-02T18:29:57Z'
session: luminous-shade-0802
links:
  references:
  - docs/developer/CASE_STUDY_MODELING_AN_EGG.md
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T18:29:02Z session:luminous-shade-0802] starting: add __main__.py, fix console script install
- [#2 2026-08-02T18:29:57Z session:luminous-shade-0802] False positive: ./tiacad and 'python -m tiacad_core' both work perfectly with plain system python3, no venv/install needed. I had guessed 'python -m tiacad_core.cli' (wrong module -- __main__.py lives at tiacad_core/__main__.py, not tiacad_core/cli/__main__.py) and 'poetry run tiacad' (project doesn't use poetry) instead of checking CLI.md's documented Installation section first. Not a TiaCAD defect -- my own process error in the prior session. Corrected in CASE_STUDY_MODELING_AN_EGG.md.


## TASK-TCAD-BUG-2 · No lint for parameters: declared but never referenced via ${...} -- silently ships fake-parametric files

```yaml
status: done
priority: medium
effort: 2h
tags: [validation, parameters]
created: '2026-08-02T18:26:21Z'
updated: '2026-08-02T18:49:45Z'
session: luminous-shade-0802
links:
  references:
  - docs/developer/CASE_STUDY_MODELING_AN_EGG.md
  commits:
  - 327d7ef778f625e28aecfa1f185c881d7918b0fa
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T18:37:45Z session:luminous-shade-0802] starting: add unused-parameter check
- [#2 2026-08-02T18:47:49Z session:luminous-shade-0802] Fixed: new UnusedParametersRule (tiacad_core/validation/rules/unused_parameters_rule.py) scans raw yaml_string for ${...} spans and warns on any declared parameter never referenced -- correctly treats reference from within another parameter's own formula as legitimate use. Wired into AssemblyValidator. Confirmed on egg.yaml (flags length/max_diameter/blunt_fraction as designed) and clean on bottle_revolve.yaml. Running against all 91 committed examples found 8 pre-existing files with genuinely dead parameters -- filed as TCAD-BUG-5 follow-on. New test in test_assembly_validator.py, all 50 validation tests pass. Code uncommitted pending user approval.
- [#3 2026-08-02T18:49:45Z session:luminous-shade-0802] Committed in 327d7ef


## TASK-TCAD-BUG-3 · tiacad build/validate never check mesh watertightness -- degenerate revolve apex (r=0 tip) silently exports non-manifold STL

```yaml
status: done
priority: high
effort: 3h
tags: [validation, revolve, stl]
created: '2026-08-02T18:26:21Z'
updated: '2026-08-02T18:49:45Z'
session: luminous-shade-0802
links:
  references:
  - docs/developer/CASE_STUDY_MODELING_AN_EGG.md
  commits:
  - 327d7ef778f625e28aecfa1f185c881d7918b0fa
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T18:30:27Z session:luminous-shade-0802] starting: wire watertightness check into tiacad build
- [#2 2026-08-02T18:33:57Z session:luminous-shade-0802] Fixed: tiacad build now runs a best-effort trimesh watertightness check after .stl export and warns (never fails) on non-manifold meshes. See KNOWN_LIMITATIONS.md #19 and docs/developer/CASE_STUDY_MODELING_AN_EGG.md #3. Code changes uncommitted pending user approval (tiacad_core/cli/build.py + new tests in test_cli_build.py, both passing).
- [#3 2026-08-02T18:49:45Z session:luminous-shade-0802] Committed in 327d7ef


## TASK-TCAD-DSL-1 · Sketch DSL has no arc/ellipse/spline primitive -- curved profiles must be hand-faceted outside TiaCAD

```yaml
status: done
priority: medium
effort: 1d
tags: [sketch, revolve, feature]
created: '2026-08-02T18:26:22Z'
updated: '2026-08-02T19:16:20Z'
session: luminous-shade-0802
links:
  references:
  - docs/developer/CASE_STUDY_MODELING_AN_EGG.md
  - KNOWN_LIMITATIONS.md
  commits:
  - 47a5fb57ebb13889d25b2a054f9a583d98dcd125
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T18:49:53Z session:luminous-shade-0802] starting: add Arc2D/Ellipse2D/Spline2D shape types to sketch DSL
- [#2 2026-08-02T19:15:24Z session:luminous-shade-0802] Shipped Ellipse2D (standalone) and Path2D (line/arc segments) -- both verified exact against analytic areas and confirmed watertight through revolve/extrude. New example: examples/curved_vase.yaml. spline and ellipse_arc segments were attempted but both hit real, reproducible geometry defects (non-watertight solid; cusp-tangent instead of rounded cap) and were deliberately not shipped -- filed as follow-on TCAD-DSL-2. Full detail in KNOWN_LIMITATIONS.md #18 and docs/developer/CASE_STUDY_MODELING_AN_EGG.md. Tests: tiacad_core/tests/test_sketch.py (TestEllipse2D, TestPath2D), tiacad_core/tests/test_parser/test_sketch_builder_curves.py (new file). All passing. Code uncommitted pending user approval.
- [#3 2026-08-02T19:16:20Z session:luminous-shade-0802] Committed in 47a5fb5


## TASK-TCAD-BUG-4 · Sketch-only designs require a placeholder part that permanently generates 2 spurious dead-work warnings

```yaml
status: done
priority: low
effort: 1h
tags: [validation, sketch, noise]
created: '2026-08-02T18:27:01Z'
updated: '2026-08-02T18:49:45Z'
session: luminous-shade-0802
links:
  references:
  - docs/developer/CASE_STUDY_MODELING_AN_EGG.md
  commits:
  - 327d7ef778f625e28aecfa1f185c881d7918b0fa
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T18:34:05Z session:luminous-shade-0802] starting: suppress dead-work warning for documented _placeholder convention
- [#2 2026-08-02T18:36:59Z session:luminous-shade-0802] Fixed: UnusedPartsRule and MissingPositionRule now skip leading-underscore part names (_placeholder, _dummy), the documented sketch-only-design convention. Confirmed 0 warnings on examples/egg.yaml (was 2) and 16 other placeholder-using examples; genuine unrelated warnings (e.g. text_simple.yaml's disconnected-groups) still fire correctly. New test in test_assembly_validator.py, all 34 tests pass. Code uncommitted pending user approval.
- [#3 2026-08-02T18:49:45Z session:luminous-shade-0802] Committed in 327d7ef


## TASK-TCAD-BUG-5 · Triage 8 pre-existing example files with dead (unreferenced) parameters, found by new UnusedParametersRule

```yaml
status: done
priority: low
effort: 1h
tags: [parameters, examples, cleanup]
created: '2026-08-02T18:47:43Z'
updated: '2026-08-02T19:31:51Z'
session: luminous-shade-0802
links:
  references:
  - docs/developer/CASE_STUDY_MODELING_AN_EGG.md
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T19:31:51Z session:airless-antimatter-0802] All 8 files triaged and fixed: lego_brick_2x1/3x1 (dead inner_post_* params, superseded by connection_tube_* — deleted), week5_assembly (dead gear_spacing, single gear no pattern — deleted), pcb_standoff_assembly.yaml + trust/ copy (plate_top_z/standoff_height wired into standoff_center_z/pcb_center_z expressions, same numeric result), formats_demo.yaml (corner_radius wired into fillet radius), thing38359_inside.yaml (overall_height wired into polygon points). Verified: 0 remaining unused-param warnings, all expect: contracts still pass, test_assembly_validator.py 35/35 green. Filed TCAD-4 for an unrelated pre-existing non-watertight formats_demo.yaml export found during verification.


## TASK-TCAD-DSL-2 · ellipse_arc/spline as Path2D segments: both attempted, both hit real geometry defects, not shipped

```yaml
status: done
priority: medium
owner: unassigned
effort: 4h
tags: [sketch, revolve, ellipse, spline]
created: '2026-08-02T19:15:16Z'
updated: '2026-08-02T20:31:58Z'
session: luminous-shade-0802
links:
  references:
  - docs/developer/CASE_STUDY_MODELING_AN_EGG.md
  - KNOWN_LIMITATIONS.md
  commits:
  - 75e2d8959aafb93fa1d9d2d4eac0db378b64b990
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T19:16:20Z session:luminous-shade-0802] Blocked on: (a) correct angle1/angle2/sense derivation for ellipse_arc so composed arcs meet the axis perpendicular like a real ellipsoid cap; (b) root-causing why spline mixed with other Path2D segment types produces a non-watertight solid. Both need dedicated investigation time, not a quick fix.
- [#2 2026-08-02T19:16:31Z session:luminous-shade-0802] Correcting status: this is unscoped future work with no forcing use case, matching TCAD-BUG-5/TCAD-FIN-1/TCAD-API-1 convention -- not blocked on anyone, so 'held' was the wrong status, not 'blocked'. Re-filed as backlog.
- [#3 2026-08-02T20:31:58Z session:cunning-throne-0802] Both blockers misdiagnosed: 'spline non-watertight' = pre-existing axis-apex artifact (#19), unrelated to spline; ellipse_arc angle1/angle2/sense worked on first straightforward attempt. Shipped both segment types + examples/ellipsoid_egg.yaml demo.


## TASK-TCAD-4 · formats_demo.yaml exports non-watertight mesh (fillet on box, pre-existing)

```yaml
status: done
priority: low
effort: 30m
tags: [bug, examples, watertightness]
created: '2026-08-02T19:31:44Z'
updated: '2026-08-02T19:43:43Z'
session: airless-antimatter-0802
links:
  references:
  - examples/formats_demo.yaml
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-08-02T19:43:43Z session:airless-antimatter-0802] Root-caused: filleting all 12 edges of a box builds a valid OCCT solid but exports a non-watertight STL (9 fragments) regardless of tessellation tolerance/radius -- upstream CadQuery/OCCT tessellation limitation at corner seams, not a tiacad bug. Confirmed via BRepCheck_Analyzer (solid valid) and swept tolerance/radius (crack persists at every setting tried). Fixed formats_demo.yaml by changing edges: all -> edges: {parallel_to: Z} (vertical edges only), which tessellates cleanly. Documented as KNOWN_LIMITATIONS.md #22.


## TASK-TCAD-UX-10 · Flow-style YAML with ${...} fails with an unhelpful parse error (parameters: {width: ${w}}, origin: [${x}, ...])

```yaml
status: done
priority: low
effort: 2h
tags: [dx, yaml]
created: '2026-10-16T18:29:13Z'
updated: '2026-10-16T20:55:23Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/sticker_bin.yaml
  commits:
  - 5e2c71b5a951210e8bde8b1f0b0150a6997e36dd
notes_next: 5
```

Found modeling the sticker-drawer bin. Inline mappings/sequences containing ${param} are invalid YAML because '{' opens a flow mapping, and the error ('expected , or } but got {') never mentions ${}. Options: pre-quote ${...} spans before yaml.safe_load, or catch the parse error and add a hint to use block style. Repro: parameters: {width: ${a}, depth: 5, height: 5} on a box part.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T18:35:30Z session:turbo-nexus-1016] Correction after reading YAML_REFERENCE: docs quote every template ('${w}') and quoted flow-style works (tested). Real gap is only the error text and that the docs never state why quoting is needed; KNOWN_LIMITATIONS #16 covers the -${expr} case. Fix = hint in the parse error + one sentence in YAML_REFERENCE Parameters.
- [#2 2026-10-16T19:25:23Z session:turbo-nexus-1016] Docs half done 2026-10-16: YAML_REFERENCE.md Parameters now has 'Quoting ${...} in inline YAML' (and the Document Structure block says parts is required unless imports). Remaining: the parse-error hint in code.
- [#3 2026-10-16T20:39:27Z session:cobalt-flash-1016] Started by mistake in turbo/cobalt session 2026-10-16 (command interrupted); no work done. Docs half already shipped (YAML_REFERENCE 'Quoting ${...}').
- [#4 2026-10-16T20:55:23Z session:babewugo-1016] Parse-error hint added in yaml_with_lines.py; docs half shipped earlier. 5 tests.


## TASK-TCAD-UX-11 · Add a section/probe CLI command (e.g. tiacad section FILE --plane y=79.5) reporting wall/floor/slot thicknesses

```yaml
status: done
priority: low
effort: 1d
tags: [cli, validation]
created: '2026-10-16T18:29:14Z'
updated: '2026-10-16T20:15:17Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/sticker_bin.yaml
  commits:
  - 0ec2a88e5fe9859a3fe8cc0a8e143f7bdff72fa5
notes_next: 2
```

Verifying wall (1.6), slot skin (0.8), floor (2.0) and cutout height on the sticker bin required hand-slicing the STL with trimesh; its ray queries failed without rtree. check only reports bbox+volume per part and measure works between named references. A section command that lists material intervals along an axis line or plane would make thin-feature verification routine.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T20:15:17Z session:cobalt-flash-1016] tiacad section --plane/--line; verified 0.8 skin/1.6 wall/2.0 floor/14 cutout on sticker_bin; 26 tests


## TASK-TCAD-UX-12 · Trust render: add depth cues/cross-section view; anchor markers clutter; PNG lands next to the input YAML

```yaml
status: done
priority: low
effort: 1d
tags: [render, dx]
created: '2026-10-16T18:29:16Z'
updated: '2026-10-16T19:33:04Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/sticker_bin_trust.png
  commits:
  - b2fd9abbfc5882ef5fd1dd860aa8b135ed41a892
notes_next: 4
```

Flat shading makes the Top/Bottom views of an open box a solid rectangle (cavity invisible). Wants a section view and/or light shading. Anchor crosshairs dominate small parts. Default output writes <stem>_trust.png into the source directory (dropped 3 PNGs into examples/); consider a build-output dir or documenting -o.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T18:53:08Z session:turbo-nexus-1016] Correction: the crosshair markers are validation-issue markers (orange=warning, blue=info), NOT anchors; the 4 warnings on the sticker bin are false positives (filed as the VAL task). Implemented: (1) depth-shaded ortho panels (darker = farther, floor 55%), (2) render --section AXIS=VALUE: capped cutaway, cap = slice + vtkContourTriangulator (vtkClipClosedSurface mis-fills concave U profiles; cap areas verified exact vs hand calc 226.08/304.16/569.28 mm2), (3) render --no-markers, (4) -o/default-path documented in CLI.md. Default output path deliberately NOT changed: examples/trust and thingiverse_rebuilds commit *_trust.png beside the YAML. Tests: 91 pass in test_visualization/test_trust_renderer.py + test_cli. Not yet committed.
- [#2 2026-10-16T19:12:03Z session:turbo-nexus-1016] Final: also widened tiacad-schema.json (parts required unless the doc imports; if/then keeps the 'Missing required field parts' message) because the import-only fit_check.yaml was rejected by test_every_example_validates_against_schema; +2 schema tests, +get_schema_info reads then.required. Determinism goldens added for the 4 sticker_drawer models only. Test sweep (correctness, schema, docs, visualization, cli, visual_regression): 855 pass; 14 fail, none from this change: 13 differential tests need manifold3d (not installed here), and v3_bracket_mount golden_volume differs in the last float digit (255576.8426929166 vs ...163). Found while verifying: TCAD-UX-13 (render of import-heavy models), TCAD-VAL-14 (false-positive hole warnings). Awaiting commit approval; then tt done --commit.
- [#3 2026-10-16T19:33:04Z session:cobalt-flash-1016] render --section, depth-shaded panels, --no-markers shipped


## TASK-TCAD-DSL-3 · Inline cut shorthand: collapse cutter-part + difference boilerplate for pockets/slots

```yaml
status: rejected
priority: medium
effort: 2-3d
tags: [dsl, ergonomics]
created: '2026-10-16T18:29:18Z'
updated: '2026-12-12T21:48:02Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/sticker_bin.yaml
  relates_to:
  - TCAD-38
notes_next: 8
```

sticker_bin.yaml needs 4 cutter box parts (cavity, 2 slots, finger cut) each with an explicit corner origin, plus a difference op. A 'cut:' list on a part (primitive + origin) would cut ~half the file. Future/idea; only worth it if more models show the same shape.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T18:35:30Z session:turbo-nexus-1016] Docs have type: pattern (linear/circular/grid) -- my two divider slots could have been one linear pattern; only the cavity/finger cut are true one-offs, so the boilerplate cost is smaller than first filed. Re-evaluate before building.
- [#2 2026-10-18T00:04:31Z session:cunning-oracle-1017] 2026-10-17 second data point (cunning-oracle-1017): sticker_tray.yaml now chains 3 boolean ops (hollow = shell - cavity; with_ramp = hollow + ramp; sticker_tray = with_ramp - finger_cut - back_cut) for what reads as one expression, plus 3 cutter parts. Only the cavity and 2 finger cuts are one-offs; the ramp is an extruded sketch. Argues for an inline form that mixes add and subtract in order. Re-evaluate priority with the sticker_bin note #1.
- [#3 2026-12-07T22:25:51Z session:collapsing-cargo-1207] Language review 2026-12-07 (sticker_tray_rim.yaml): third data point, and a real failure: while rewriting the rim tray, subtracting the cavity after adding the rim/ribs/ramp/shelf would have deleted all of them, and nothing warned (caught only by comparing volume). The tray is 8 chained named operations for one expression. Proposal to evaluate: an ordered build list on one operation, e.g. body: [+shell, -cavity, +ramp, -finger_cut, -back_cut, +shelf, +rim, -number_inlay], so order is visible in one place. Write the rim tray in this form first and compare with the 207-line file.
- [#4 2026-12-07T22:25:52Z session:collapsing-cargo-1207] Raised from future: three models now share the shape (2026-12-07).
- [#5 2026-12-07T22:34:42Z session:immortal-gargoyle-1207] 2026-12-07 language review (docs/architecture/LANGUAGE_SIMPLIFICATION_2026-12-07.md): proposal S1, a part-level build: list of add/cut/keep steps that desugars to the boolean chain; rim tray drafted in it (20 parts+ops -> 3). 140 of 275 example operation results are single-use names.
- [#6 2026-12-08T05:01:29Z session:wecurosa-1207] Superseded by the language (TCAD-38, docs/architecture/TIACAD_LANGUAGE_V2.md): joins are one ordered expression (tray = outer - cavity + ramp - notch ...). Parked, not rejected: reopen only if the phase-3 decision gate keeps YAML.
- [#7 2026-12-12T21:48:02Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): superseded. Joins are one ordered expression (tray = outer - cavity + ramp - notch ...), so order is visible on one line.


## TASK-TCAD-DSL-4 · Declare units in metadata (units: mm|in) and warn on mismatch

```yaml
status: done
priority: low
effort: 1d
tags: [dsl, units]
created: '2026-10-16T18:29:19Z'
updated: '2026-10-16T21:02:02Z'
session: turbo-nexus-1016
links:
  commits:
  - 44061ce44124670325c5ea825bbe8839d60a6656
notes_next: 2
```

All values are implicitly mm. Inch-spec'd designs (sticker-drawer spec) are converted by hand. A units field (with optional conversion) would catch silent mm/inch mix-ups. Idea; confirm there is demand first.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T21:02:02Z session:babewugo-1016] Implemented option B: unit-suffixed literals in parameter values, ${...} expressions and --set. No metadata.units field or mismatch lint (bare numbers stay mm). 16 tests; full suite 2334 passed.


## TASK-TCAD-VAL-14 · Validation false positives on box-shaped cutters: HoleEdgeProximity warns 'very close to edge' (37mm!) on pockets/slots; FeatureBounds INFO on intentional overshoot

```yaml
status: done
priority: low
effort: 3h
tags: [validation, false-positive]
created: '2026-10-16T18:53:08Z'
updated: '2026-10-16T20:12:22Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/sticker_bin.yaml
  commits:
  - 2f3015417b2469b44a8e01618618fe2692f05f42
notes_next: 3
```

sticker_bin.yaml (cavity, 2 slots, finger_cut: box cutters in a difference) yields 4 WARNINGs + 2 INFOs, every one intended. Hole 'cavity' 'very close to edge(s)' with distances of 37 mm: the rule treats any subtracted part as a round hole, estimates radius from the bbox (half the cutter width), so a 70 mm pocket is 'close' to a 74 mm wall. Rectangular pockets/slots/notches are not holes. Also 'extends beyond parent' INFO fires for cutters that deliberately overshoot the shell so the cut is clean (standard CAD practice). Fix direction: only apply HoleEdgeProximity to cutters that are actually cylindrical (backend.get_cylindrical_radius already exists, TCAD-ARCH-7), and don't flag deliberate through-cut overshoot. The warnings were the orange/blue crosshair markers on the render, which is why they read as clutter (TCAD-UX-12).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T20:12:22Z session:cobalt-flash-1016] Residual: finger_cut (corner notch exiting -Y and +Z) still gets one INFO, deliberately: overshoot on 2+ axes cannot be told apart from a cutter partly off the part without an intent signal. Volume outside the base does not separate them (cavity 4%, notch 52%).
- [#2 2026-10-16T20:12:22Z session:cobalt-flash-1016] HoleEdgeProximity cylinder-only; FeatureBounds skips single-axis face openings; bin 4W+2I -> 0W+1I


## TASK-TCAD-UX-13 · Trust render of a model that imports components draws the components' internal parts (cutters, shells) as solids

```yaml
status: done
priority: medium
effort: 4h
tags: [render, imports]
created: '2026-10-16T18:58:17Z'
updated: '2026-10-16T19:59:50Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/fit_check.yaml
  commits:
  - 715ad8e931004d435948a2706b8d75318a2d7fbf
notes_next: 2
```

Repro: examples/sticker_drawer/fit_check.yaml imports sticker_bin.yaml twice + divider + clip and unions the finished parts. tiacad render shows a 22-entry legend (bin_a.shell, bin_a.cavity, bin_a.slot, bin_a.finger_cut, ...) and scene extents Z=64.8/Y=237.6 vs the real assembly 52.8/236 (build, verify and validate-geometry all agree on 52.8/236). Cause: ComponentImporter._import_file clones every part of the component into the importer's registry as 'ns.part' but drops the component's operations, so _collect_visible_part_names (trust_renderer.py) never sees that ns.cavity etc. were consumed by ns.sticker_bin; it then falls back to rendering all unconsumed parts, and _collect_component_parts treats ns.sticker_bin as an opaque leaf instead of the difference it is. --section is affected too (cavity box shows as solid). Fix direction: have the importer record which imported parts the component's own ops consume (or the component's default part) and have the renderer hide those; do not hide imported parts merely for being unreferenced (a doc may display an imported part directly). Add a test with a component whose op consumes helper parts.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T19:59:50Z session:cobalt-flash-1016] importer flags component-internal parts; fit_check legend 22->4, extents 148x236x52.8; 6 new tests


## TASK-TCAD-UX-14 · CLI parameter overrides: --set NAME=VALUE on build/check/render/verify

```yaml
status: done
priority: medium
effort: 3h
tags: [cli, parameters]
created: '2026-10-16T19:16:58Z'
updated: '2026-10-16T19:43:16Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/sticker_clip.yaml
  commits:
  - a33fed173eed56efa1e0c47b87ba755be424b5f2
notes_next: 2
```

build/check/render/verify cannot override a parameter; only imports: can. Fit-testing wants variants of one model (clips at gap 0.2/0.3/0.4) without editing the YAML or writing a wrapper. Overrides must flow through the same parameter resolution as imports (so derived ${...} parameters recompute), reject unknown names with the list of valid ones, and be echoed in the output so a printed variant is traceable. Note an expect: contract written for the default values will legitimately fail on a variant; decide whether verify should skip or warn.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T19:43:16Z session:cobalt-flash-1016] --set on build/check/render/verify; variant filenames tagged; 11 new tests; full CLI/parser/docs/correctness suites show only the 14 known unrelated failures


## TASK-TCAD-VAL-15 · validate-geometry printability report: min wall thickness, overhangs, build-volume fit (--bed XxYxZ)

```yaml
status: done
priority: medium
effort: 1d
tags: [validation, printing]
created: '2026-10-16T19:17:00Z'
updated: '2026-10-16T20:03:57Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/sticker_bin.yaml
  relates_to:
  - TCAD-VAL-17
  commits:
  - 83b47e79cf0c153e433bbe05b324ee95775dd446
notes_next: 2
```

validate-geometry only checks watertight + component count. For print work it should also report: minimum wall thickness (the sticker bin's 0.8 mm slot skin is the weak point), faces steeper than a configurable overhang angle needing support, and whether the part fits a build volume (--bed 250x210x200, trying axis-aligned orientations). Had to ask the user their bed size because nothing could check the 236 mm bin. Keep it advisory (warnings), with thresholds as flags.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T20:03:57Z session:cobalt-flash-1016] printability section in validate-geometry (--bed/--min-wall/--overhang-angle); hand-computed tests; bin 0.80 mm skin and clip 49.0 mm2 overhang match closed form


## TASK-TCAD-VAL-16 · Contract relation: clearance (true minimum distance between two parts)

```yaml
status: done
priority: medium
effort: 3h
tags: [contracts, validation]
created: '2026-10-16T19:17:02Z'
updated: '2026-10-16T19:52:00Z'
session: turbo-nexus-1016
links:
  references:
  - examples/sticker_drawer/fit_check.yaml
  commits:
  - aee22d1ff1ce1b8b3a15cd7c94f358141b88a3d8
notes_next: 3
```

no_overlap proves a clearance is not negative but not that it is the designed 0.2 mm, so fit_check.yaml's slot (0.2/side) and clip (0.15/leg) gaps are asserted only indirectly. Add relations: clearance: [partA, partB], min: 0.15 (optionally max) using the real solid-to-solid distance already available on the backend (Shape.distance(), see TCAD-ARCH-7 / get_distance). Include a negative-contract fixture so the check is proven able to fail.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T19:17:08Z session:turbo-nexus-1016] Related: TCAD-UX-3 shipped 'tiacad measure' (distance between two named spatial references). That is reference-point distance; this task is solid-to-solid minimum distance (gap between surfaces), so check whether measure can share the backend call before adding a second code path.
- [#2 2026-10-16T19:52:00Z session:cobalt-flash-1016] clearance relation + schema + 9 tests; fit_check_clearance.yaml asserts measured 0.2/0.15 mm; negative control fails as expected


## TASK-TCAD-VAL-17 · Contract: min thickness assertion (thickness: {min: 0.8}) for walls, floors and slot skins

```yaml
status: done
priority: low
effort: 1d
tags: [contracts, validation]
created: '2026-10-16T19:17:03Z'
updated: '2026-10-16T20:22:36Z'
session: turbo-nexus-1016
depends_on: [TCAD-UX-11]
links:
  references:
  - examples/sticker_drawer/sticker_bin.yaml
  commits:
  - f488d3b7abc4837d29c56b10c14236806e7410c3
notes_next: 2
```

Thin features in the sticker bin (1.6 wall, 2.0 floor, 0.8 slot skin) are verified only by volume and by eye in a --section render. A numeric min-thickness contract would make them regress-proof. Pairs with TCAD-UX-11 (section/probe command) which can share the sampling code; the printability report task can reuse it for min wall reporting.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-16T20:22:36Z session:cobalt-flash-1016] thickness contract; sticker_bin asserts 0.8 skin; --set slot_d=1.0 fails with location


## TASK-TCAD-DOC-1 · YAML_REFERENCE examples use 'size: [x,y,z]' for box, which fails to build; expect: block undocumented

```yaml
status: done
priority: medium
effort: 2h
tags: [docs, dx]
created: '2026-10-17T00:40:40Z'
updated: '2026-10-17T01:37:43Z'
session: babewugo-1016
links:
  references:
  - docs/user/YAML_REFERENCE.md
  commits:
  - a5c0a68ff9433c677800cea534c10b7692d90c6e
notes_next: 2
```

Found 2026-10-16 (babewugo-1016). A box written as 'primitive: box, size: [10,20,5]' fails: "Box 'b' missing required parameters: width, height, depth". YAML_REFERENCE.md still shows size: in 'Using Parameters', Examples 1/2/4 and the Primitives table (box row), and my new Units paragraph mentions size: as if valid. Fix: use 'parameters: {width, depth, height}' everywhere (verify each example actually builds, ideally with a doc-example build test), and add an 'expect:' (contracts) section or a pointer to MODEL_VALIDATION.md / VALIDATION_STRENGTHENING.md 4.1 (incl. ${...} in expect values).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T01:37:43Z session:chartreuse-corona-1016] 5 size: uses fixed, cone table/example fixed (radius1/radius2), L-bracket example was 2 disconnected parts and exported pre-chamfer, expect: section added; test_yaml_reference_examples builds 11 blocks


## TASK-TCAD-UX-15 · validate-geometry has no --set, so parameter variants cannot be print-checked directly

```yaml
status: done
priority: low
effort: 1h
tags: [cli, dx]
created: '2026-10-17T00:40:42Z'
updated: '2026-10-17T01:38:20Z'
session: babewugo-1016
links:
  references:
  - tiacad_core/cli/validate_geometry.py
  commits:
  - 751ed4ea48a51e94c0b90ebfbacb28844afc24f8
notes_next: 2
```

build/check/render/verify accept --set NAME=VALUE (TCAD-UX-14); validate-geometry (--bed/--min-wall/--overhang-angle) does not. Working around it meant building a variant STL then inspecting it by hand. Wire --set through, tag output like the other commands, add a test.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T01:38:20Z session:chartreuse-corona-1016] wired through _parse_set_args/param_overrides; echoes overrides; 3 tests (override, default, bad item); CLI.md updated; verified on sticker_tray slot_l=90.6 -> 94 x 93 x 50.8


## TASK-TCAD-DSL-5 · No first-class way to lay several parts out on one build plate

```yaml
status: rejected
priority: low
effort: 1d
tags: [dsl, feature]
created: '2026-10-17T00:40:43Z'
updated: '2026-10-17T01:49:25Z'
session: babewugo-1016
notes_next: 2
```

Putting one tray of each layout (and a test ruler of 18-31 squares) on one print needed a generator script (YAML emitted by Python) plus a trimesh merge outside TiaCAD. Idea: a plate:/layout helper (parts + positions or simple row/grid packing, optional gap, bounds check against a --bed) that exports one multi-body STL/3MF. Only worth building if multi-part print plates recur (sticker drawer will need ~20 trays).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T01:49:25Z session:chartreuse-corona-1016] Scott 2026-10-16: TiaCAD is a modeling tool, not a layout/plate-packing tool. Plate layout belongs in the slicer or user scripts.


## TASK-TCAD-DSL-6 · Box sizing: replace width/depth/height with size: [x, y, z]; remove W/D/H from the language, tools and docs (breaking, Scott-approved)

```yaml
status: done
priority: medium
effort: 2d
tags: [dsl, dx]
created: '2026-10-17T00:40:45Z'
updated: '2026-10-17T02:55:40Z'
session: babewugo-1016
links:
  references:
  - docs/user/YAML_REFERENCE.md
  commits:
  - 9daee40cbf90769bd039633ceee483a3d4c64657
notes_next: 4
```

YAML_REFERENCE already carries a warning that depth maps to Y and height to Z, and TCAD-VAL-13 was the same class of bug in the CLI table. Weak evidence otherwise: during the 2026-10-16 sticker-drawer work the box axes were written correctly from existing examples (no axis mistake of mine), so this is a judgement about the naming, not a repeated failure. Option: accept x/y/z (or size_x/size_y/size_z) as aliases for the three box parameters, keep width/depth/height working, mention in docs. Needs a decision first (alias vs leave as documented).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T00:41:09Z session:babewugo-1016] Correction (babewugo-1016): I first reported axis naming 'cost a failed build'. It did not; that failure was 'size:' on a box (see TCAD-DOC-1). Priority stays low; decide alias vs documented-only.
- [#2 2026-10-17T02:28:28Z session:chartreuse-corona-1016] Scott 2026-10-16: x,y,z it is; breaking change OK, existing models may be rewritten. Evidence: pcb_standoff_assembly axis swap (b2c616a), VAL-13 + 36 straggler assertions, create_box(w,h,d)->box(w,d,h) internal flip; docs and Claude both wrote size:[x,y,z] first. Plan: (1) corpus snapshot oracle (147 files, 9 expected negatives) (2) fixtures (3) implement size: (scalar=cube, units convert, templates) (4) scripted rewrite of examples/docs/tests (5) delete width/depth/height; check/audit/get_dimensions/expect.bbox report X/Y/Z. Out of scope, decide separately: cylinder height->length+axis, 2D rectangle width/height, default origin (center vs min corner).
- [#3 2026-10-17T02:55:40Z session:chartreuse-corona-1016] Shipped: size:[x,y,z] only. Parser/schema/create_box(x,y,z)/get_dimensions+get_bounding_box_dimensions (x/y/z)/check+audit tables/contract messages/differential oracle; 184 example+stdlib box parts, ~255 test specs and 48 doc blocks rewritten by scripts/migrations/box_size.py + AST scripts; corpus snapshot (147 files) geometry identical. Found 3 contradictory W/H/D conventions (get_dimensions X/Z/Y, get_bounding_box_dimensions X/Y/Z, check table X x Z x Y). NOTE: reverses v3.0.0 987cead 'positional size -> named params' (2025-11-10); rationale not recorded there. Open: cylinder/cone height->length+axis, 2D rectangle width/height, default origin.


## TASK-TCAD-VAL-18 · Schema: thickness.min lost 'exclusiveMinimum: 0' when widened to numberOrTemplate

```yaml
status: done
priority: low
effort: 30m
tags: [validation, contracts]
created: '2026-10-17T00:40:47Z'
updated: '2026-10-17T01:35:16Z'
session: babewugo-1016
links:
  references:
  - tiacad-schema.json
  commits:
  - db3bb57476f589bf139539d55f284894bba52d7b
notes_next: 2
```

4eaf444 let expect: numeric fields be a number or a ${...} template ($defs/numberOrTemplate). thickness.min previously enforced > 0 in the schema; the shared definition cannot carry that, so a literal 0 or negative min now passes the schema (the contract itself would still need a positive value to be meaningful). Restore with a dedicated definition (anyOf [number > 0, template]) for thickness.min, plus a schema test for 0/-1.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T01:35:16Z session:chartreuse-corona-1016] positiveNumberOrTemplate def; 0/-1/-0.5/non-template rejected, 1.2/0.001/${wall} accepted; schema suite 145 pass


## TASK-TCAD-EX-1 · sticker_drawer examples (bin/divider/clip/fit_check) still describe the old swapped drawer axes; reconcile with sticker_tray

```yaml
status: rejected
priority: medium
effort: 3h
tags: [examples]
created: '2026-10-17T00:40:49Z'
updated: '2026-10-17T01:49:25Z'
session: babewugo-1016
links:
  references:
  - examples/sticker_drawer/sticker_bin.yaml
  - examples/sticker_drawer/sticker_tray.yaml
notes_next: 2
```

Real drawer (measured 2026-10-16): 19.5 in left-right x 15 in front-back; columns run front to back. sticker_bin.yaml comments say 5 across a 381 mm drawer and 2 deep in 489 mm (axes swapped) and its 236 mm length cannot print on the CR-6 SE (~234 mm travel). New sticker_tray.yaml (single-sticker trays; layout A slot_l 71.6, 5/column, layout B 90.6, 4/column) supersedes the design. Decide: retire bin/divider/clip/fit_check or keep as an example of imports; either way fix the comments, update fit_check, trust PNGs, golden hashes, docs/tests that reference them. Physical verification still outstanding: print one of each tray, check stickers (3.5 in diagonal) and the 50.8 vs 63.5 mm clearance.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T01:49:25Z session:chartreuse-corona-1016] Scott 2026-10-16: sticker-drawer design/reconciliation is not a TiaCAD issue; it's a user project. (Old bin examples stay as-is.)


## TASK-TCAD-5 · Cylinder/cone 'height' -> length along an axis: finish removing direction words from primitives

```yaml
status: done
priority: low
tags: [dsl, dx]
created: '2026-10-17T02:55:52Z'
updated: '2026-10-18T01:11:35Z'
session: chartreuse-corona-1016
links:
  commits:
  - eed577e4f170690753501e2d6dea18688c152aa1
notes_next: 2
```

Follow-up to TCAD-DSL-6 (boxes now size:[x,y,z]). Cylinder/cone/polygon 'height' means 'extent along Z' only by default; with a rotated axis the word misleads. Idea: 'length' + 'axis: X|Y|Z' (default Z). Also decide whether 2D rectangle width/height stays (only two axes, so probably yes). Breaking-change rewrite is acceptable (Scott 2026-10-16); reuse scripts/migrations/box_size.py approach.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-18T01:11:35Z session:habitable-universe-1017] Shipped as length + axis: X|Y|Z (default Z) on cylinder/cone/polygon; origin follows axis; height kept as DeprecationWarning alias (precedent: radius_bottom). Corpus rewritten by scripts/migrations/primitive_length.py (211 parts, commit 4ecdac8); all 80 determinism goldens byte-identical. Independent differential oracle updated; T0_cylinder_axis.tiacad pins X/Y/Z against pi r^2 L. Not decided: 2D rectangle width/height stays (two axes only); removing the height alias.


## TASK-TCAD-6 · Primitive origin: one vocabulary for all primitives, reject bad values (default stays center)

```yaml
status: done
priority: low
tags: [dsl, dx]
created: '2026-10-17T02:55:54Z'
updated: '2026-10-17T03:25:00Z'
session: chartreuse-corona-1016
links:
  commits:
  - 0c8adc34604cfc37d5aaa413ca4dbb299a2d711d
notes_next: 3
```

Raised during TCAD-DSL-6 discussion. 'origin: center' is the default for box etc., so z=0 is mid-height; printable models need origin: corner/base to sit on the plate. Evaluate changing the default (breaking; migration script can add explicit origin: center to every part lacking one so geometry is unchanged).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T03:25:00Z session:suzeco-1016] Investigated 2026-10-16: slicers drop single parts onto the bed, ~130 parts rely on the centered default, so the default flip was parked. Fixed the real defects instead: unknown/unsupported origin silently built centered (cone corner was documented but a no-op), polygon ignored origin.
- [#2 2026-10-17T03:25:00Z session:suzeco-1016] center/base/corner/[xyz] on all primitives, unknown values raise with hint, polygon honors origin, validate-geometry Placement line. Full suite 2286 + 122 dag pass; 147-file geometry snapshot unchanged.


## TASK-TCAD-7 · sticker_tray print test: TRAYS_15MM.gcode printed floor only; validate with 1/3-scale MINI_TRAYS.gcode

```yaml
status: rejected
priority: medium
effort: 1h
tags: [printing, sticker-drawer]
created: '2026-10-17T17:44:31Z'
updated: '2026-12-07T21:05:13Z'
session: translucent-ember-1017
notes_next: 8
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T17:44:36Z session:translucent-ember-1017] 2026-10-17 translucent-ember-1017: Rebuilt TRAYS_15MM from sticker_tray.yaml (--set tray_h=15, A + B on one plate, PrusaSlicer 2.9.6 0.20 NORMAL) = 552400 B, 3h38m8s, 37.33 g, identical to the card copy's size. G-code is valid: 75 layers to Z 15.0, 3 perimeter loops per tray on layers 7-75, normal end sequence. Floor (layers 1-6) is ~127 of ~211 min, so walls start ~2 h in. FAST = 0.28 mm SUPERDRAFT, same part. Scott saw only the floor and did not watch; cause unknown (under-extrusion w/ thin 1.2 mm walls, bad card, or just looked early). Card TRAYS_15MM differed from rebuild at byte 51 line 1 (header timestamp?) - full diff NOT done. MINI_TRAYS.gcode (tray_w=31.3 tray_h=17 tab_w=13.3 tab_floor=4.7, slot_l 23.9 and 30.2, 7.7 g, 50m43s) copied to the card; print it, re-home first, watch layer 7 (Z 1.4).
- [#2 2026-10-18T00:06:15Z session:cunning-oracle-1017] 2026-10-17 cunning-oracle-1017: Scott reports the MINI_TRAYS samples came out fine (so the slice/file recipe is good; the full TRAYS_15MM floor-only cause remains undiagnosed). Next test plate is 2/3 scale with 20 deg ramp + back cutout: MID_TRAYS.gcode on the SD card root (0.28 mm SUPERDRAFT, 5% rectilinear, 3h07m, 41 g); slower variants in tray_tests/. Print result pending.
- [#3 2026-10-19T07:54:02Z session:garnet-patina-1019] 2026-10-19 garnet-patina-1019: MID_TRAYS printed (card copy = 0.28 mm, 5% rectilinear, 3 perim, 4 top layers = 1.12 mm skin, 1.2 mm walls): looked good but walls thin, esp. ramp top, ramp felt wimpy. Fix: wall 1.6 (commit e836c7b). Full-size plate sliced for A+B, 0.28 mm, 10% gyroid, 4 perimeters, top skin 1.6 mm (6 layers), speeds infill 70/solid 60/perimeter 60: 8h59m, 135 g, centered on bed; on card as FULL_AB.gcode, print pending. A 4-tray plate at 0.2 mm/15% was 28h19m/296 g (rejected). Time split (4-tray): perimeters 54%, solid infill 27% (20 deg ramp skin), infill 18%; accel is 500 mm/s2 so speed gains are capped. Watch layer 7 (Z 1.96) for the earlier floor-only failure.
- [#4 2026-10-19T19:12:29Z session:opal-starlight-1019] 2026-10-19 opal-starlight-1019: FULL_AB printed: walls flimsy on all trays, some layer adhesion issues. Layout A (slot_l 71.6) not useful; use layout B (90.6, 4/column, 20 trays) next. Plan: wall 2.0 (ceiling 2.3 for B), slicer fan/temp/layer-height changes. Online: JLC3DP PLA-C ~$20 per A+B pair was cheapest quote. Status and costs: examples/sticker_drawer/README.md
- [#5 2026-11-06T01:25:24Z session:crimson-paint-1105] 2026-11-05 crimson-paint-1105: unchanged; the 0.6 mm hotend problem (TCAD-15 note 8) gates any further tray print test.
- [#6 2026-12-07T20:29:01Z session:gelisisu-1204] 2026-12-07: CR-6 SE print test, superseded by the Creator 5 Pro work (TCAD-17). Close if Scott agrees.
- [#7 2026-12-07T21:05:13Z session:collapsing-cargo-1207] Closed 2026-12-07 with Scott's OK: CR-6 SE work superseded by the numbered trays on the Creator 5 Pro (TCAD-17). Not completed: the TRAYS_15MM floor-only cause and the 0.6 mm tray t3 result were never recorded.


## TASK-TCAD-8 · Expressions: make sin/cos/tan take degrees, add asin/acos/atan/atan2 + 'rad' literal, document functions

```yaml
status: done
priority: low
effort: 3h
tags: [dsl, parameters, expressions]
created: '2026-10-17T22:29:32Z'
updated: '2026-10-17T23:56:26Z'
session: cunning-oracle-1017
links:
  commits:
  - b679560ecd620697b0c6de6b3208e2c30e424b09
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-17T22:29:35Z session:cunning-oracle-1017] Found 2026-10-17 (cunning-oracle-1017) building the sticker_tray 20 deg floor ramp: Parameters support only + - * / ** % (YAML_REFERENCE.md 'Supported Operators'), so sticker_tray.yaml carries ramp_slope: 0.364 (= tan 20 deg) as a hand-computed constant instead of ramp_deg: 20. Want tan/sin/cos/atan/radians (whitelisted, deg-in) in the ${...} evaluator so the angle is the parameter and --set ramp_deg=15 works. Then replace ramp_slope in examples/sticker_drawer/sticker_tray.yaml and document in YAML_REFERENCE.md.
- [#2 2026-10-17T22:42:48Z session:cunning-oracle-1017] CORRECTION to note #1: sin/cos/tan/pi already exist in the ${...} evaluator (parameter_resolver.py ParameterResolver.__init__ functions dict) but take RADIANS and are undocumented -- ${tan(20)} silently returns 2.237 not 0.364 (silent footgun; all other TiaCAD angles are degrees). No YAML model or test uses them (grep 2026-10-17); m3/m4/m5_nut.yaml hand-compute cos(30deg) in comments. Precedent for angle units: operations_builder._parse_angle accepts an 'Xrad' suffix on angle fields (degrees default), undocumented. Prior art: OpenSCAD trig is degrees; FreeCAD expressions default to degrees, 'rad' suffix for radians (cos(45)==cos(pi rad/4)); SolidWorks is radians + 'D' suffix (the confusing one). RECOMMENDED DESIGN: (1) sin/cos/tan take degrees; (2) add asin/acos/atan/atan2 returning degrees; (3) 'rad' literal in expressions (${tan(0.35rad)}) mirroring the '9.5in' length literal -- internal unit stays degrees, suffix converts; same rule as lengths; (4) keep pi; no radians()/degrees() functions (one way to do it); (5) add a Functions list to YAML_REFERENCE.md Parameters (min max abs sqrt pow round floor ceil + trig) with a degrees note; (6) then ramp_deg: 20 + ramp_slope: '${tan(ramp_deg)}' in sticker_tray.yaml. Test: tan(45)==1, sin(30)==0.5, atan(1)==45, atan2(1,1)==45, 'rad' literal round-trip, and that rad inside parameter value vs --set both work.
- [#3 2026-10-17T23:56:26Z session:cunning-oracle-1017] sin/cos/tan now degrees; asin/acos/atan/atan2 added (degrees); 'rad' literal in expressions, whole parameter values and --set; functions + angles documented in YAML_REFERENCE.md; 18 new tests, 910 parser tests pass; sticker_tray uses ramp_deg.


## TASK-TCAD-9 · Docs: state how sketch plane coordinates map to world axes (XY/XZ/YZ) and which way extrude goes

```yaml
status: done
priority: low
effort: 30m
tags: [docs, sketch]
created: '2026-10-18T00:04:14Z'
updated: '2026-10-18T00:38:10Z'
session: cunning-oracle-1017
links:
  commits:
  - 560ce17e3c0c991058ca6c6f96caf51a1fc10d1e
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-18T00:04:31Z session:cunning-oracle-1017] Hit 2026-10-17 (cunning-oracle-1017): sticker_tray.yaml ramp_profile on plane YZ. I assumed sketch x = world Y, sketch y = world Z, extrude direction X; nothing in YAML_REFERENCE.md says so (Sketch + Revolve section shows XZ only). It was right, found by checking built geometry. Add a table: plane -> (sketch x, sketch y, normal) and the extrude direction/sign.
- [#2 2026-10-18T00:38:10Z session:habitable-universe-1017] Found by measuring, not assuming: XZ extrudes toward -Y (not +Y); origin normal component ignored; direction: ignored. Documented in YAML_REFERENCE 'Sketch Planes and Extrude'; pinned by test_sketch_plane_mapping.py.


## TASK-TCAD-10 · Test gap: rotate angle 'Xrad' suffix (operations_builder._parse_angle) has no test

```yaml
status: done
priority: low
effort: 15m
tags: [testing, dx]
created: '2026-10-18T00:04:16Z'
updated: '2026-10-18T00:38:10Z'
session: cunning-oracle-1017
links:
  commits:
  - 560ce17e3c0c991058ca6c6f96caf51a1fc10d1e
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-18T00:04:31Z session:cunning-oracle-1017] 2026-10-17: verified by hand that rotate angle 1.5707963267948966rad == 90 (bounds identical, 4 forms incl. inside ${}); only test hit is the new test_parameter_trig.py param case. Add a test through _apply_rotate.
- [#2 2026-10-18T00:38:10Z session:habitable-universe-1017] Added TestRotateAngleUnits (4 tests through _apply_rotate: degrees vs rad suffix, inside ${}, from a parameter, bad value).


## TASK-TCAD-11 · Placing a cutter on a wall/face without coordinate arithmetic: decide whether anchors/references can express it or small models just use origin math

```yaml
status: rejected
priority: medium
effort: 4h
tags: [dsl, ergonomics]
created: '2026-10-18T00:04:17Z'
updated: '2026-12-12T21:48:02Z'
session: cunning-oracle-1017
links:
  relates_to:
  - TCAD-38
notes_next: 9
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-18T00:04:30Z session:cunning-oracle-1017] Evaluate before building; may be docs-only (show the anchor idiom) rather than new syntax.
- [#2 2026-10-18T00:04:31Z session:cunning-oracle-1017] sticker_tray.yaml positions finger_cut/back_cut/cavity with origin: ['${(tray_w - tab_w) / 2}', '${tray_l - 2 * wall}', '${back_sill}'] -- fine for one box, but the references system (anchors, face_top etc.) was never worth reaching for. Question is whether to document a 'center on face / sit on face' idiom or leave origin arithmetic as the small-model path. Related: TCAD-DSL-3.
- [#3 2026-12-07T22:25:50Z session:collapsing-cargo-1207] Language review 2026-12-07 (sticker_tray_rim.yaml): third data point. The rim tray places ribs 'beside the cutout' as cut_x0 - rib_w, and the rim as wall - 0.2 with a fuse overlap; anchors only reach outside faces of the base primitives, not inner faces of a built part (the cavity wall) or a cutout edge. Needed: anchors on derived parts (e.g. hollow.face('<Y inner'), finger_cut.edge_left) and 'sit on / centre on / inset from' placement. Worth sketching the rim tray in candidate syntax before building.
- [#4 2026-12-07T22:25:51Z session:collapsing-cargo-1207] Raised from future: placement by arithmetic is the main reason modeling is slow to write (2026-12-07 review).
- [#5 2026-12-07T22:34:42Z session:immortal-gargoyle-1207] 2026-12-07 language review (docs/architecture/LANGUAGE_SIMPLIFICATION_2026-12-07.md): do the cheap half first, S2 boxes by corners (box: {from, to}); 82 of 126 transform ops are one literal translate (S4 lint). Re-check what anchors still need after S2.
- [#6 2026-12-08T02:27:15Z session:wecurosa-1207] If TCAD-38 goes ahead: marks plus place(p, point, to=) cover cutters on rotated or component parts; place() with bounds covers axis-aligned walls (spec sections 7 and 7.1, prototyped).
- [#7 2026-12-08T05:01:29Z session:wecurosa-1207] Superseded by the language (TCAD-38, docs/architecture/TIACAD_LANGUAGE_V2.md): cutters are placed by sides and marks: box(front=outer.front, ...), place(p, on=), drill(plate.top, at=). Parked, not rejected: reopen only if the phase-3 decision gate keeps YAML.
- [#8 2026-12-12T21:48:02Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): superseded. Cutters and parts are placed by sides and marks with no coordinate arithmetic: box(front=outer.front, back=cavity.front, ...) against an inner wall and place(lid, on=hollow) both verified.


## TASK-TCAD-12 · Contracts can only state volume/bbox/thickness; add a way to assert a surface fact (e.g. height at a point, so a 20 deg ramp is checked independently of the volume formula)

```yaml
status: rejected
priority: low
effort: 1d
tags: [contracts, validation]
created: '2026-10-18T00:04:21Z'
updated: '2026-12-12T21:48:03Z'
session: cunning-oracle-1017
notes_next: 7
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-18T00:04:30Z session:cunning-oracle-1017] Idea, no forcing case yet beyond sticker_tray.
- [#2 2026-10-18T00:04:31Z session:cunning-oracle-1017] sticker_tray's contract is a closed-form volume I wrote to match the geometry I built (wedge term included), so a wrong ramp angle in both would still pass. The real check was reading the section profile (z at y=2.0, 25.1, 48.1 vs 1.2+(y-1.2)*tan(20)). Candidate: expect: heights: [{at: [x,y], z: ...}] using the same section machinery as 'tiacad section'. Related: VALIDATION_STRENGTHENING.md 4.1.
- [#3 2026-12-07T22:25:52Z session:collapsing-cargo-1207] Language review 2026-12-07 (sticker_tray_rim.yaml): second forcing case. The numbered tray's contract restated ${tray_l}, so wall changes that shrank the tray 47.3 -> 46.5 -> 45.3 all passed; the rim tray now uses a literal bbox. Also text_engraved.yaml cut hidden voids for months with an exact volume contract (a void removes the same volume as an engraving). A surface/section fact (top-face area, height at a point, 'open to +Z') would have caught both. Also document in MODEL_VALIDATION.md: a contract must not be computed from the formulas it checks.
- [#4 2026-12-08T05:01:25Z session:wecurosa-1207] 2026-12-07 (wecurosa-1207): in the language this fits as a measured value inside expect, e.g. expect(height_at(tray, x=, y=), min=, max=) on the existing section machinery. First real use: the rim tray's ramp angle. After phase 3 (TCAD-40).
- [#5 2026-12-11T05:05:22Z session:rainy-isobar-1208] 2026-12-10: partly covered in the language by feature checks measured on the finished solid (holes_in, cylinders_in; spec section 13). A height-at-a-point check for a ramp is still not expressible.
- [#6 2026-12-12T21:48:03Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): met by an idiom, no new keyword needed. Intersect the part with a thin column and check the column's top: probe = ramp & box(cx=5, width=0.2, cy=25, depth=0.2, bottom=0, top=100); expect(probe, top=9.099) checks a 20 degree ramp's height at y=25 independently of volume (verified). Documented in TIACAD_LANGUAGE_SPEC.md section 13.


## TASK-TCAD-13 · extrude 'direction:' is accepted but ignored (warns only); XZ plane extrudes -Y while DEFAULT_DIRECTIONS says Y: reject or honor it, and allow a way to flip

```yaml
status: done
priority: low
effort: 2h
tags: [dx, sketch]
created: '2026-10-18T00:38:11Z'
updated: '2026-10-18T00:44:47Z'
session: habitable-universe-1017
links:
  commits:
  - ce0cc9bcc991613ac4f8171005b78085d0a1c746
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-18T00:38:14Z session:habitable-universe-1017] Evidence 2026-10-17 (habitable-universe-1017): probe on plane XY with direction: X gave identical bounds to no direction (z 0..5). Only _extrude_sketch logs a warning. Behaviour is pinned by test_sketch_plane_mapping.py::test_direction_field_does_not_change_geometry; whichever fix is chosen must update that test and the 'Sketch Planes and Extrude' section.
- [#2 2026-10-18T00:44:47Z session:habitable-universe-1017] Mismatched direction: is now an error (no corpus model used one); reverse: true added, verified with subtract shapes and text. Docs and 14+ tests updated.


## TASK-TCAD-14 · Remove the deprecated 'height' alias on cylinder/cone/polygon (length is canonical since TCAD-5); error with a migration hint like box width/depth/height

```yaml
status: rejected
priority: low
effort: 1h
tags: [dsl, dx]
created: '2026-10-18T01:11:39Z'
updated: '2026-12-12T21:48:03Z'
session: habitable-universe-1017
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-18T01:11:41Z session:habitable-universe-1017] Scott's call: the alias is a courtesy for private models; remove when he says
- [#2 2026-12-12T21:48:03Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): the YAML alias goes when the YAML parser is deleted (phase 6). The language already rejects cylinder(height=), but without the 'write length=' hint; that gap is filed separately.


## TASK-TCAD-15 · sticker_tray layout B: wall 2.0 (ceiling 2.3), reverify, regenerate golden; reprint with slicer adhesion fixes

```yaml
status: rejected
priority: medium
effort: 2h
tags: [printing, sticker-drawer]
created: '2026-10-19T19:13:27Z'
updated: '2026-12-07T21:05:14Z'
session: opal-starlight-1019
notes_next: 11
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-10-26T00:46:18Z session:rehajula-1025] 2026-10-25 rehajula-1025: scope changed to a 6x6 grid (36 trays, 78.5 x 63.2 x 50.8, interior 74.5 x 59.2), wall 2.0, floor 2.0, now the DEFAULT in sticker_tray.yaml; layouts A/B via --set (README table). verify OK for default, B and A; tray golden regenerated (test_determinism -k sticker_tray passes); validate-geometry fits 235x234 bed, thinnest 2.00 mm. NOT YET COMMITTED. CR-6 SE enabled in ~/.config/PrusaSlicer/PrusaSlicer.ini (model:CR6SE = 0.4; backup in session scratchpad). First slice (6 trays, 0.20 mm, 5 perim, 8 top/10 bottom, 10% gyroid, 215 C, fan 75%): 1d 9h 2m, 331 g per plate, so 36 trays = 6 plates, about 200 h and 2 kg: cost decision pending.
- [#2 2026-10-26T00:55:58Z session:rehajula-1025] 2026-10-25 rehajula-1025: committed 6ce5698 (6x6 default, golden regenerated, README/CLI.md). Full test_correctness: 589 passed. TRAYS_6X6_P1.gcode (6 trays, 1d 9h) is on the SD card root; print result pending. Open: print cost (about 200 h / 2 kg for 36 trays), 0.6 mm nozzle deferred.
- [#3 2026-10-26T19:11:12Z session:vengeful-norn-1026] 2026-10-26 vengeful-norn-1026: Time breakdown of TRAYS_6x6_plate1.gcode (33h02m51s, 254 layers; hours = path/feedrate scaled to the slicer estimate): perimeters (inner+outer) 19.8 h = 60%, solid infill 9.6 h = 29%, gyroid 2.1 h = 6%, travel 1.3 h = 4%. By layer: floor layers 1-10 = 6.9 h (layer 1 alone ~77 min), ramp zone layers 11-100 = 14.7 h (~10 min/layer vs ~4 for plain wall layers), wall-only layers 101-254 = 11.5 h. Settings provenance: 4 perimeters was already tried (FULL_AB, wall 1.6, 0.28 mm: flimsy + adhesion issues), so 5 perimeters follows from wall 2.0 and is untested at 0.2 mm. 10 bottom layers is just floor 2.0 / 0.2 (floor was set to match the wall; FULL_AB had 3 bottom layers, no floor complaint). 8 top layers keeps FULL_AB's 1.6 mm skin (MID_TRAYS had 4 layers/1.12 mm and the ramp skin was fine). Candidate trim after this plate's result: 5 bottom / 5 top layers, est. 10-12 h saved per plate (NOT sliced). Scott is waiting for the running P1 print before any change; ask him the post-print questions (layer 11 / Z 2.2 survival, wall feel vs FULL_AB, adhesion, ramp skin, finger-cutout fit, actual time). Script: /tmp/claude-1000/-home-scottsen-src-tia-sessions-rehajula-1025/3d749105-873e-4355-b8b8-87557fba433f/scratchpad/breakdown.py
- [#4 2026-10-27T17:46:25Z session:monsoonal-snow-1027] 2026-10-27 monsoonal-snow-1027: P1 RESULT (Scott): all 6 trays printed, everything sturdy, floor far stronger than needed, actual time matched the slicer 33h02m51s exactly. Fine-hair stringing across the inside of single trays. Re-slice of the P1 config reproduces P1 byte-for-byte (control), so slicer numbers are trustworthy. Measured on that base (6 trays, 5 perim unless noted): 6 bottom/6 top = 29h07m, 298.5 g (-3h55m); +4 perim = 28h12m, 286.8 g (only -55m, my earlier 2.5-3h guess was wrong); inner perim 60 = 26h37m; +solid 60/top 40/infill 70 = 25h13m; +outer/small perim 35 = 23h04m; +accel 1000/travel 200 = 21h23m (firmware accel limit unchecked); 0.24 mm layers only -1h12m and +8.6 g (skip). Travel 150->200 alone changes nothing (accel 500 is the limit). DECISION: P2 = 6 bottom/6 top, 5 perim, perimeter 60, external+small 35, solid 60, top solid 40, infill 70, nozzle 210 (first layer 215), travel 200, accel unchanged: 23h05m03s, 298.5 g, on the SD card as TRAYS_6X6_P2.gcode (verified identical; card P1 verified identical to the sliced P1). Changed several things at once: if P2 shows weak layer bonding suspect the 210 C, if a rough surface suspect outer 35 / perimeter 60; stringing may instead be wet filament. Reproduce: extract the embedded config from a P1 G-code (lines after '; prusaslicer_config = begin', strip '; '), then PrusaSlicer-2.9.6 AppImage -g --load <cfg> --duplicate 6 --bottom-solid-layers 6 --top-solid-layers 6 --perimeter-speed 60 --solid-infill-speed 60 --top-solid-infill-speed 40 --infill-speed 70 --external-perimeter-speed 35 --small-perimeter-speed 35 --temperature 210 --travel-speed 200 --output out.gcode sticker_tray.stl (absolute paths; the AppImage ignores relative ones). Post-P2 questions: layer bonding at 210 C, outer surface at 35 mm/s, stringing, wall feel.
- [#5 2026-10-31T00:35:47Z session:sunny-steam-1030] 2026-10-30 sunny-steam-1030: P2 FAILED (Scott): rat's nest partway up and walls clearly flimsier than P1 (P1 was beefy). Config diff P1 vs P2 (embedded slicer config) shows wall geometry/perimeters (5) identical; only speeds, temp and solid layers differ: inner perimeter 40->60, outer/small 25->35, infill 50->70, solid 40->60, top solid 30->40, travel 150->200, temp 215->210, bottom 10->6, top 8->6. Scott: the bottom/top layer cut was fine. Likely cause: under-extrusion. Volumetric flow at 0.4 mm/0.2 layer: P1 about 2-4.4 mm3/s; P2 inner perimeter 5.3, infill 6.2, solid 5.3 mm3/s. Only CR-6 SE flow test found (MakerShop review): 5 mm3/s at 100% extrusion, up to 11 at <90%, extruder gears may slip first. Hypothesis, not proven. NOZZLE STUDY (slicer estimates, 6 trays, P1 speeds, flow cap noted): 0.4 6/6 = 29h07m; 0.6 (0.3 layer, 3 loops of 0.66 = 1.98 mm wall) = 13h53m at 8 mm3/s, 15h04m at 6, 13h40m at 15; 0.8 = 7h50m at 15 cap (unreachable, needs 14-18 mm3/s); 1.0 = 6h09m (14-28 mm3/s). 0.6 is the pick; 0.8/1.0 exceed the stock hotend. NEXT: single-tray 0.6 mm test, flow cap 6, P1 temp 215/speeds, 3 perimeters, 4 bottom/4 top: 2h31m18s, 48.72 g, 169 layers to Z 50.7 (model 50.8), extrusion bbox 85x70 mm incl. skirt. G-code: /tmp/claude-1000/-home-scottsen-src-tia-sessions-sunny-steam-1030/TRAY_06_1X.gcode (not yet on the card; uses the 0.4 mm CR-6 SE profile with only nozzle/width/layer overrides). UNVERIFIED: that the CR-6 SE takes the Creality M6 0.6 mm nozzle; swap and re-home before printing.
- [#6 2026-10-31T00:39:46Z session:sunny-steam-1030] 2026-10-30 sunny-steam-1030 correction to note #5: single-tray 0.6 mm test slice re-cut with flow cap 8 mm3/s (Scott's intent), not 6. Same settings otherwise. Cap-6 version kept as TRAY_06_1X_cap6.gcode in the same dir. Times in the output of this note's session.
- [#7 2026-11-05T04:28:41Z session:benevolent-warrior-1104] 2026-11-04 benevolent-warrior-1104: 0.6 mm single tray printed twice, both bad. t1 (cap 8, 215C, fan 75%) weak layer adhesion; t2 (cap 6, 225C, fan 40%, off first 3 layers) no better. Scott's symptom on t2: first layers fine, then NO filament comes out unless the extruder pusher is unlocked and filament hand-pushed, then relocked, works a while. Diagnosis: hotend clog or heat creep, NOT slicer settings (P2 and t1 failing at 210/215C too). Base config retract_length = 5 mm is untuned for 0.6 (suspect). NEXT: cold pull + hand-extrude 100 mm at 225C, check heat-break fan, nozzle seated hot, filament chewed by gear; then slice tray_06_1x_t3 (cap ~5, 218C, retract ~2 mm). Slicing is now scripted: scripts/slice_print.sh + examples/sticker_drawer/printing/ (base ini, profiles, slice_log.tsv); README 'Printing files'. t1 re-slice matches the printed card file except the last ~3% (top layers).
- [#8 2026-11-06T01:25:24Z session:crimson-paint-1105] 2026-11-05 crimson-paint-1105: hotend diagnosis. Retraction tower (examples/sticker_drawer/retraction_tower.yaml, profile tower_06_t3: retract 2, cap 5, 218C, fan 40%) printed clean: both pillars fused to the top over 100 layers / 419 retracts, only cosmetic stringing. Strong (not conclusive) evidence the base 5 mm retract caused t2's heat-creep starvation. Full tray t3 (tray_06_1x_t3, same settings, 2h41m) is printing on the card; result pending. If t3 starves: nozzle/heat break/extruder gear. If stringing persists: separate T4 (dry filament, -5..8C, wipe).
- [#9 2026-12-07T20:29:01Z session:gelisisu-1204] 2026-12-07: superseded in practice by the numbered 8-deep trays on the Creator 5 Pro (TCAD-17); the CR-6 SE 6x6 plan is not being pursued. Close if Scott agrees.
- [#10 2026-12-07T21:05:14Z session:collapsing-cargo-1207] Closed 2026-12-07 with Scott's OK: CR-6 SE work superseded by the numbered trays on the Creator 5 Pro (TCAD-17). Not completed: the TRAYS_15MM floor-only cause and the 0.6 mm tray t3 result were never recorded.


## TASK-TCAD-16 · Creator 5 Pro: set up OrcaSlicer profiles and print one sticker tray on the 0.4 nozzle

```yaml
status: done
priority: medium
effort: 2h
tags: [printing, sticker-drawer]
created: '2026-12-05T00:50:14Z'
updated: '2026-12-07T21:45:19Z'
session: gelisisu-1204
links:
  commits:
  - 18c93f2adeeb643bd43a097a6c27af1cc74d0150
notes_next: 11
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-05T00:50:30Z session:gelisisu-1204] Starting point, official profile values and installed setup: docs/developer/PRINTERS.md. scripts/slice_print.sh only drives PrusaSlicer, so it needs OrcaSlicer support (or a sibling script). No OrcaSlicer found on theta.
- [#2 2026-12-05T01:37:57Z session:gelisisu-1204] Test tray for the first two-color print: examples/sticker_drawer/sticker_tray_numbered.yaml (8 deep, 35 deg ramp, number 167). STLs in printing/out/tray8_35_167_{body,number}.stl (gitignored). Not yet printed; validate-geometry flags a sub-0.8 mm sliver between/within digits.
- [#3 2026-12-05T01:42:20Z session:gelisisu-1204] OrcaSlicer 2.5.3 flatpak installed on theta; scripts/slice_orca.py slices body+inlay. Tray 167 sliced: 1h23m, 52.2 g (5.3 g prime tower), T2 black full height, T1 white top 3 layers, bed 60, chamber 0. G-code: examples/sticker_drawer/printing/out/orca167/ (gitignored). Print result pending.
- [#4 2026-12-05T03:03:09Z session:gelisisu-1204] Plan: number trays 1 to about 150, black with white numbers; first batch 6 after the single tray 167 checks out. scripts/tray_batch.py builds and slices a numbered plate; trays 1-6: 6h56m, 286 g, G-code printing/out/trays_001-006/ (gitignored).
- [#5 2026-12-05T03:25:57Z session:gelisisu-1204] Tray 167 (2.0 mm walls) printed: came out great, maybe beefier than needed; Scott is wary of dropping a full line to 1.6. Middle option sliced: wall 1.8 with outer_wall_line_width 0.45 and inner 0.515 gives 4 clean lines, no gap fill; 1h22m, 52.6 g (no material saving, wider lines also fill the ramp). Not printed. File printing/out/w18_test/. Batch 1-6 waits on the wall decision.
- [#6 2026-12-05T03:36:24Z session:gelisisu-1204] Scott chose to try mixed nozzles for trays 1-6: 0.8 on tool 3 (black), 0.4 white; wall 1.8, inlay 0.56; 5h32m, 265 g, G-code printing/out/trays_001-006_n08/. 2.0 mm retraction confirmed in the G-code (needed a filament-level override). Printer swap + calibration in progress; result pending.
- [#7 2026-12-05T09:57:42Z session:micepebi-1204] Trays 7-18 sliced (micepebi-1204), same mixed 0.8/0.4 settings as 1-6 (header settings compared, identical): 12 trays, 3x4, est 10h53m, 525 g. G-code printing/out/trays_007-018_n08/trays_007-018_08black_04white.gcode, copied to the USB stick and verified; not yet printed. Plate capacity with tray_batch.py default placement: 13 sliced OK (11h41m, 562 g); 14 and 15 failed with G-code conflicts (prime tower). Trays 1-6 print result not yet reported.
- [#8 2026-12-05T10:39:27Z session:micepebi-1204] Trays 1-6 (mixed 0.8/0.4, 1.8 walls) looked great (Scott). Trays 7-18 being loaded to print; result pending. Recorded in docs/developer/PRINTERS.md.
- [#9 2026-12-07T20:29:00Z session:gelisisu-1204] Setup is done and trays have printed; left open only until the uncommitted work is committed. Plates are tracked in TCAD-17.
- [#10 2026-12-07T21:45:19Z session:collapsing-cargo-1207] Setup done, trays printed, work committed. Plates tracked in TCAD-17.


## TASK-TCAD-17 · Numbered sticker trays through 168 (four drawers of 42): rimmed 1.0 mm tray, 15 per plate centred, no tower

```yaml
status: backlog
priority: medium
tags: [printing, sticker-drawer]
created: '2026-12-05T19:33:10Z'
updated: '2026-12-28T22:31:44Z'
session: micepebi-1204
notes_next: 44
```

Trays 1-142 are printed. 143-157 and 158-168 are sliced and on the USB stick; print them and record the result. Commands and results: docs/developer/PRINTERS.md.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-05T19:33:14Z session:micepebi-1204] State 2026-12-05: 7-18 G-code on USB, printer being loaded; result pending. Command: .venv/bin/python scripts/tray_batch.py --first 19 --count 12 --body-nozzle 0.8 --tag n08 --set wall=1.8 --set inlay=0.56 (prefix env -u PYTHONPATH); copy sliced/plate_1.gcode to the stick. Setup history: TCAD-16.
- [#2 2026-12-05T20:38:08Z session:gelisisu-1204] Test of thinner trays: 19-20 sliced with wall 1.6 (outer/inner line width 105%) and 5% infill, otherwise as 7-18: 1h43m, 78.6 g. File printing/out/trays_019-020_n08_thin/. Not yet printed; compare wall feel and ramp surface with 1-6 before slicing a full plate this way. Single-tray study: 42.9 g -> 37.0 g model filament.
- [#3 2026-12-06T00:16:31Z session:gelisisu-1204] 19-20 (thin: 1.6 walls, 5% infill) looked great (Scott); use these settings going forward. 21-24 sliced the same way (2x2), printing/out/trays_021-024_n08_thin/. 7-18 result not explicitly reported.
- [#4 2026-12-06T05:47:14Z session:gelisisu-1204] 21-24 (thin) looked good (Scott). 25-36 sliced with the same thin settings, 3x4: printing/out/trays_025-036_n08_thin/. Remaining after: 37-48 completes the 48-tray drawer.
- [#5 2026-12-07T02:23:37Z session:gelisisu-1204] 25-36 (thin) sliced and on USB; 37-48 sliced the same way, 3x4: printing/out/trays_037-048_n08_thin/. These complete a 48-tray drawer.
- [#6 2026-12-07T02:24:34Z session:gelisisu-1204] 25-36 looked great (Scott). 37-48 started printing 2026-12-06; result pending. That completes the 48-tray drawer; the longer plan is numbering to about 150 (next would be 49).
- [#7 2026-12-07T18:49:37Z session:gelisisu-1204] Scott: still beefy and a lot of plastic; keep 5% gyroid, try 1.4 mm walls with 3 top/bottom layers. Tray 49 sliced that way (printing/out/trays_049-049_n08_w14s3/), result pending; 37-48 settings otherwise.
- [#8 2026-12-07T19:34:25Z session:gelisisu-1204] Out of black; switched to blue (slot 4, 0.4 nozzle; 0.8 stays on head 3 unused). Tray 49 (blue, 1.4 walls, 5 loops) started. Tray 50 sliced as a thinness test: wall 1.0 (two 0.52 lines), 2 wall loops, 5% gyroid, 4 top/bottom; printing/out/tray_050_w10_blue/. Results pending.
- [#9 2026-12-07T19:36:54Z session:gelisisu-1204] Rim experiment for 1.0 mm walls: 1 mm inward lip (2 mm total) 3 mm tall around the top plus 2 mm ribs on the cutout edges; model copy printing/out/tray_050_rim/tray_rim.yaml (gitignored until accepted). Tray 50: 65 min, 27.3 g tray (plain 1.0: 61 min, 26.7 g). Result pending.
- [#10 2026-12-07T19:53:11Z session:gelisisu-1204] Tray 49 at 1.4 mm / 5 loops was canceled (photo showed the extra loop band inside the ramp). Re-sliced 49 with tray 50's rim settings: printing/out/tray_049_rim/.
- [#11 2026-12-07T20:25:49Z session:gelisisu-1204] Scott: turn the prime tower off (pass --process enable_prime_tower=0). Tray 49 rim, no tower: 51 min, 27.3 g; printing/out/tray_049_rim/. Watch the white digits for a thin start or stray blobs; result pending.
- [#12 2026-12-07T20:29:00Z session:gelisisu-1204] Handoff 2026-12-07: printer busy with a job not identified in the session, so no new result. Sliced, not confirmed printed: tray 49 rim NOTOWER (printing/out/tray_049_rim/tray_049_rim_NOTOWER_BLUE_slot4.gcode, NOT yet on the USB stick) and tray 50 rim with tower. The stick also holds the superseded tray_049_BLUE_slot4_all04.gcode (5 loops).
- [#13 2026-12-07T21:50:07Z session:collapsing-cargo-1207] Rim tray 49 is 45.3 mm outside front to back against 46.5 for trays 19-48 (1.2 mm shorter). It still fits the drawer; see TCAD-21 if it should match.
- [#14 2026-12-07T22:10:44Z session:collapsing-cargo-1207] Tray 49 rim file to print is now printing/out/trays_049-049_rim465/tray_049_rim_BLUE_slot4.gcode (46.5 mm, matches 19-48; 51 min, 27.9 g, no tower). Older 45.3 mm files renamed SUPERSEDED_45mm_*.
- [#15 2026-12-07T22:56:52Z session:immortal-gargoyle-1207] Scott switched tray 49 to black on slot 3 (0.8 nozzle). Resliced: --body-slot 3 --body-nozzle 0.8 --set inlay=0.56 --process wall_loops=1 --process outer_wall_line_width=125% --process inner_wall_line_width=125% --tag rim465_08black. 35 min, 23.2 g, no tower; wall is one 1.0 mm line. On the stick as tray_049_RIM_1mm_BLACK_slot3_08_notower.gcode (cmp OK); blue file removed from the stick. Result pending.
- [#16 2026-12-08T02:33:18Z session:wecurosa-1207] Tray 49 black 0.8 print (2026-12-07) looked wrong: the G-code had no side/front walls. Cause: classic wall generator + detect_thin_wall=0 drops a 1.0 mm wall asked for as one 1.0 mm line. The model is correct (rendered). Re-sliced with --process wall_generator=arachne: walls at every height, 44 min, 29.2 g, printing/out/trays_049-049_rim465_08black_arachne/sliced/plate_1.gcode. Old file renamed BROKEN_no_walls_*. On the stick as tray_049_RIM_1mm_BLACK_slot3_08_ARACHNE.gcode (cmp OK; broken file removed from the stick). Result pending.
- [#17 2026-12-08T02:50:56Z session:wecurosa-1207] Guard added 2026-12-07: slice_orca.py defaults to Arachne; tray_batch.py runs scripts/gcode_wall_check.py and renames a plate WALLS_MISSING_* if any outline stretch lacks an extrusion within 1 mm. Verified: the broken tray 49 file fails (22-54% covered), the Arachne tray 49, blue rim465 and proven 37-48 plates pass (100%); a forced-classic tray 50 is refused end to end.
- [#18 2026-12-08T04:24:19Z session:xoyoripu-1207] Tray 49 Arachne black printed: wall thickness fine (Scott); some stringing, mostly across the front/back openings, older filament. Digits, ramp surface and sticker fit not reported. Asked whether the bottom is sturdier than needed. Slice study (49, same settings; base 29.17 g / 44m): floor=1.4 29.00; floor=1.0 28.84; bottom_shell_layers=3 27.96; floor=1.4 + 3 bottom / 3 top (top_shell_thickness=0.8) 26.63 g / 42m. Last one is unprinted, in printing/out/trays_049-049_study_floor14_skin3/.
- [#19 2026-12-08T04:28:28Z session:xoyoripu-1207] Scott leaning to 3 bottom layers, ramp top stays 4. Tray 50 sliced that way (black slot 3, 0.8, floor 2.0): 27.96 g / 43m, wall check OK, printing/out/trays_050-050_rim465_08black_bot3/sliced/plate_1.gcode. Not yet copied to the stick or printed.
- [#20 2026-12-08T04:31:35Z session:xoyoripu-1207] Tray 50 bot3 file copied to the USB stick as tray_050_RIM_BLACK_slot3_08_bot3.gcode (cmp OK). Print result pending.
- [#21 2026-12-08T04:37:07Z session:xoyoripu-1207] White number without prime tower: good enough, maybe slightly worse than before; none of the trays' numbers looks great (Scott). Keep tower off unless he wants better numbers.
- [#22 2026-12-08T04:38:55Z session:xoyoripu-1207] Photo of 43 vs 49: 49 digits show black gaps down the strokes (white outlines), worse than 43; 49 also has raised vertical lines where the ribs meet the walls and fuzzier cutout edges. 49 toolpaths plan full white coverage (Arachne, 0.46-0.76 wide), so likely under-extrusion at print time (no tower) or beads not bonding (Arachne / 125% width, or white filament); cause not isolated. Test: one change at a time, small prime tower first.
- [#23 2026-12-08T04:52:54Z session:xoyoripu-1207] Decision (Scott, 2026-12-07): no prime tower, including on plates. No custom white purge line either (full plate comes within 20 mm of the front; profile head clearance 92 mm). Number quality accepted as is unless Scott reopens it.
- [#24 2026-12-08T04:58:25Z session:xoyoripu-1207] 15 per plate (3x5, 243.5 x 248.5 mm) slices without the tower and passes the wall check: 10h24m, 419 g. NOT printable yet: the plate was left at the corner (Y 0.27), so the front-right tray covers the stock purge line (X216-256, Y0); files renamed DO_NOT_PRINT. Fix: center the layout (about 3.75 mm front margin) and check it clears the line. 12 (3x4) is the proven plate.
- [#25 2026-12-08T05:01:25Z session:wecurosa-1207] Recommendation 2026-12-07 (wecurosa-1207): the rim tray is the design going forward (walls confirmed by tray 49, white number acceptable without a tower per ebca845; about 28 g vs 37 g, about 35 trays/kg vs 27). Still to judge on 49: ramp surface and sticker fit. If tray 50 (3 bottom layers) is sturdy, make bottom_shell_layers=3 the default and slice 51-62 as one 3x4 plate. Stringing across the openings: dry the older filament first (about 45-50 C, 4-6 h); if it persists, --process reduce_crossing_wall=1 (travel around the openings, not across) and -5 C. Leave the 2 mm retraction alone: it is the setting that cured the earlier heat creep.
- [#26 2026-12-08T05:02:51Z session:xoyoripu-1207] Decision (Scott): stay with 12 per plate. The study and DO_NOT_PRINT 15-plate output directories named in earlier notes were deleted; both can be re-sliced.
- [#27 2026-12-08T05:25:27Z session:spectral-fate-1207] Tray 50 (3 bottom layers) seemed fine (Scott): 3 bottom layers adopted. Trays 51-52 sliced with tray 50's settings (count 2, tag rim465_08black_bot3): 1h24m, 55.9 g, wall check OK, layout X 48-208 Y 105-151 (clear of purge line). On the stick as trays_051-052_RIM_BLACK_slot3_08_bot3.gcode (cmp OK), stick unmounted. Print result pending.
- [#28 2026-12-08T21:36:36Z session:spectral-fate-1207] 2026-12-08: trays 51-52 printed (Scott: just finished; quality not reported). Trays 53-64 sliced as the first 12-tray rim plate (3x4, 243.5 x 198 mm) from sticker_tray_numbered.tiacad with tray 50's settings (black slot 3, 0.8, inlay 0.56, 1 wall loop at 125%, Arachne, 3 bottom layers): 8h19m, 335.4 g black + 0.25 g white, wall check OK. Placement checked in the G-code: trays X 6.5-249.5, Y 19.4-216.8; the purge line is X 216-256 at Y 0, so 19 mm clear. printing/out/trays_053-064_rim465_08black_bot3/sliced/plate_1.gcode. Not yet on the stick.
- [#29 2026-12-08T21:43:57Z session:spectral-fate-1207] 15 per plate is now possible: --center-on-bed (2026-12-08). Trays 53-67 sliced centred: 10h25m, 419 g, 4 mm from the purge line and the back edge, walls OK; unprinted, edges untested. Same minutes per tray as 12 (41.7 vs 41.6). tray_batch now refuses any plate within 3 mm of the purge line.
- [#30 2026-12-08T21:46:01Z session:spectral-fate-1207] 2026-12-08: Scott chose 15. trays_053-067_15PLATE_RIM_BLACK_slot3_08_bot3.gcode on the stick (cmp OK; from printing/out/trays_053-067_rim465_08black_bot3_15c/), stick unmounted. 10h25m, 419 g black. Watch: first layer of the front-right tray beside the purge line (about 2.5 mm of plastic gap) and adhesion 4 mm from the front and back edges. The 12-tray slice (trays_053-064_rim465_08black_bot3) stays as the fallback. Result pending.
- [#31 2026-12-08T22:27:14Z session:spectral-fate-1207] 2026-12-08: 53-67 first layer OK, the purge strip did not touch the front-right tray (Scott). Finished-plate result pending; also still unreported: how 51-52 look. Next after a good result: 68-82 the same way (--first 68 --count 15 --center-on-bed).
- [#32 2026-12-08T22:36:59Z session:rainy-isobar-1208] 2026-12-08: 51-52 look fine (Scott). 53-67 (15 per plate) printing without issues so far; finished-plate result still pending.
- [#33 2026-12-09T09:08:07Z session:rainy-isobar-1208] 2026-12-09: 53-67 (15 per plate) looks good (Scott); 15 per plate is the standard. Trays 68-82 sliced the same way (--first 68 --count 15 --center-on-bed): 10h22m, walls OK, X 6.5-249.5 Y 4.0-252.0, 4.0 mm from the purge line. On the stick as trays_068-082_15PLATE_RIM_BLACK_slot3_08_bot3.gcode (cmp OK). Next: 83-97.
- [#34 2026-12-09T19:45:03Z session:rainy-isobar-1208] 2026-12-09: white last on the number. With a 2-layer inlay (0.56) OrcaSlicer's alternating head order ends the final layer on black (black around the digits prints after the white). An odd layer count ends on white: inlay=0.84 (3 layers) or 0.28 (1) both verified in G-code on single trays. Scott chose 0.84. Trays 83-97 sliced with --set inlay=0.84 (tag rim465_08black_bot3_inlay084_15c): 10h24m, 419 g, walls OK, 4.0 mm from the purge line, last tool T1 (white); on the stick as trays_083-097_15PLATE_RIM_BLACK_slot3_08_bot3_inlay084.gcode (cmp OK). Result pending: judge the digits. Unused: the older 0.56 slice of 83-97 and single-tray tests printing/out/trays_083-083_inlaytest_*.
- [#35 2026-12-09T19:47:23Z session:rainy-isobar-1208] 2026-12-09: cleanup. Stick now holds only 68-82 and 83-97 (inlay084) plates; 49-67 files removed. Deleted printing/out: trays_053-064 (12-tray fallback), the 0.56 slice of 83-97, and the inlaytest dirs. Kept: 53-67, 68-82 and 83-97_inlay084 output dirs and older dirs.
- [#36 2026-12-09T19:48:08Z session:rainy-isobar-1208] 2026-12-09: 68-82 looked fine (Scott); file removed from the stick, which now holds only the 83-97 inlay084 plate. Stick unmounted.
- [#37 2026-12-10T06:34:22Z session:rainy-isobar-1208] 2026-12-09: 83-97 (inlay 0.84, white last) came out great (Scott); 0.84 is the standard. 98-112 sliced the same way (--first 98 --count 15 --center-on-bed ... --set inlay=0.84, tag rim465_08black_bot3_inlay084_15c): 10h25m, 419 g black + 0.6 g white, walls OK, 4.0 mm from purge line, last tool T1. On the stick as trays_098-112_15PLATE_RIM_BLACK_slot3_08_bot3_inlay084.gcode (cmp OK); 83-97 file removed from the stick. Next: 113-127.
- [#38 2026-12-11T00:48:49Z session:rainy-isobar-1208] 2026-12-10: 98-112 looks good (Scott). 113-127 sliced the same way (inlay 0.84, tag rim465_08black_bot3_inlay084_15c): 10h25m, 419 g black + 0.6 g white, walls OK, 4.0 mm from purge line, last tool T1. On the stick as trays_113-127_15PLATE_RIM_BLACK_slot3_08_bot3_inlay084.gcode (cmp OK); 98-112 file removed; stick unmounted. Next: 128-142, then 143-150 if 150 stays the goal.
- [#39 2026-12-11T04:25:41Z session:rainy-isobar-1208] 2026-12-10: 98-112 looks good (Scott). 113-127 on the stick (cmp OK), unmounted; result pending. Current plate command in PRINTERS.md 'Where things stand'.
- [#40 2026-12-11T21:44:23Z session:platinum-glow-1211] 2026-12-11: 113-127 printed, look good (Scott). 128-142 sliced the same way (inlay 0.84, tag rim465_08black_bot3_inlay084_15c): 10h25m, 418.7 g black + 0.6 g white, walls OK, X 6.5-249.5 Y 4.0-252.0 (4.0 mm from purge line), last tool T1. On the stick as trays_128-142_15PLATE_RIM_BLACK_slot3_08_bot3_inlay084.gcode (cmp OK); 113-127 file removed. Stick still mounted. Next: 143-150 (8 trays) if 150 stays the goal.
- [#41 2026-12-28T22:24:06Z session:eternal-oracle-1228] 2026-12-28: Scott has trays through 142 in the drawer (128-142 printed; no comment on quality).
- [#42 2026-12-28T22:25:56Z session:eternal-oracle-1228] A drawer holds 42 trays (Scott, 2026-12-28). With 142 printed, a fourth drawer (127-168) is 26 short: 143-168.
- [#43 2026-12-28T22:31:43Z session:eternal-oracle-1228] 2026-12-28: goal is a full 4th drawer (through 168). Sliced and on the stick (cmp OK), walls OK, not printed: 143-157 15 plate 10h25m 419g; 158-168 11 plate 7h40m 308g.


## TASK-TCAD-18 · retraction_tower.yaml has no determinism golden: test_build_matches_golden fails on main

```yaml
status: done
priority: low
effort: 15m
tags: [testing, sticker-drawer]
created: '2026-12-07T20:29:02Z'
updated: '2026-12-07T22:10:40Z'
session: gelisisu-1204
links:
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:40Z session:collapsing-cargo-1207] Golden added for retraction_tower.yaml (bbox 75x15x30, 13500 mm3).


## TASK-TCAD-19 · Text from a parameter fails when --set gives a plain number ('int' object has no attribute 'strip'); needs --set 'number="7"'

```yaml
status: done
priority: low
effort: 30m
tags: [cli, text]
created: '2026-12-07T20:29:03Z'
updated: '2027-01-01T23:05:19Z'
session: gelisisu-1204
depends_on: [TCAD-38]
links:
  commits:
  - 6bea7ea5826fd464bf2f55d53285bdf6fffb61ca
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T04:02:54Z session:wecurosa-1207] The TiaCAD language front end (tiacad_core/language/) takes --set number=50 as text without quoting; fixing the YAML path is moot if TCAD-38 migration completes. tray_batch.py still quotes for YAML.
- [#2 2026-12-08T22:27:14Z session:spectral-fate-1207] 2026-12-08: fixed in the TiaCAD language (text() takes str(n); test_number_override_used_as_text, and the production tray takes --set number=53). Not fixed in YAML; this closes when YAML is removed (TCAD-38 phase 6).
- [#3 2027-01-01T23:05:19Z session:astral-radiation-0101] Moot: the YAML format is removed; the language takes --set number=50 as text.


## TASK-TCAD-20 · Unknown or misspelled YAML keys are silently ignored, even with --validate-schema

```yaml
status: done
priority: high
tags: [bug, validation, schema]
created: '2026-12-07T21:49:55Z'
updated: '2026-12-07T22:10:41Z'
session: collapsing-cargo-1207
links:
  references:
  - tiacad_core/parser/schema_validator.py
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

Found 2026-12-07 reviewing examples/sticker_drawer/sticker_tray_rim.yaml. Adding 'tapper: 10' and 'not_a_real_key: yes' to an extrude operation builds the same solid with no warning, both by default and with --validate-schema. Related history: KNOWN_LIMITATIONS 9, 15 and 17 were each valid-looking syntax that did nothing. Want: an error naming the unknown key, and a decision on whether schema validation should be on by default.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:41Z session:collapsing-cargo-1207] tiacad_core/parser/known_keys.py runs on every parse (not opt-in); errors name each unknown key with a suggestion. Corpus check found dead center: keys (3 examples), dead both:/sketch: keys (2 tests) and unread operation color: (now implemented). Schema validation stays opt-in; the key check covers what it missed. KNOWN_LIMITATIONS #23.


## TASK-TCAD-21 · Tray outside length changes with wall thickness (47.3 to 45.3); contract cannot catch it

```yaml
status: done
priority: medium
tags: [sticker-drawer, printing, contracts]
created: '2026-12-07T21:49:56Z'
updated: '2026-12-07T22:10:41Z'
session: collapsing-cargo-1207
links:
  references:
  - examples/sticker_drawer/sticker_tray_rim.yaml
  relates_to:
  - TCAD-17
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

tray_l = slot_l + 2 x wall with slot_l fixed at 43.3, so every wall change moved the outside length. Measured from the sliced body STLs (2026-12-07): trays 1-18 are 46.9, trays 19-48 are 46.5, the rim tray 49 is 45.3 (1.2 mm shorter than 19-48). The model default (wall 2.0) is 47.3. Shorter trays still fit the 381 mm drawer; the effect is a little more front-to-back slack. If 49 onward should match 19-48, use slot_l=44.5 (reslice, regenerate the golden). Consider making outside length the fixed parameter and deriving slot_l, and make expect.bbox use that fixed number instead of restating ${tray_l}.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:41Z session:collapsing-cargo-1207] Rim model now fixes tray_l=46.5 (trays 19-48) and derives slot_l; contract bbox is literal [78.5, 46.5, 50.8]. Tray 49 resliced: 51 min, 27.9 g, printing/out/trays_049-049_rim465/tray_049_rim_BLUE_slot4.gcode; the 45.3 mm files renamed SUPERSEDED_45mm_*. sticker_tray_numbered.yaml left as is (it records how 1-48 were built).


## TASK-TCAD-22 · Simplify sticker_tray_rim.yaml: build the rim as one ring with a tapered hole

```yaml
status: done
priority: low
tags: [sticker-drawer, cleanup, examples]
created: '2026-12-07T21:49:57Z'
updated: '2026-12-07T22:10:41Z'
session: collapsing-cargo-1207
links:
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

Found 2026-12-07 reviewing examples/sticker_drawer/sticker_tray_rim.yaml. Four rim sketches and their extrude/transform blocks can be one rectangle sketch, a 45 degree tapered extrude, two boxes and two differences, with finger_cut and back_cut applied to the ring. A scratchpad prototype matched volume (69566.70 mm3), bbox, watertight and component count, and went from 304 to 233 lines; the prototype was not kept in the repo. The rim and numbered models also duplicate most of each other.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:41Z session:collapsing-cargo-1207] One rim ring (tapered extrude + boxes), ribs via mirror merge, sketch origins in 3D: 304 -> 207 lines. At tray_l=45.3 the solid matches the old model exactly (69566.70 mm3).


## TASK-TCAD-23 · Let sketches and extrudes be placed in 3D (sketch origin ignores the plane-normal component)

```yaml
status: done
priority: medium
tags: [dsl, sketch, ergonomics]
created: '2026-12-07T21:49:58Z'
updated: '2026-12-07T22:10:42Z'
session: collapsing-cargo-1207
links:
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

Found 2026-12-07 reviewing examples/sticker_drawer/sticker_tray_rim.yaml. Placing one profile takes three blocks: sketch, extrude, transform/translate. XZ also extrudes toward -Y, so the rim model needed reverse: true plus a translate. The current behaviour is documented (TCAD-9); this is about changing it. An ignored non-zero component should at least warn.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:42Z session:collapsing-cargo-1207] Sketch origin's normal component now moves the plane (sketch_workplane in tiacad_core/sketch.py, used by extrude/revolve/sweep; loft already did). text_engraved.yaml was cutting hidden voids; fixed with reverse: true and a top-face test.


## TASK-TCAD-24 · Add a mirror operation (and consider shell/offset)

```yaml
status: done
priority: medium
tags: [dsl, feature]
created: '2026-12-07T21:49:59Z'
updated: '2026-12-07T22:10:42Z'
session: collapsing-cargo-1207
links:
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

Found 2026-12-07 reviewing examples/sticker_drawer/sticker_tray_rim.yaml. Left/right and front/back features (rim strips, four cutout ribs) are written out separately with hand-computed coordinates. No mirror or shell operation exists in tiacad_core/parser.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:42Z session:collapsing-cargo-1207] type: mirror (plane YZ/XZ/XY, origin, merge) and finish: shell (thickness, optional faces). Tests in test_mirror_and_shell.py; documented in YAML_REFERENCE.


## TASK-TCAD-25 · Auto anchors face_front/face_back point +Y/-Y, opposite to how the tray models use front

```yaml
status: done
priority: low
tags: [dsl, selector, usability]
created: '2026-12-07T21:50:00Z'
updated: '2026-12-07T22:10:42Z'
session: collapsing-cargo-1207
links:
  references:
  - tiacad_core/spatial_resolver.py
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

Found 2026-12-07 reviewing examples/sticker_drawer/sticker_tray_rim.yaml. spatial_resolver maps face_front to >Y and face_back to <Y; the sticker trays put the front wall at Y=0. Decide: change the mapping (breaking: check examples), or keep it and say so loudly in YAML_REFERENCE.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:42Z session:collapsing-cargo-1207] Kept the +Y mapping (changing it would break existing models); YAML_REFERENCE now says front means +Y and shows the inline '<Y' selector.


## TASK-TCAD-26 · YAML_REFERENCE errors: stale primitives table, examples that export the wrong part

```yaml
status: done
priority: medium
tags: [docs]
created: '2026-12-07T21:50:01Z'
updated: '2026-12-07T22:10:43Z'
session: collapsing-cargo-1207
links:
  references:
  - docs/user/YAML_REFERENCE.md
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

Found 2026-12-07 reviewing examples/sticker_drawer/sticker_tray_rim.yaml. (1) Reference Tables > Primitives still lists width/depth/height for box and height for cylinder/cone/polygon. (2) Example 2 exports 'plate', not 'finished_plate', so the holes are missing from the output. (3) Example 3 exports plate_with_holes and leaves its fillet unused. (4) 'local local frame' typo. Also no mirror/shell note, and torus is mentioned but not documented.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:43Z session:collapsing-cargo-1207] Primitives table (size, length, axis, torus), Example 2/3 export finished_plate, typo fixed, torus section, mirror, shell, unknown-key errors and operation color documented.


## TASK-TCAD-27 · slice_orca.py 0.4 nozzle defaults are still the first-tray ones; the proven or candidate settings must be passed by hand

```yaml
status: done
priority: low
tags: [printing, sticker-drawer]
created: '2026-12-07T21:50:02Z'
updated: '2026-12-07T22:10:43Z'
session: collapsing-cargo-1207
links:
  references:
  - scripts/slice_orca.py
  relates_to:
  - TCAD-17
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

Defaults are 5 wall loops, 6 top/bottom layers, 10% infill and prime tower on. Five loops on a thin wall left a band inside the ramp (tray 49 canceled). Update once the rim tray is judged; commands are in docs/developer/PRINTERS.md.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:43Z session:collapsing-cargo-1207] 0.4 defaults: 2 loops of 0.52, 4/4 shells, 5% gyroid, prime tower off; reproduce the hand-passed tray 49 settings exactly. PRINTERS.md proven-plate command now passes enable_prime_tower=1.


## TASK-TCAD-28 · CI is failing on main

```yaml
status: done
priority: high
tags: [ci, testing]
created: '2026-12-07T21:50:02Z'
updated: '2026-12-08T07:18:06Z'
session: collapsing-cargo-1207
links:
  relates_to:
  - TCAD-18
  commits:
  - 9916ed9304e82b729632e947b6a2ea50f802dc84
notes_next: 6
```

On 2eb5cc5 (2026-12-07) the test (ubuntu-latest, 3.13) job failed, visual-regression passed, 3.11 and 3.12 were still running; 75882a5 had already failed on 3.12. CI logs not read. Local correctness tests: 597 passed, 1 failed (TCAD-18), so that is the likely cause, unconfirmed. The push bypassed the 4 required status checks.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:44Z session:collapsing-cargo-1207] Local full suite (-m 'not visual', as CI runs it) on 5b50999: 2453 passed, 0 failed. Only local failure before was TCAD-18, now fixed. Close once CI is green after the next push.
- [#2 2026-12-08T05:01:13Z session:wecurosa-1207] Root cause found 2026-12-07 (wecurosa-1207): CI's 3.11/3.13 legs install requirements.txt and got watchdog 7.1.1 (3.12 uses the lock, 6.0.0). In watchdog 7 a touch arrives as FileAttribEvent, which _Handler in tiacad_core/watcher.py never receives, so the two tests that only touch() fail (test_rapid_saves_debounced_to_single_rebuild, test_file_change_in_imported_component_triggers_rebuild); reproduced locally with 7.1.1. Real saves still arrive as FileModifiedEvent. Fix, verified then reverted (17/17 on 6.0.0 and 7.1.1): add on_attrib(self, event) forwarding to self.on_modified(event). Do not pin watchdog<7; the floors legs exist to catch this. The retraction_tower golden failure on 2eb5cc5 was fixed later; the watcher pair is the only remaining failure on aca1586.
- [#3 2026-12-08T05:01:13Z session:wecurosa-1207] Scoped: one-line on_attrib handler in tiacad_core/watcher.py (see note), then push and confirm CI green.
- [#4 2026-12-08T05:10:19Z session:spectral-fate-1207] on_attrib handler committed locally; watcher tests 17/17 on watchdog 6.0.0 and 7.1.1 (2 fail on 7.1.1 without it). Not pushed; close once CI is green after the push.
- [#5 2026-12-08T07:18:06Z session:spectral-fate-1207] CI green after push 2026-12-07: TiaCAD Tests run 48008400611 and Visual Regression 48008400767 pass on eca5245.


## TASK-TCAD-29 · Repo moved to Semantic-Infrastructure-Lab/tiacad: update origin and any old links

```yaml
status: done
priority: low
tags: [cleanup, docs]
created: '2026-12-07T21:50:03Z'
updated: '2026-12-07T22:10:43Z'
session: collapsing-cargo-1207
links:
  commits:
  - 5b50999158cbcf15827e5c0dc76e3ee62ed61918
notes_next: 2
```

GitHub reported the move on push, 2026-12-07; https://github.com/scottsen/tiacad.git still redirects.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:10:43Z session:collapsing-cargo-1207] origin set to https://github.com/Semantic-Infrastructure-Lab/tiacad.git; links in CHANGELOG, MIGRATION_GUIDE_V3 and docs/developer/README updated (archive left).


## TASK-TCAD-30 · Warn when a later boolean removes a feature added earlier (operation-order trap)

```yaml
status: done
priority: medium
tags: [validation, dsl]
created: '2026-12-07T22:26:11Z'
updated: '2026-12-22T01:43:09Z'
session: collapsing-cargo-1207
links:
  relates_to:
  - TCAD-DSL-3
  - TCAD-38
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 4
```

From the language review, 2026-12-07 (sticker_tray_rim.yaml). Rewriting the rim tray, I put the cavity subtraction after the union that added the rim, ribs, ramp and shelf; it would have deleted all four with no warning. Existing checks catch a subtract that removes 0 mm3 (TCAD-UX-7), not one that removes a whole earlier input. Candidate: when a difference's tool fully contains a part that an earlier union in the same chain added, warn and name both operations.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T05:01:25Z session:wecurosa-1207] 2026-12-07 (wecurosa-1207): keep, for language files only. In the language the order is one visible expression (tray = outer - cavity + ramp + ...), but the check is cheap there: warn when a subtract in one expression fully contains a piece an earlier + in the same expression added. Do it with TCAD-42 (default checks), not in the YAML parser.
- [#2 2026-12-08T22:27:14Z session:spectral-fate-1207] 2026-12-08: partly covered for language models by tiacad describe (TCAD-41): each join step reports a cutter that removes nothing, an addition that adds nothing, and one that floats. A warning in build/check for the 'later boolean removes an earlier feature' case is still open.
- [#3 2026-12-22T01:43:09Z session:azure-spectrum-1221] verify and describe warn when a later '-' removes all of an earlier '+', also across names. No hits on existing models. Not in the YAML path.


## TASK-TCAD-31 · Container idiom: an open box with separate wall and floor thickness

```yaml
status: rejected
priority: low
tags: [dsl, feature, examples]
created: '2026-12-07T22:26:13Z'
updated: '2026-12-12T21:48:02Z'
session: collapsing-cargo-1207
links:
  relates_to:
  - TCAD-24
notes_next: 4
```

From the language review, 2026-12-07 (sticker_tray_rim.yaml). Every sticker model starts as box minus a cavity box with hand-computed origins. finish: shell gives one uniform thickness, but the trays need wall 1.0 and floor 2.0. Options: shell with a per-face thickness (check OCCT support), or a stdlib component (tiacad://std/...) taking size, wall, floor and open faces. Then rewrite sticker_tray*.yaml with it and compare.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T02:27:16Z session:wecurosa-1207] Spec section 19 decision 2 recommends one shell thickness in version 1; box - box states wall and floor separately.
- [#2 2026-12-08T05:01:29Z session:wecurosa-1207] Superseded by the language (TCAD-38, docs/architecture/TIACAD_LANGUAGE_V2.md): inset(outer, wall=1, floor=2, open=[top]) is the container idiom, with separate wall and floor. Parked, not rejected: reopen only if the phase-3 decision gate keeps YAML.
- [#3 2026-12-12T21:48:02Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): superseded. inset(outer, wall=1, floor=2, open=[top]) is the container idiom; verified bbox 38x28x18 with its floor at 2.


## TASK-TCAD-32 · Investigate whether touching solids fuse reliably, so models can drop 0.2 mm overlap fudges

```yaml
status: rejected
priority: low
tags: [dsl, validation]
created: '2026-12-07T22:26:14Z'
updated: '2026-12-12T21:48:02Z'
session: collapsing-cargo-1207
notes_next: 4
```

From the language review, 2026-12-07 (sticker_tray_rim.yaml). The rim tray overlaps its rim and ribs 0.2 mm into the walls (wall - 0.2, rim_lip + 0.2) so the union fuses; this habit runs through the examples and clutters every coordinate. Test whether OCCT unions of exactly coplanar touching boxes and extrudes come out as one watertight component. If they do, document it and remove the fudges; if not, consider a union option that does the overlap for the author.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T05:01:26Z session:wecurosa-1207] Answered 2026-12-07: yes. Touching pieces fuse into one solid (the language rim tray fused its rim and ribs with no 0.2 mm overlaps, volume exact), and exactly flush cuts are clean in OCCT, float noise included; a cutter 1 um short leaves a membrane, hence TCAD-42. The fudges disappear in the language rewrite rather than being removed from the YAML (docs/architecture/TIACAD_LANGUAGE_V2.md R10).
- [#2 2026-12-08T05:01:26Z session:wecurosa-1207] Question answered (see note); removing the fudges from the YAML waits on the phase-3 decision gate, since the language rewrite removes them anyway.
- [#3 2026-12-12T21:48:02Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): question answered yes (note #1); verified again: two touching boxes join into 1 solid, 2000 mm^3. The YAML fudges go with YAML, so nothing is left to do.


## TASK-TCAD-33 · Let ${...} work unquoted inside [ ] and { }

```yaml
status: rejected
priority: low
tags: [yaml, dsl, ergonomics]
created: '2026-12-07T22:26:16Z'
updated: '2026-12-12T21:48:03Z'
session: collapsing-cargo-1207
links:
  relates_to:
  - TCAD-UX-10
  - TCAD-38
notes_next: 4
```

From the language review, 2026-12-07 (sticker_tray_rim.yaml). Every bracketed value must be written '${w}'; unquoted is a YAML parse error (TCAD-UX-10 only improved the message). The rim tray has about 60 quoted templates. Option: quote ${...} spans in the raw text before parsing (keeping line numbers for errors). Check for edge cases such as ${...} inside strings and the -${expr} case (KNOWN_LIMITATIONS #16).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:34:43Z session:immortal-gargoyle-1207] 2026-12-07 language review (docs/architecture/LANGUAGE_SIMPLIFICATION_2026-12-07.md) proposes S3 instead of a text preprocessor: evaluate bare strings in numeric fields as expressions (size: [tray_w, tray_l - 2 * wall, 10]); plain YAML already parses those as strings. 736 quoted templates in examples.
- [#2 2026-12-08T05:01:29Z session:wecurosa-1207] Superseded by the language (TCAD-38, docs/architecture/TIACAD_LANGUAGE_V2.md): the language has plain expressions, no ${...}. Parked, not rejected: reopen only if the phase-3 decision gate keeps YAML.
- [#3 2026-12-12T21:48:03Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): superseded. The language has plain expressions, no ${...}. (A ${} in a language file currently gives a misleading error: see the syntax-error task filed today.)


## TASK-TCAD-34 · One place for primitive dimensions: top level or parameters:, not both rules

```yaml
status: rejected
priority: low
tags: [dsl, cleanup]
created: '2026-12-07T22:26:17Z'
updated: '2026-12-12T21:48:03Z'
session: collapsing-cargo-1207
links:
  relates_to:
  - TCAD-20
  - TCAD-38
notes_next: 4
```

From the language review, 2026-12-07 (sticker_tray_rim.yaml). A box reads size from the part itself; cylinder, cone, sphere, torus and polygon read from parameters: when present and ignore the same keys beside it (now reported by known_keys). Two layouts for the same thing. Decide one (accept both and error only on a conflict, or migrate everything to top level with a scripts/migrations tool) and update YAML_REFERENCE.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T22:34:43Z session:immortal-gargoyle-1207] 2026-12-07 language review (docs/architecture/LANGUAGE_SIMPLIFICATION_2026-12-07.md): examples split 38/38 for cylinders (parameters vs top level). P4 table lists the other duplicate forms to consolidate.
- [#2 2026-12-08T05:01:29Z session:wecurosa-1207] Superseded by the language (TCAD-38, docs/architecture/TIACAD_LANGUAGE_V2.md): every primitive takes labelled keywords only. Parked, not rejected: reopen only if the phase-3 decision gate keeps YAML.
- [#3 2026-12-12T21:48:03Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): superseded. Every primitive takes labelled keywords only; box(size=...) is an error with a hint.


## TASK-TCAD-35 · Decide whether XZ sketches should extrude toward +Y

```yaml
status: rejected
priority: low
tags: [dsl, sketch]
created: '2026-12-07T22:26:18Z'
updated: '2026-12-12T21:48:03Z'
session: collapsing-cargo-1207
links:
  relates_to:
  - TCAD-23
  - TCAD-38
notes_next: 3
```

From the language review, 2026-12-07 (sticker_tray_rim.yaml). XY extrudes +Z and YZ +X, but XZ goes -Y (CadQuery's plane normal), so XZ profiles need reverse: true plus thought (YAML_REFERENCE flags it as the surprising one). Changing it is breaking: count XZ extrudes in examples, golden diff, migration note. Or keep it and add an explicit 'toward: +Y' that reads correctly.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T05:01:30Z session:wecurosa-1207] Superseded by the language (TCAD-38, docs/architecture/TIACAD_LANGUAGE_V2.md): every named plane extrudes toward its positive axis, and sides extrude outward. Parked, not rejected: reopen only if the phase-3 decision gate keeps YAML.
- [#2 2026-12-12T21:48:03Z session:platinum-glow-1211] Validated 2026-12-12 in the language (Scott: language adopted, YAML to be removed): superseded. Every named plane extrudes toward its positive axis; extrude(rect(XZ, ...), 4) verified at y 0 to 4.


## TASK-TCAD-36 · Share the tray body between sticker_tray_numbered.yaml and sticker_tray_rim.yaml

```yaml
status: done
priority: low
tags: [sticker-drawer, imports, examples]
created: '2026-12-07T22:26:19Z'
updated: '2026-12-08T06:40:02Z'
session: collapsing-cargo-1207
links:
  commits:
  - 2564a7609361ae10d625347a3bb4856bf7b1c7ff
notes_next: 4
```

From the language review, 2026-12-07 (sticker_tray_rim.yaml). The two models repeat the parameters, ramp, shelf, number inlay and cutouts; only the walls and rim differ. Try the component system (imports with parameter overrides) or a variant mechanism. Good test of whether reuse in TiaCAD is practical for a real family of parts; note what got in the way.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T02:27:15Z session:wecurosa-1207] Superseded 2026-12-07 (Scott): no shared body or rim toggle is needed. Trays 1-48 are printed; one tray design goes forward (rim or plain, chosen from the tray 49 print), and the other stays in git history. Close this when TCAD-17 picks the design.
- [#2 2026-12-08T05:01:25Z session:wecurosa-1207] 2026-12-07: tray 49 confirmed the rim tray's 1.0 mm walls, so the recommendation is rim going forward; close this when Scott confirms in TCAD-17.
- [#3 2026-12-08T06:40:02Z session:spectral-fate-1207] One tray design: the rim tray, chosen from the tray 49-52 prints; the plain design is in git history (18c93f2). No shared body needed.


## TASK-TCAD-37 · Two examples are geometrically wrong but pass their contracts: pcb_standoff_assembly (plate/PCB upright) and guitar_hanger_named_points (beam inside plate, arms float)

```yaml
status: done
priority: medium
tags: [examples, bug, contracts]
created: '2026-12-07T23:02:13Z'
updated: '2027-01-01T21:40:24Z'
session: immortal-gargoyle-1207
depends_on: [TCAD-44]
links:
  commits:
  - 234568b1a2c6441d441e5619f2b03404bc56f95c
notes_next: 12
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-07T23:02:13Z session:immortal-gargoyle-1207] Confirmed by building 2026-12-07. examples/pcb_standoff_assembly.yaml: size [100, 5, 80] stands the plate up (y -2.5..2.5, z -40..40), same for the PCB; standoffs at z 2.5..12.5 float beside it. The July fix b2c616a went into examples/trust/pcb_standoff_assembly.yaml only; the examples/ copy kept the bug and DSL-6's migration preserved it. guitar_hanger_named_points.yaml: beam centred inside the plate, arms off the beam float; only the plate is exported and checked. Contracts check one standoff / the plate, so both pass. Fix: correct the geometry (or rebuild in the new language), and make the contracts cover the assembly. Corrected PCB in docs/architecture/language_prototype/pcb_C.tcad. Also: decide whether the examples/ and examples/trust/ duplicates should exist.
- [#2 2026-12-08T00:00:20Z session:immortal-gargoyle-1207] Third case (2026-12-07): text_operation_multi_face.yaml. Each label is placed on the bounding-box face of the previous label's result, not the cube, so FRONT rises above the cube top (z to 17.21) and RIGHT hangs 9 mm off the cube edge (y to 24.19). Volume is right, so nothing flags it. Also pipe_sweep.yaml builds a 0-volume solid (titled KNOWN ISSUE); the prototype sweeps the same ring and path to a valid 565.487 mm3 pipe (language_prototype/sweep_C.tcad).
- [#3 2026-12-08T02:54:45Z session:wecurosa-1207] A third wrong example, found 2026-12-07 (wecurosa-1207): lego_brick_2x1.yaml builds the brick on its side (box size [L, height, width]: 16 x 9.6 x 8), cavity open toward +Y, studs on a side face, tubes poking through it; one solid, so nothing flags it. lego_brick_3x1.yaml builds the same way (24 x 9.6 x 9.6). Upright translation: docs/architecture/language_prototype/lego_C.tcad.
- [#4 2026-12-08T05:01:26Z session:wecurosa-1207] 2026-12-07 (wecurosa-1207) recommendation: do not patch the YAML; the language rewrite fixes these (v2/pcb.tiacad and v2/lego.tiacad are correct). Because the repo is public, add a one-line 'known wrong, see TCAD-37' header to the four files now, and delete examples/pcb_standoff_assembly.yaml (examples/trust/ holds the fixed copy).
- [#5 2026-12-08T05:19:48Z session:spectral-fate-1207] guitar_hanger_named_points intent rewritten correctly in v2: docs/architecture/language_prototype/v2/guitar.tiacad (plate on wall, beam on its face, arms raised 10 deg, one solid, position-checked). Candidate replacement when the YAML example is migrated.
- [#6 2026-12-22T01:43:11Z session:azure-spectrum-1221] 2026-12-21: KNOWN WRONG headers with a pointer to the correct language version added to the five example files. Not done: replacing them, which moves with the YAML migration because tests and goldens use them.
- [#7 2026-12-23T22:19:37Z session:azure-spectrum-1221] 2026-12-23: validation/T3_lego_2x1.tiacad is a sixth wrong example. Converted to the language it fails the sealed-void check (4 closed voids), as do lego_brick_2x1 (4) and lego_brick_3x1 (5); the YAML contracts never look for voids. examples/language/toy_brick.tiacad is the correct brick.
- [#8 2026-12-27T11:17:50Z session:azure-spectrum-1221] 2026-12-27: validation/T3_lego_2x1 replaced by examples/language/toy_brick.tiacad, golden STEP included.
- [#9 2027-01-01T04:56:43Z session:brave-unicorn-1231] 2026-12-31: a seventh wrong example: the screws of trust/pcb_standoff_assembly and language/pcb_assembly stood on the edge of the board (y 30 on a board 60 deep). Both fixed in 5ec73dd.
- [#10 2027-01-01T05:50:18Z session:brave-unicorn-1231] 2026-12-31: an eighth: guitar_hanger_with_holes.yaml has no holes. Both cutters miss the plate (0 mm3 removed); BooleanEffectRule says so, but the file has no expect: block and nothing ran the rule on it. examples/language/guitar_hanger is the correct one.
- [#11 2027-01-01T21:40:24Z session:brave-unicorn-1231] All eight wrong models are deleted or designed again in the language.


## TASK-TCAD-38 · Replace the YAML format with the text language in docs/architecture/TIACAD_LANGUAGE_SPEC.md (front end, converter, migrate 151 models, delete YAML parser)

```yaml
status: done
priority: medium
tags: [dsl, language, breaking]
created: '2026-12-08T00:02:56Z'
updated: '2027-01-01T23:05:19Z'
session: immortal-gargoyle-1207
links:
  commits:
  - 6bea7ea5826fd464bf2f55d53285bdf6fffb61ca
notes_next: 16
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T00:02:56Z session:immortal-gargoyle-1207] Spec drafted 2026-12-07 (immortal-gargoyle-1207); 16 prototype models build and match today's volumes. Waiting on Scott's go, plus the spec's open decisions (section 19). Supersedes the YAML-additions route in TCAD-DSL-3, TCAD-11 (cheap half), TCAD-33 and TCAD-34; TCAD-35 is resolved by the spec's extrude rule.
- [#2 2026-12-08T02:27:15Z session:wecurosa-1207] Plan reviewed and extended 2026-12-07 (wecurosa-1207). Spec adds marks (named points that move with a piece; place(p, point, to=)), relation contracts in expect (coaxial, clearance, no_overlap, flush; 11 models use relations today), slot/offset, and a phased plan (section 20): 0 finish prototype, 1 load_model() seam so YAML and the new language coexist (about 37 modules read TiaCADDocument), 2 front end producing TiaCADDocument, 3 tray model first (tray_batch.py interface: -p sticker_tray/number_inlay, --set number), 4 incremental build on the AST graph, 5 converter + migration, 6 delete YAML, 7 docs. Prototyped: bolted_C.tcad (bracket tilted 30 deg, bolt seated by mark, 4 relation checks pass, 3 broken variants fail). Section 19 now has a recommended answer for each of 5 decisions.
- [#3 2026-12-08T02:44:08Z session:wecurosa-1207] 2026-12-07 validation (wecurosa-1207): prototype rebuilt the sticker drawer fit check from 3 marked components, 136 YAML lines -> 20, volume exact, all 7 relation checks pass. Recommended path: phase 0, then phases 1-3 (seam, front end, tray model), then a decision gate before migrating the remaining models and deleting YAML (spec section 20.2).
- [#4 2026-12-08T02:54:45Z session:wecurosa-1207] Phase 0 done 2026-12-07 (wecurosa-1207): cone, torus, ellipse, ngon, slot, path (line/arc), shell (open/closed), offset (OCCT offset shape) prototyped and checked against hand-computed volumes; fit_check and lego brick goldens; section 19 accepted by Scott. Finding: adding built-ins broke models naming pieces shell/slot, so the built-in set is fixed before v1 (spec section 4). Phases 1-3 await Scott's go.
- [#5 2026-12-08T03:39:48Z session:wecurosa-1207] Phases 1-2 done 2026-12-07 (wecurosa-1207): loader.py seam (all callers), document.py, tiacad_core/language/ front end with export/colours/dependencies and expect() contracts incl. relations; 2499 tests pass. Open phase-2 tail: multi-export 3MF, assembly report in check, generated reference, debug bundle/differential for language. Next: phase 3 (tray model) in a fresh session.
- [#6 2026-12-08T04:02:54Z session:wecurosa-1207] 2026-12-07 later (wecurosa-1207): docs/architecture/TIACAD_LANGUAGE_GOALS.md written (agents write, humans review; ranked goals; non-goals incl. YAML compatibility; feature test). Scott: back-compat is not a goal. Proposed version-2 vocabulary before phase 3: named sides (top/front...), placement by relationship (on=, bottom=base.top), feature words (hole/pocket/cut), edges in words, row/grid/ring, conditional composition (nothing + if/else) once a real model needs it, declared component interfaces and pieces passed into components. Open for Scott: front = -Y?, functions or chaining?, interfaces + piece params in v2? Plan: one session prototyping v2 on the 23 models, side by side.
- [#7 2026-12-08T04:27:46Z session:wecurosa-1207] 2026-12-07 (wecurosa-1207, after /clear): v2 vocabulary written up in docs/architecture/TIACAD_LANGUAGE_V2.md and prototyped in docs/architecture/language_prototype/v2/ (proto_v2.py over the real evaluator; 14 models incl. rim_tray, fit_check, bolted, pcb, lego; 50/50 contracts, volumes exact vs v1; 19 negative models each name the fix). Rules: six side words (front = -Y), labelled sizes (3 of 6 TCAD-37 bugs were [x,y,z] order), same word reads/places/builds, tilt/turn instead of signed rotate (rotate x=+10 leans top to -Y), drill on a real flat face only, world points on sides with the side's coordinate checked (reverses spec 19.1), built-in words may be shadowed (plate 23, base 14, hole 9 model names), hint table for v1/OpenSCAD words, flush cutters (1 um short leaves a valid-solid membrane), inset(p, wall=, floor=, roof=, open=) takes thicknesses only (a position-taking draft was a silent trap). Decisions for Scott: V2 section 10, with confidence per item. Follow-ups: TCAD-39 side-by-side, TCAD-40 port (blocked on Scott), TCAD-41 describe, TCAD-42 default export checks.
- [#8 2026-12-08T06:14:43Z session:spectral-fate-1207] Version 2 vocabulary ported (TCAD-40 done 2026-12-07). Phase 3 (tray model in the language, tray_batch.py interface -p sticker_tray / -p number_inlay / --set number=N) is unblocked.
- [#9 2026-12-08T06:40:02Z session:spectral-fate-1207] Phase 3 done 2026-12-07 (spectral-fate-1207, 2564a76): examples/sticker_drawer/sticker_tray_numbered.tiacad is the one tray model and tray_batch.py's default; same solids as sticker_tray_rim.yaml (zero symmetric difference, numbers 1-150, inlay/wall overrides); trays 51-52 re-run: same STL volume/bbox and 55.85 g, slicer estimate +41 s from digit-wall triangulation. Both YAML trays and v2/rim_tray.tiacad deleted. Determinism/embedded-contract gates now load language files. Next: the decision gate (spec 20.2) before phases 4-7; phase-2 tail TCAD-41/42, multi-export 3MF.
- [#10 2026-12-08T22:27:14Z session:spectral-fate-1207] Phase 5 started 2026-12-08 (spectral-fate-1207), Scott's go: census and plan in docs/architecture/LANGUAGE_MIGRATION.md (149 YAML models: 114 mechanical, 5 imports, 5 face refs, 25 hand); acceptance tool scripts/compare_models.py; converter v0 (TCAD-44) accepts 31/140 buildable. Also this session: tiacad describe (TCAD-41), default export checks (TCAD-42). Decisions open for Scott: volume_tol=, retire feature demos (TCAD-45), multi-axis move.
- [#11 2026-12-11T04:25:41Z session:rainy-isobar-1208] 2026-12-10 (rainy-isobar-1208): language strengthened rather than migration advanced: where(a, b) edge selector, holes_in()/cylinders_in() feature checks, closed-void default check, kernel errors with line and advice, ring(along=). Benchmark baseline in eval/silent_failure_bench (122/122). Recommended order now in docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md (evaluation TCAD-48 before more migration).
- [#12 2026-12-11T05:06:18Z session:rainy-isobar-1208] 2026-12-10 plan review (rainy-isobar-1208): order adopted by Scott, evaluation before more migration. Gate written into spec 20.2 and LANGUAGE_MIGRATION.md; TCAD-44 held. TCAD-48 found not runnable/fair as set up (TiaCAD-only grader, self-shared hole measurement, no build123d, build123d-starting edit tasks, no claim capture, no placement tasks): prep is TCAD-49. Filed the untracked phases: TCAD-50 phase-2 tail, TCAD-51 phase 4, TCAD-52 phase 7, TCAD-53 stress-test gaps, TCAD-54 volume_tol decision.
- [#13 2026-12-11T07:30:22Z session:rainy-isobar-1208] Status 2026-12-10 (end of rainy-isobar-1208): phases 0-3 done; phase 5 (migration, TCAD-44) held behind the build123d evaluation. Evaluation prepared (TCAD-49 done); the run (TCAD-48) waits on Scott's model choice and spend approval. Open after it: TCAD-50 phase-2 tail, TCAD-51 phase 4, TCAD-52 phase 7 docs, TCAD-53 gaps, TCAD-54 volume_tol, TCAD-45 retire demos.
- [#14 2026-12-12T21:19:28Z session:platinum-glow-1211] 2026-12-12: Scott dropped the evaluation gate (TCAD-48 rejected: 'we like TiaCAD'). Phase 5 migration resumes (TCAD-44, TCAD-45), then phases 6-7.
- [#15 2027-01-01T23:05:19Z session:astral-radiation-0101] 2027-01-01 (astral-radiation-0101): phase 6 done. Engine, graph, schema and the helpers only it used are removed (about 16,500 lines of code and 25,800 of tests). tiacad convert stays one release; its tests hold 57 results recorded from the engine (fixtures/converter_expected.json). networkx stays: trimesh needs it. Last commit that reads both formats: 15bf54e. Phase 4 (TCAD-51) is the only phase left and has its own task.


## TASK-TCAD-39 · Old-vs-new side-by-side page of the v1 and v2 language models, for Scott to judge readability

```yaml
status: done
priority: medium
effort: 30m
tags: [dsl, language, review]
created: '2026-12-08T05:00:57Z'
updated: '2026-12-08T05:21:56Z'
session: wecurosa-1207
parent: TCAD-38
links:
  references:
  - docs/architecture/TIACAD_LANGUAGE_V2.md
notes_next: 2
```

The goals' feature test (write it both ways; the version a reviewer reads faster wins) has not been run for v2: the measurements show fewer positional vectors and signs, not faster reading (V2 section 10). Pair each docs/architecture/language_prototype/*.tcad with its v2/*.tiacad (rim tray, fit check, bolted, pcb, lego first), publish as a page, ask Scott to judge decisions 2 and 3 from it.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T05:21:56Z session:spectral-fate-1207] Side-by-side page published (private): https://claude.ai/artifact/1JMHQNtmFpwNmyQiQTJ53Z. Six pairs (rim tray, labels, bolted, pcb, fit check, guitar hanger), v1 hazards marked, the 7 V2 section 10 decisions with recommendations. Scott's readability verdict and answers are tracked on TCAD-40.


## TASK-TCAD-40 · Port the v2 vocabulary into tiacad_core/language/ and rewrite spec sections 6-10 from TIACAD_LANGUAGE_V2.md

```yaml
status: done
priority: medium
owner: '-'
effort: 1-2d
tags: [dsl, language]
created: '2026-12-08T05:00:58Z'
updated: '2026-12-08T06:14:43Z'
session: wecurosa-1207
parent: TCAD-38
links:
  references:
  - docs/architecture/TIACAD_LANGUAGE_V2.md
  - docs/architecture/language_prototype/v2/proto_v2.py
  commits:
  - 4bdf0e4668e130becac0805061bf22cc298ba299
notes_next: 6
```

After Scott decides V2 section 10. proto_v2.py is the reference: side words, labelled box/inset, place with sides/on=/marks, tilt/turn, row/ring/copies(offsets), drill, side planes with checked points, real-face rule, shadowing rule, hint table. The 14 v2 models replace the .tcad goldens in tiacad_core/tests/test_language/; v2/negative/ become error-message tests. Then phase 3 (tray model).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T05:01:12Z session:wecurosa-1207] Waits on Scott's answers to TIACAD_LANGUAGE_V2.md section 10 (decisions 1-6); TCAD-39 is the side-by-side to judge them from.
- [#2 2026-12-08T05:19:48Z session:spectral-fate-1207] Second-writer test 2026-12-07 (spectral-fate-1207): sweep, hull, guitar hanger written fresh from YAML, right on first build. Found a reversed tilt passes every contract kind; added side words as expect keys (top=, front=, cx= ...) and made unknown expect keys errors in proto_v2 (production already rejects them). New V2 decision 7; the port adds side keys to PIECE_CHECKS (tiacad_core/language/__init__.py) and testing/contracts.py. 61/61 checks, 21 negatives.
- [#3 2026-12-08T05:21:56Z session:spectral-fate-1207] Decisions now 7 (added: side words as expect keys). Side-by-side for judging them: TCAD-39 page.
- [#4 2026-12-08T06:01:16Z session:spectral-fate-1207] Scott 2026-12-07: yes to all 7 V2 section 10 decisions. Port started (spectral-fate-1207).
- [#5 2026-12-08T06:14:43Z session:spectral-fate-1207] Ported (spectral-fate-1207): evaluator speaks v2; 21 goldens (plate, loft, fairing, shapes added, exact), 21 negative models as error tests, side-word expect keys in contracts.py, touching replaces flush, proto_v2.py removed. Spec sections 2-16 and 19 rewritten. Remaining under TCAD-38: TCAD-41 describe, TCAD-42 default checks, phase 3 (tray model).


## TASK-TCAD-41 · tiacad describe FILE -p NAME: a piece's sides, sizes, marks, touches/overlaps and cut locations as text

```yaml
status: done
priority: medium
effort: 3h
tags: [dsl, language, agent-tools, cli]
created: '2026-12-08T05:00:58Z'
updated: '2026-12-08T06:52:23Z'
session: wecurosa-1207
parent: TCAD-38
links:
  references:
  - docs/architecture/TIACAD_LANGUAGE_V2.md
  commits:
  - 9d93587bf2a08cdfddb4861374e295e9f98f2b7f
notes_next: 3
```

V2 section 8 item 1: the tool most missed while writing the v2 models (bounding boxes were printed with throwaway scripts). Agents cannot judge renders, so spatial answers must be text. Include --json.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T05:19:48Z session:spectral-fate-1207] Needed again by a second writer: checking the guitar hanger's arm direction took a throwaway bbox script (V2 section 7).
- [#2 2026-12-08T06:52:23Z session:spectral-fate-1207] tiacad describe implemented (text and --json). First find: TCAD-43 (pcb screws inside the PCB).


## TASK-TCAD-42 · Default checks on every exported language piece: valid solid, volume > 0, one solid unless solids= says otherwise, no membrane thinner than 0.05 mm

```yaml
status: done
priority: medium
effort: 3h
tags: [contracts, language, validation, agent-tools]
created: '2026-12-08T05:00:59Z'
updated: '2026-12-08T06:47:58Z'
session: wecurosa-1207
parent: TCAD-38
links:
  references:
  - docs/architecture/TIACAD_LANGUAGE_V2.md
  commits:
  - c2bd107348d9de22ea3275f37e92ce17685c846a
notes_next: 2
```

V2 section 8 item 2 and R10. Evidence: pipe_sweep.yaml shipped a 0-volume solid (TCAD-37); a cutter 1 um short of a face leaves a membrane that is still one valid solid with one extra face (measured 2026-12-07), so dropping the 1 mm overshoot needs this check.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T06:47:58Z session:spectral-fate-1207] Default checks implemented: valid, volume > 0, membrane/slit < 0.05 mm, one solid unless solids= (count or [lo, hi], B-rep count). Empty joins are an error at their line.


## TASK-TCAD-43 · pcb golden: the screws end 0.5 mm inside a PCB that has no holes (screws overlap pcb by 14.137 mm^3)

```yaml
status: done
priority: low
effort: 30m
tags: [language, examples, correctness]
created: '2026-12-08T06:52:10Z'
updated: '2026-12-08T06:53:55Z'
session: spectral-fate-1207
links:
  relates_to:
  - TCAD-37
  commits:
  - ca534558f34ce2cb2721b93befc85044071d5ccf
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T06:52:17Z session:spectral-fate-1207] Found by tiacad describe -p screws (TCAD-41). screws = 16 mm shafts from the plate bottom (top z 13.5); the pcb is a plain box on the standoffs, so the tips sit 0.5 mm inside it (4 x pi 1.5^2 x 0.5 = 14.137). No contract checks screws against pcb. Fix: shorten the screws to end under the pcb, or drill the pcb; then add expect(no_overlap(screws, pcb)). Same class as TCAD-37 (geometrically wrong, contracts pass).
- [#2 2026-12-08T06:53:55Z session:spectral-fate-1207] Screws 12 mm; no_overlap(screws, pcb) and top=9.5 added; the 16 mm version fails them.


## TASK-TCAD-44 · tiacad convert: YAML to language converter for the mechanical bucket (114 files), accepted by scripts/compare_models.py

```yaml
status: done
priority: medium
effort: 2d
tags: [language, migration, converter]
created: '2026-12-08T20:34:27Z'
updated: '2027-01-01T22:44:46Z'
session: spectral-fate-1207
depends_on: [TCAD-48]
links:
  references:
  - docs/architecture/LANGUAGE_MIGRATION.md
  commits:
  - dc961eda032fc7f7c54c022d4d484b1de71c8d9f
notes_next: 15
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-08T20:52:33Z session:spectral-fate-1207] v0 committed 2026-12-08 (spectral-fate-1207): 31/140 buildable models accepted, 0 mismatches. First blockers: sketches 24, operation types 23 (pattern, finishing, text, hull), expect.tol volume 14 (decision for Scott in LANGUAGE_MIGRATION.md), constraints 8, imports 7, references 6, reference translates ~11. Run: scripts/convert_corpus.py [-v].
- [#2 2026-12-11T05:05:12Z session:rainy-isobar-1208] 2026-12-10: migration paused behind the evaluation gate (TCAD-49 prep, TCAD-48 run); LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md, spec 20.2.
- [#3 2026-12-12T21:19:27Z session:platinum-glow-1211] Unparked 2026-12-12: TCAD-48 rejected (Scott), so migration resumes; order in LANGUAGE_MIGRATION.md.
- [#4 2026-12-22T05:52:25Z session:azure-spectrum-1221] 2026-12-21: the language now rejects more (repeated keywords, d= with r=, unlabelled box sizes, expect with nothing to check); all converter tests still pass.
- [#5 2026-12-22T20:05:41Z session:azure-spectrum-1221] 2026-12-22 (be78af8): 45 of 122 buildable accepted, 0 mismatches (volume_tol, plus the YAML cone fix). Next blockers: sketches, then operations (pattern, finishing, text, hull), then constraints and imports.
- [#6 2026-12-23T22:19:37Z session:azure-spectrum-1221] 2026-12-23: 91 of 122 buildable accepted (was 45), 0 mismatches; acceptance now also requires the converted file's contracts to pass. Added sketches (extrude, revolve, sweep, loft), patterns, finishing, moves to a face, polygon primitive, colours, relations. The rest is listed with reasons in LANGUAGE_MIGRATION.md. Next: write the accepted files into the repo (stdlib and components first, so imports can follow), which moves tests and goldens with them.
- [#7 2026-12-27T07:30:24Z session:azure-spectrum-1221] 2026-12-26: the standard library (11 files) is in the language, read by use("std/...") and by YAML imports (bridge in component_importer). examples/components/ deleted (copies). Fixed: all four nuts had a bore that stopped halfway. Next: the models that import the library, sticker bin/divider/clip and the fit checks, then examples/validation/.
- [#8 2026-12-27T11:17:50Z session:azure-spectrum-1221] 2026-12-27: examples/validation (21 files) and the sticker drawer (tray, tower) converted; YAML copies of the sticker bin, divider, clip and fit checks deleted. The converter carries comments and writes checked formulas as numbers. 75 buildable YAML models left. Next: examples/trust, then the top of examples/ (the hardware importers component_import_demo, hardware_assembly_demo and both pcb_standoff_assembly are there).
- [#9 2027-01-01T04:18:47Z session:brave-unicorn-1231] 2026-12-31: examples/trust can convert now (TCAD-50 done): 12 of the 13 second-kernel models agree in converted form. By hand: pcb_standoff_assembly (imports), hull_spheres, linear_pattern (needs solids=5).
- [#10 2027-01-01T04:56:43Z session:brave-unicorn-1231] 2026-12-31: examples/trust is done (5ec73dd). Left: 46 YAML models at the top of examples/, 5 in thingiverse_rebuilds/. 20 + 5 convert as they are. Do not convert (24, decision for Scott: delete or rewrite): real parts awesome_guitar_hanger, v3_bracket_mount, hull_enclosure, multi_material_enclosure, ellipsoid_egg; built wrong (TCAD-37) pcb_standoff_assembly, guitar_hanger_named_points, lego_brick_2x1, lego_brick_3x1, text_operation_multi_face, pipe_sweep; demos of a YAML feature component_import_demo, hardware_assembly_demo, enhanced_metadata_demo, hull_simple, text_engraved, text_label, text_simple, text_operation_emboss_simple, text_operation_product_label, text_primitive_sign, text_primitive_simple, text_primitive_styles, text_primitive_vs_sketch. Two more (error_demo, dag_test_cycle) are broken on purpose.
- [#11 2027-01-01T05:50:18Z session:brave-unicorn-1231] 2026-12-31: the five real parts are designed again in examples/language (see LANGUAGE_MIGRATION.md). Left at the top of examples/: 41. 19 demos or wrong models wait for Scott's word to delete. Of the 20 that convert, guitar_hanger_with_holes is wrong too (TCAD-37): do not convert it, guitar_hanger replaces it.
- [#12 2027-01-01T21:40:24Z session:brave-unicorn-1231] 2027-01-01: 20 demos deleted (Scott). 26 of the 26 buildable YAML models left convert exactly: 19 at the top of examples/, 5 thingiverse_rebuilds, 2 negative_trust (YAML-engine tests, leave). Next: convert or fold the 24 into examples/language, then phase 6.
- [#13 2027-01-01T22:20:25Z session:astral-radiation-0101] 2027-01-01 (astral-radiation-0101): thingiverse_rebuilds/ converted (5 YAML files -> duck_call_38359.tiacad, symdiff 0 on all five, checks added); curved_vase designed again as examples/language/bud_vase. The 19 YAML left at the top of examples/ are measured, and wait for Scott's word to delete. Exact copies (symdiff 0): duck_call_insert=duck_call, mounting_plate_with_bolt_circle=bolt_circle_plate, pipe_sweep_simple=bent_pipe, transition_loft=square_to_round. Same design: egg (egg_cup), curved_vase (bud_vase), rounded_mounting_plate (bolt_circle_plate plus a fillet), bracket_with_hole, simple_box, simple_extrude. Wrong: chamfered_bracket (2 holes blind at 4 of 6 mm, 2 miss by 28 mm; the golden volume had locked it in), simple_guitar_hanger (plate lies flat, no screw holes), v3_simple_box (exports only the top box), dag_test_simple (top adds nothing), bottle_revolve (solid). Demos, pieces piled at the origin: color_demo, color_showcase, multi_material_demo; formats_demo. Deleting them touches test_example_contracts, test_geometry_validation, test_assembly_validator, test_boolean_effect_rule, test_threemf_integration, test_cli_verify, test_describe, test_loader, golden_hashes, visual refs, benchmark_performance, render_demos, render_grid_demos, YAML_REFERENCE.
- [#14 2027-01-01T22:44:46Z session:astral-radiation-0101] 2027-01-01 (astral-radiation-0101): the 19 deleted (Scott), with 13 generated STL/PNG files. tests/fixtures/every_yaml_feature.yaml (12 pieces, volumes by hand, each converted and compared at symdiff 0) now covers the YAML engine and tiacad convert. Phase 5 is done; only phase 6 (remove the engine, TCAD-38) is left: ask Scott first.


## TASK-TCAD-45 · Retire the YAML feature demos (constraints, auto-references, anchors, align_to_face; 20 files incl. T4_constraint_*, N1, N7) instead of converting them

```yaml
status: done
priority: medium
owner: scott
effort: 1h
tags: [language, migration]
created: '2026-12-08T20:34:33Z'
updated: '2026-12-22T20:05:40Z'
session: spectral-fate-1207
depends_on: [TCAD-48]
links:
  commits:
  - be78af8102705e24f0dd65c7cfa992de89459129
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T07:30:31Z session:rainy-isobar-1208] Needs Scott's confirmation (retire the 20 demos instead of converting them) and is a migration step, so it also waits on the TCAD-48 result.
- [#2 2026-12-12T21:19:27Z session:platinum-glow-1211] 2026-12-12: no longer waits on TCAD-48 (rejected). Still Scott's call: retire the 20 YAML feature demos instead of converting them.
- [#3 2026-12-22T20:05:40Z session:azure-spectrum-1221] Scott approved 2026-12-22. 20 files deleted; the YAML engine's own tests cover those features until phase 6.


## TASK-TCAD-46 · Language: ring() turns only about the vertical, and its axis=/along= hints loop

```yaml
status: done
priority: medium
effort: 2h
tags: [language, bug]
created: '2026-12-11T01:08:53Z'
updated: '2026-12-11T01:38:50Z'
session: rainy-isobar-1208
links:
  commits:
  - be8f76e151e2a5077ab65a2aba322c017ca8cafc
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T01:38:50Z session:rainy-isobar-1208] Fixed in be8f76e; tests in test_front_end.py.


## TASK-TCAD-47 · Language: kernel failures (BRep_API) report no line and no fix

```yaml
status: done
priority: medium
effort: 3h
tags: [language, bug]
created: '2026-12-11T01:08:54Z'
updated: '2026-12-11T01:38:50Z'
session: rainy-isobar-1208
links:
  commits:
  - be8f76e151e2a5077ab65a2aba322c017ca8cafc
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T01:38:50Z session:rainy-isobar-1208] Fixed in be8f76e; tests in test_front_end.py.


## TASK-TCAD-48 · Evaluate TiaCAD against build123d with fresh agents on eval/silent_failure_bench (silent failures, success)

```yaml
status: rejected
priority: high
owner: scott
effort: 2h
tags: [language, evaluation]
created: '2026-12-11T01:57:04Z'
updated: '2026-12-12T21:19:27Z'
session: rainy-isobar-1208
depends_on: [TCAD-49]
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T01:57:07Z session:rainy-isobar-1208] Method: the benchmark's own harness (vendored in eval/silent_failure_bench/upstream/) runs both arms with the same model, claim contract and measurement; agents are API calls made by run_eval.py, not Claude Code sub-agents. 16 tasks (13 published + 3 placement), single_shot and tool_use, 3 seeds: 96 attempts per arm. Silent-failure and success rates per arm; decision rule in eval/silent_failure_bench/PROTOCOL.md.
- [#2 2026-12-11T05:47:13Z session:rainy-isobar-1208] 2026-12-10: prep done (TCAD-49). Protocol: eval/silent_failure_bench/PROTOCOL.md. Needs Scott: confirm model (claude-haiku-5-5 proposed: a strong model is at the build123d ceiling on these tasks) and approve the pilot (build123d arm, 1 seed, 32 attempts, cents), then the full run (both arms, 3 seeds, est. about $2 on Haiku 5.5). API key: tia secrets get anthropic:api_key; pip install anthropic into .venv-build123d.
- [#3 2026-12-12T21:19:27Z session:platinum-glow-1211] Scott 2026-12-12: not running it. 'We like TiaCAD' - the language is adopted on judgment and in-production use (sticker trays, spool holder), so the evaluation gate from 2026-12-10 is dropped. The harness (eval/silent_failure_bench/, TCAD-49) stays in the repo, unrun, in case a measurement is wanted later.


## TASK-TCAD-49 · Prepare the TCAD-48 evaluation: neutral STEP grader, build123d venv, grader checked on the reference solutions, TiaCAD starts for edit tasks, claim-recording brief, placement tasks, threshold fixed in advance

```yaml
status: done
priority: high
effort: 4h
tags: [language, evaluation]
created: '2026-12-11T05:04:53Z'
updated: '2026-12-11T05:47:13Z'
session: rainy-isobar-1208
parent: TCAD-38
links:
  references:
  - docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md
  - eval/silent_failure_bench/README.md
  blocks:
  - TCAD-48
  commits:
  - 56b52db98777c5c93af4f986ca8117259143a483
notes_next: 2
```

TCAD-48 is not runnable or fair as set up (review 2026-12-10). (1) scripts/grade_silent_failure_bench.py loads .tiacad only: grade exported STEP from both sides with one measurement. (2) build123d is not installed: separate venv. (3) Holes/cylinders are measured with tiacad_core.language.features, the code the TiaCAD agent self-checks with: validate it against the benchmark's own extractor and ref_solutions (not copied yet), or use theirs. (4) T4-bushing-bore-edit and T4-flange-8bolt-edit start from build123d code: write equivalent TiaCAD starting models before any run. (5) Silent failure = agent claims done and grader fails: the brief must record each final claim. (6) The 13 tasks are turned/drilled parts: add 3-5 tasks exercising placement, joins and fillets after a join (enclosure + lid, filleted bracket) with checks written before either side runs. (7) Fix the decision threshold in advance; 13x3 runs make a 1-2 failure difference noise. No agents or model cost in this task.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T05:47:13Z session:rainy-isobar-1208] Harness, 16 tasks, measurement checks and PROTOCOL.md. Findings: the benchmark ships its harness, so both arms use it unchanged; build123d 0.14 breaks its extractor (pinned 0.11.1, same OCP as TiaCAD); Sonnet 4.6 is at the ceiling with build123d on these tasks (39/39 with feedback), so the run uses a small model after a ceiling pilot; TiaCAD's feature finder missed an inside fillet.


## TASK-TCAD-50 · Language phase-2 tail: differential tester (testing/differential.py) and contracts.discover_models_with_expect still read YAML directly

```yaml
status: done
priority: medium
effort: 3h
tags: [language]
created: '2026-12-11T05:05:06Z'
updated: '2027-01-01T04:18:47Z'
session: rainy-isobar-1208
parent: TCAD-38
links:
  references:
  - docs/architecture/TIACAD_LANGUAGE_SPEC.md
  commits:
  - ba0012373b0127bc37835b5ce76ac8240dacb8f4
notes_next: 3
```

Left open when phase 2 closed (spec section 20.2, phase 2 'Still open'; TCAD-38 note 5). Also phase-1 leftovers: cli/_common.py's default part ignores export's choice; contracts.discover_models_with_expect and testing/differential.py read YAML directly.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T05:52:25Z session:azure-spectrum-1221] 2026-12-21 (dcce1df, 4852fcb): done here: a 3MF holds the exports (it held every named piece, cutters included), exports that share volume fail unless may_overlap, reference generated from the function table, debug bundle for language files. Left: testing/differential.py and contracts.discover_models_with_expect still read YAML directly.
- [#2 2027-01-01T04:18:47Z session:brave-unicorn-1231] discover_models_with_expect already read language files. Second-kernel check: testing/differential_language.py, every named piece (volume, six sides, centre of mass). Profiles and fillets have no second version: TCAD-82.


## TASK-TCAD-51 · Language phase 4: incremental build (watch, debug, build cache) on the AST name graph

```yaml
status: future
priority: medium
effort: 2d
tags: [language]
created: '2026-12-11T05:05:07Z'
updated: '2027-01-02T04:28:44Z'
session: rainy-isobar-1208
parent: TCAD-38
links:
  references:
  - docs/architecture/TIACAD_LANGUAGE_SPEC.md
notes_next: 3
```

Spec section 20.2 phase 4: an edit rebuilds the changed name and the names downstream of it. Today watch rebuilds the whole model on each save and runs its checks, following use() files, in well under a second on today's models. Worth doing when a real model makes that slow. The dependency graph is already on TiaCADDocument (dependencies, sources).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
_(no notes yet)_


## TASK-TCAD-52 · Language phase 7: LANGUAGE_REFERENCE.md (partly generated from the function table) replaces YAML_REFERENCE; rewrite TUTORIAL, EXAMPLES_GUIDE, GLOSSARY; trim the project card's YAML syntax traps

```yaml
status: done
priority: medium
effort: 1d
tags: [language, docs]
created: '2026-12-11T05:05:07Z'
updated: '2026-12-22T05:52:25Z'
session: rainy-isobar-1208
depends_on: [TCAD-48]
parent: TCAD-38
links:
  references:
  - docs/architecture/TIACAD_LANGUAGE_SPEC.md
  commits:
  - 4852fcbaed65d5727090dec2a5bc94889da73f61
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-12T21:19:28Z session:platinum-glow-1211] 2026-12-12: no longer waits on TCAD-48 (rejected); the language is adopted, so the reference can be written.
- [#2 2026-12-22T05:52:25Z session:azure-spectrum-1221] LANGUAGE_REFERENCE.md is generated from tiacad_core/language/reference.py (also tiacad help); TUTORIAL, GLOSSARY, CLI.md rewritten; EXAMPLES_GUIDE replaced by examples/README.md and examples/language/README.md; project card updated. YAML_REFERENCE stays until TCAD-38 phase 6.


## TASK-TCAD-53 · Language gaps from the 2026-12-10 stress test, each waiting for a real model: where() misses a cut's inner corners, no slot/pocket/boss feature checks, sweep follows polylines only, no computed outlines (involute gear)

```yaml
status: future
priority: medium
tags: [language]
created: '2026-12-11T05:05:08Z'
updated: '2027-01-02T04:28:44Z'
session: rainy-isobar-1208
links:
  references:
  - docs/architecture/LANGUAGE_STRENGTH_RESEARCH_2026-12-10.md
  - KNOWN_LIMITATIONS.md
notes_next: 5
```

Per TIACAD_LANGUAGE_GOALS.md a feature goes in when a named real model needs it. Record the forcing model here before building any of these. Computed outlines: a vetted std/ component, not programming in model files (research doc, last paragraph).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T05:05:12Z session:rainy-isobar-1208] No forcing model yet.
- [#2 2026-12-11T05:47:13Z session:rainy-isobar-1208] 2026-12-10 forcing case: eval/silent_failure_bench/models/T3-bracket-fillet.tiacad. No check word states a fillet (an inside round is a concave partial cylinder: not a hole, not an outward cylinder) and describe does not list it; only the volume checks it (1.07% for R5 x 60). It was held back so the language was not tuned to an evaluation; that evaluation was dropped 2026-12-12 (TCAD-48), so this now waits only for a real model.
- [#3 2026-12-22T00:19:05Z session:primeval-satyr-1220] 2026-12-21 second forcing case for 'no slot/pocket checks': a private mount model. Workaround that worked: model what passes through as a piece (a connector box) and expect(no_overlap(mount, connector)); it failed at 29.7 for a 30 mm connector against a 28 mm slot and at 96 for slot_h=7. It states intent but is not a feature check, and a pocket's depth had to be probed with a thin column (spec section 13).
- [#4 2026-12-23T21:19:14Z session:azure-spectrum-1221] 2026-12-23: slots, polygons, paths, ngons and ellipses drawn on a side now use points of the model (they were measured from the face centre, a bug). The gaps listed here are otherwise unchanged; the current list for users is the rewritten KNOWN_LIMITATIONS.md.


## TASK-TCAD-54 · Decide: volume_tol= keyword in expect() (14 YAML models with tight volume tolerances; the benchmark's +-8% volume ranges)

```yaml
status: done
priority: medium
owner: scott
effort: 1h
tags: [language, migration, decision]
created: '2026-12-11T05:05:08Z'
updated: '2026-12-22T20:05:41Z'
session: rainy-isobar-1208
links:
  references:
  - docs/architecture/LANGUAGE_MIGRATION.md
  commits:
  - be78af8102705e24f0dd65c7cfa992de89459129
notes_next: 3
```

Recommendation: add volume_tol= (relative). Two forcing cases now: LANGUAGE_MIGRATION.md 'Decision needed: expect.tol' and eval/silent_failure_bench/README.md (volume ranges the models' own checks cannot say).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-11T05:05:12Z session:rainy-isobar-1208] Scott's decision.
- [#2 2026-12-22T20:05:41Z session:azure-spectrum-1221] Scott approved 2026-12-22. volume_tol= is absolute, in mm^3, not relative as recommended above: all 14 models state mm^3, and tol= is absolute too. A percentage is written as the number it comes to.


## TASK-TCAD-55 · Spool holder base (examples/spool_holder): 3 lb slot 1/8-1/4 in too wide, plate curled; revise and reprint

```yaml
status: backlog
priority: medium
effort: 2h
tags: [printing, spool-holder]
created: '2026-12-12T21:11:26Z'
updated: '2026-12-27T20:38:18Z'
session: platinum-glow-1211
notes_next: 5
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-12T21:11:38Z session:platinum-glow-1211] 2026-12-12 first print (blue slot 4, 0.4 nozzle, 5 wall loops, 15% gyroid, 0.2 layers, no tower; 6h32m, 290.7 g, wall check OK, no brim): 'okay'. 1 lb position (holders 2.5 in apart) fits the 1 kg spool well; 3 lb position (4 in) is 1/8-1/4 in too wide; the big bottom plate curled/lifted a bit off the bed at the edges. Geometry: the two 1 in x 6.5-7 in wheel holders stand one under each flange, so slot spacing = spool width; left slot fixed, right holder in the middle slot (1 lb) or right slot (3 lb); no shim.
- [#2 2026-12-12T21:11:38Z session:platinum-glow-1211] Plan: (1) set width_3lb to about 3.8125 in (96.8 mm), or the measured 3 lb flange-to-flange width (Scott to measure); (2) fillet the plate's 4 vertical corners (~10 mm) and re-slice with a 6-8 mm brim, PLA door-open rule per PRINTERS.md, clean bed; (3) if it still lifts, cut windows in the empty plate between the slots; (4) measure the real holder's height (stand-ins assume 50 mm) and whether a 6.5 in holder is too loose in the 7 in slot; (5) check the plate sits flat on the floor. Model: examples/spool_holder/spool_holder.tiacad (gcode kept in examples/spool_holder/printing/, not committed).
- [#3 2026-12-12T22:17:54Z session:platinum-glow-1211] 2026-12-12: spool_holder_base gcode still on the USB stick (already printed); remove it next time the stick is in.
- [#4 2026-12-27T20:38:18Z session:azure-spectrum-1221] 2026-12-27: spool_holder_base gcode removed from the USB stick; the copy in examples/spool_holder/printing/ is kept.


## TASK-TCAD-56 · A syntax error in a language file is misread as YAML: misleading error with no line (spec section 14 promises file and line)

```yaml
status: done
priority: high
effort: 1h
tags: [language, errors]
created: '2026-12-12T21:48:07Z'
updated: '2026-12-12T22:19:34Z'
session: platinum-glow-1211
links:
  commits:
  - ae9019b553e8840379c50be8deee4003e380af11
notes_next: 4
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-12T21:48:16Z session:platinum-glow-1211] Repro 2026-12-12: 'plate = box(width=10, depth=10, height=2' (missing paren) -> "Error in syn1.tiacad / Unexpected error during parsing: 'str' object has no attribute 'get'"; 'box(width=W, depth=10 height=2)' (missing comma) -> 'Invalid YAML: expected <document start>'; 'box(width=${w}, ...)' -> the same 'str' error. Cause: tiacad_core/loader.py detect_format returns YAML on any SyntaxError, so the YAML parser gets a language file. Proposed fix: on SyntaxError, try yaml.safe_load and return YAML only if it gives a mapping (every YAML model is one); otherwise LANGUAGE, so the front end reports the syntax error with its line. Check the 36 YAML files named .tiacad and every .yaml still detect as YAML (all are mappings), and add tests for the three repros. Matters most for agents: a typo is the commonest error and currently gives no line.
- [#2 2026-12-12T21:51:44Z session:platinum-glow-1211] Fixed in the working tree 2026-12-12, not yet committed: loader.detect_format routes a non-Python file to the language when a line starts with 'name =' or export(/expect( (YAML top-level keys end in ':'), so the front end reports 'FILE:LINE: not valid TiaCAD syntax: ...'; a leftover ${...} also gets 'write the expression plainly'. Tests: tiacad_core/tests/test_loader.py (3 broken-language repros detect as language, 3 broken YAML files stay YAML, 3 load_model messages name the line). Full suite 2680 passed; detection over the repo unchanged (116 .yaml + 36 YAML-content .tiacad still YAML). Close with tt done TCAD-56 --commit <hash> when committed.
- [#3 2026-12-12T22:19:34Z session:platinum-glow-1211] Committed: syntax errors in language files report FILE:LINE.


## TASK-TCAD-57 · cylinder()/cone() height= should hint 'write length=' like box(size=) does

```yaml
status: done
priority: low
effort: 15m
tags: [language, errors]
created: '2026-12-12T21:48:07Z'
updated: '2026-12-22T01:43:10Z'
session: platinum-glow-1211
links:
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-12T21:48:16Z session:platinum-glow-1211] 2026-12-12: cylinder(d=10, height=5) -> 'cylinder() has no height' with no hint; box(size=...) answers 'write width=, depth=, height= ...'. Add to HINTS in tiacad_core/language/evaluator.py (keyword hints are keyed by word, so 'height' needs a per-function key, e.g. cylinder.height / cone.height -> 'length= with along= for its direction'), plus an error test in the negative goldens. Replaces the language half of TCAD-14.
- [#2 2026-12-22T01:43:10Z session:azure-spectrum-1221] cylinder(height=) and cone(height=) hint length=.


## TASK-TCAD-58 · Drawer spacer (examples/sticker_drawer/drawer_spacer.tiacad): print 4 and judge the fit in the drawers

```yaml
status: backlog
priority: medium
effort: 30m
tags: [printing, sticker-drawer]
created: '2026-12-12T22:17:49Z'
updated: '2026-12-12T22:17:54Z'
session: platinum-glow-1211
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-12T22:17:54Z session:platinum-glow-1211] 2026-12-12: spacers sit at the back of each drawer so the trays sit forward, where they are easy to reach. Design: comb, 19.25 x 2.125 x 0.75 in (height only has to stop the tray bottoms), 1.2 mm front wall + end walls + 4 ribs, no back wall/top/bottom/infill; two halves per spacer (bed is 256 mm). All 8 halves (4 spacers) on one plate printed on their side: white slot 2, 0.4 nozzle, 2 loops, 0% infill, 3 top/3 bottom (needed: the flat front wall slices empty without them), 4h06m, 127 g. On the USB stick as drawer_spacer_comb_8halves_WHITE_slot2_04.gcode (cmp OK). To judge: halves butt cleanly, trays sit forward enough, nothing flexes. Record the result in examples/sticker_drawer/README.md 'Drawer spacer'.


## TASK-TCAD-59 · Validator flags every named intermediate in a .tiacad model: 'defined but never positioned or exported' and 'built but never used' (30 warnings on sticker_tray_numbered, 18 on a printed mount model) though each is used by a later expression

```yaml
status: done
priority: medium
effort: 3h
tags: [validation, language, dx]
created: '2026-12-22T00:18:59Z'
updated: '2026-12-22T01:43:09Z'
session: primeval-satyr-1220
links:
  references:
  - KNOWN_LIMITATIONS.md
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 2
```

Found 2026-12-21 reviewing a private printed-mount model. tiacad render prints 'Validation passed: 0 errors, 30 warnings' on the production tray, so a real warning would be lost in the noise. The AssemblyValidator rules (UnusedPartsRule, MissingPositionRule, the export rule) are YAML-era: they do not see a name used inside a language expression. KNOWN_LIMITATIONS #20 exempts only names starting with underscore (YAML placeholders). Fix: in language models a name read by a later expression or expect() is used; flag only a name that nothing reads. Add a test with the sticker tray (expect 0 warnings) and a model with a truly dead piece.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:43:09Z session:azure-spectrum-1221] A name read by any expression, check or export is used. Language models went from about 224 warnings to 1, a real unused piece in v2/constraints.tiacad.


## TASK-TCAD-60 · thickness_min and the printability wall estimate report ~0 mm at the edge of a through-wall slot, so thickness_min cannot be used on a part with a slot

```yaml
status: rejected
priority: medium
effort: 3h
tags: [validation, contracts, printing]
created: '2026-12-22T00:19:00Z'
updated: '2026-12-22T01:43:10Z'
session: primeval-satyr-1220
notes_next: 2
```

Found 2026-12-21: a private mount model (1.6 mm walls, a 28 x 12 mm slot through the bottom wall). expect(mount, thickness_min=1.5) fails with 'thinnest sampled 0.0011 mm near (11.92, 1.60, 2.96)'; tiacad build advisory says 'thinnest sampled 0.00 mm near (20.0, 1.6, 2.9)'. Both points lie on the slot's edge/opening, not in material. The walls are 1.6 mm. A sample whose inward ray leaves the part at once (on an opening's boundary) should be dropped or nudged, not counted. Repro: tiacad verify on the model with thickness_min=1.5 added to the mount's expect.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:43:10Z session:azure-spectrum-1221] 2026-12-21: the check was right. The point is a real knife edge: a slot that stopped at the wall left the foot of the pocket's rounded floor corner, tapering to 0. Cutting the slot 1 mm further gives 1.60 mm; a plain slotted box reads its true wall. Quickstart now says to look for a knife edge.


## TASK-TCAD-61 · no_overlap / clearance failure says only 'off by 17.6 (tol 1.0)': no units, no location, no volume

```yaml
status: done
priority: low
effort: 2h
tags: [contracts, dx]
created: '2026-12-22T00:19:01Z'
updated: '2026-12-22T01:43:09Z'
session: primeval-satyr-1220
links:
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 2
```

Found 2026-12-21 (a private mount model): expect(no_overlap(mount, display)) failed 'off by 17.6166 (tol 1.0)'. It took a manual experiment to learn that it was the pocket's rounded floor corner cutting into a sharp-cornered display envelope. Report the overlap volume in mm^3 and the bounding box of the overlap, and say what tol is.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:43:09Z session:azure-spectrum-1221] no_overlap failures give shared volume in mm^3, what is allowed and where; other relations say mm.


## TASK-TCAD-62 · Contract relation for containment / one-sided limits: a piece sits inside another, or a side is at most N (a display envelope deeper than the pocket passes no_overlap)

```yaml
status: future
priority: low
effort: 1d
tags: [contracts, language]
created: '2026-12-22T00:19:01Z'
updated: '2026-12-22T00:19:13Z'
session: primeval-satyr-1220
links:
  relates_to:
  - TCAD-53
notes_next: 2
```

Forcing model: a private mount model. display = a box the display's size; expect(no_overlap(mount, display)) passes with disp_d=21 although the display then sticks out 2 mm above the lip, because sticking out is not an overlap. expect(display, top=20) restates the number. Wanted: expect(inside(display, pocket_volume)) or top<= / bottom>= keys. Per TIACAD_LANGUAGE_GOALS.md record any other model that needs it before building; see also TCAD-53 (no slot/pocket checks).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T00:19:13Z session:primeval-satyr-1220] waits for a second model that needs it (TIACAD_LANGUAGE_GOALS.md)


## TASK-TCAD-63 · Probe a reference mesh: no tool reads dimensions off an STL (opening size, wall and floor thickness, slot extents); trimesh section/ray fail in .venv for lack of shapely and rtree

```yaml
status: backlog
priority: low
effort: 1d
tags: [cli, dx]
created: '2026-12-22T00:19:02Z'
updated: '2027-01-02T04:28:44Z'
session: primeval-satyr-1220
```

Forcing case 2026-12-21: a free third-party mount STL was the best dimension source, and reading it took hand-written numpy ray casts. 'tiacad probe FILE.stl' would do it: overall size, sections at fractions of each axis with loop extents, solid stretches along a line. tiacad_core/validation/section_probe.py already does planes and lines on a mesh with a VTK locator, so neither shapely nor rtree (both absent from .venv) is needed: start by letting 'tiacad section' take an STL.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
_(no notes yet)_


## TASK-TCAD-64 · Language docs: say how to share numbers between models (a numbers-only component read as dims.sw_w) and to use one component several times with different parameters

```yaml
status: done
priority: low
effort: 1h
tags: [docs, language]
created: '2026-12-22T00:19:03Z'
updated: '2026-12-22T01:43:10Z'
session: primeval-satyr-1220
links:
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 2
```

Verified 2026-12-21 in a private mount model: use('./dims.tiacad').sw_w returns the number, and use('./stub.tiacad', clr=0.2).stub three times gives three different stubs. LANGUAGE_QUICKSTART.md only shows use('other.tiacad', param=value) in one line, and spec section 11 only mentions passing a component's own numbers. Add both as examples; they replace copy-pasted blocks and keep two models from drifting.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:43:10Z session:azure-spectrum-1221] LANGUAGE_QUICKSTART.md, 'use() reads another model'.


## TASK-TCAD-65 · tiacad render/validate help still says 'Input YAML file' / 'Validate YAML files' though they take .tiacad

```yaml
status: done
priority: low
effort: 30m
tags: [cli, docs]
created: '2026-12-22T00:19:03Z'
updated: '2026-12-22T01:43:10Z'
session: primeval-satyr-1220
links:
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:43:10Z session:azure-spectrum-1221] Help says model file (.tiacad or .yaml).


## TASK-TCAD-66 · Print orientation, supports and the nozzle live only in a model's docstring (a display mount: back-down, supports under a 3.5 mm lip)

```yaml
status: future
priority: low
effort: 1d
tags: [printing, language]
created: '2026-12-22T00:19:04Z'
updated: '2026-12-22T00:19:14Z'
session: primeval-satyr-1220
```

Idea, not scheduled: no place in a .tiacad file to say how a part is meant to be printed or what the printability advisory should accept, so the advisory's 'overhangs ... supports likely' is read, then ignored every time. Candidates: export(p, print_up=back) and an expect key for accepted overhang area. Wait for a second model with the same need, per TIACAD_LANGUAGE_GOALS.md.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
_(no notes yet)_


## TASK-TCAD-67 · fillet radius too large: the error is the generic kernel message; say the limit (a slot 7 high with r=4 fails 'BRep_API: command not done')

```yaml
status: done
priority: low
effort: 2h
tags: [errors, dx]
created: '2026-12-22T00:19:05Z'
updated: '2026-12-22T01:43:10Z'
session: primeval-satyr-1220
links:
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 2
```

Found 2026-12-21: the mount model slot fillet r=4 with --set slot_h=7. The message already suggests a smaller r but not how small. Report the limiting face's width or half the smaller dimension of the box being filleted.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:43:10Z session:azure-spectrum-1221] fillet and chamfer search for the largest size that works and name it.


## TASK-TCAD-68 · gcode_wall_check.py reports MISSING WALL on a sliced part with supports (a false alarm): support-only layer markers at offset z are picked as the layer to compare

```yaml
status: done
priority: medium
effort: 1h
tags: [printing, validation]
created: '2026-12-22T00:27:33Z'
updated: '2026-12-22T01:27:01Z'
session: primeval-satyr-1220
links:
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

2026-12-21, a private mount model: sliced with enable_support=1. The ;Z: markers include support layers at slightly different z (0.557 vs 0.56), and check() picks the nearest marker, a support-only layer, so 45% coverage and 'WALLS MISSING: do not print'. Ignoring Support, Support interface and Support transition in IGNORED_TYPES gives 100% coverage, worst gap 0.59 mm. Fix that, and note in PRINTERS.md how to slice with supports (--process enable_support=1 support_type='normal(auto)' support_on_build_plate_only=1; slice_orca has no flag for it).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:01Z session:azure-spectrum-1221] Support moves are ignored by prefix; the supported mount slice that raised the false alarm now passes. Test: test_support_only_layers_do_not_hide_the_walls.


## TASK-TCAD-69 · tiacad render of a model with several export()s shows helper pieces (display, probes) instead of the exports

```yaml
status: done
priority: low
effort: 2h
tags: [render, dx]
created: '2026-12-22T00:27:34Z'
updated: '2026-12-22T01:43:09Z'
session: primeval-satyr-1220
links:
  commits:
  - 6b23e4474a079e1718375a3f99f8383940281686
notes_next: 2
```

2026-12-21, a private mount model has export(mount) and export(label_text) plus unexported helper pieces. tiacad render (no --section) labelled the parts display, connector, floor_probe, lip_probe and drew no mount or label; with one export it drew the mount. render also has no -p NAME.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:43:09Z session:azure-spectrum-1221] render draws the exports. Cause: a probe built from the export made it look like an intermediate. Added -p NAME (repeatable), also with --section. Black parts were flat silhouettes; now drawn gray.


## TASK-TCAD-70 · One general print command: model to checked G-code for any part, not just the sticker trays

```yaml
status: done
priority: high
effort: 2d
tags: [printing, dx]
created: '2026-12-22T01:19:09Z'
updated: '2026-12-22T01:27:02Z'
session: azure-spectrum-1221
links:
  references:
  - docs/developer/PRINTERS.md
  - scripts/slice_orca.py
  - scripts/tray_batch.py
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

Today each export is built by hand, centred, sliced with scripts/slice_orca.py, wall-checked by hand, renamed and copied to a USB stick. The tooling grew around the sticker trays. Wanted: one command that builds every export, centres the parts, slices from a small per-part print file, runs the checks and reports time, weight, support share and longest bridge. Found 2026-12-21 printing a small two-colour, then one-colour, mount. Network upload (port 8898) is out of scope: it needs LAN Only mode.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:02Z session:azure-spectrum-1221] scripts/print_part.py slice MODEL: contracts, all exports, centring, slice, checks, report, named G-code, optional --copy-to with compare. Docs: PRINTERS.md 'Printing any part'.


## TASK-TCAD-71 · slice_orca.py applies sticker-tray process settings to every part (5% gyroid infill, 2 wall loops, 'Sticker tray' profile name)

```yaml
status: done
priority: high
effort: 2h
tags: [printing, bug]
created: '2026-12-22T01:19:10Z'
updated: '2026-12-22T01:27:02Z'
session: azure-spectrum-1221
parent: TCAD-70
links:
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

PROCESS_OVERRIDES is the tray recipe, so an unrelated part silently gets it. Make the defaults neutral (or per-part) and keep the tray values with tray_batch.py. Check tray G-code is unchanged.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:02Z session:azure-spectrum-1221] Tray recipe moved to tray_batch.py; tray 128 G-code identical before and after on both nozzles except date and profile-name comments.


## TASK-TCAD-72 · slice_orca.py cannot choose material: Generic PLA, SUNLU names, slot colours and the printer are fixed in the script, with no support option

```yaml
status: done
priority: high
effort: 4h
tags: [printing]
created: '2026-12-22T01:19:10Z'
updated: '2026-12-22T01:27:02Z'
session: azure-spectrum-1221
parent: TCAD-70
links:
  relates_to:
  - TCAD-66
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

Needed: a per-part print file (material, nozzle, orientation, supports, colours). Blocks printing any part that will see heat, which needs PETG or ASA. --process overrides process settings only, not filament.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:02Z session:azure-spectrum-1221] --material PLA/PETG/ASA/ABS and --supports, or MODEL.print.toml. ASA sliced, not printed. The printer stays fixed: slice_orca.py is for the Creator 5 Pro only.


## TASK-TCAD-73 · Only tray_batch.py runs the wall check and purge-line guard: a part sliced with slice_orca.py gets neither

```yaml
status: done
priority: high
effort: 2h
tags: [printing, validation]
created: '2026-12-22T01:19:11Z'
updated: '2026-12-22T01:27:02Z'
session: azure-spectrum-1221
parent: TCAD-70
links:
  relates_to:
  - TCAD-68
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

Move both into the slicing step so every part gets them.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:02Z session:azure-spectrum-1221] Both guards moved into slice_orca.py, so every slice gets them.


## TASK-TCAD-74 · Report support share and longest bridge after slicing

```yaml
status: done
priority: medium
effort: 3h
tags: [printing, validation]
created: '2026-12-22T01:19:12Z'
updated: '2026-12-22T01:27:03Z'
session: azure-spectrum-1221
parent: TCAD-70
links:
  relates_to:
  - TCAD-66
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

A part with about 24% of extrusion in support was only found to be painful after printing. A face-down re-orientation removed all of it and saved 5 g. Print these numbers from the G-code with time and weight.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:03Z session:azure-spectrum-1221] scripts/gcode_report.py, printed after every slice. The bridge figure is the longest single bridge line, including lines laid over supports.


## TASK-TCAD-75 · Slicing several export()s takes manual builds and, for two colours, manual centring with the same shift

```yaml
status: done
priority: medium
effort: 4h
tags: [printing, dx]
created: '2026-12-22T01:19:13Z'
updated: '2026-12-22T01:27:03Z'
session: azure-spectrum-1221
parent: TCAD-70
links:
  relates_to:
  - TCAD-50
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

Each export is built with -p, then moved to the bed centre by a throwaway script so the inlay stays aligned.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:03Z session:azure-spectrum-1221] print_part.py builds every export and moves them together; export colour picks the slot. Limit: two colours.


## TASK-TCAD-76 · slice_orca.py has no tests

```yaml
status: done
priority: medium
effort: 3h
tags: [printing, tests]
created: '2026-12-22T01:19:14Z'
updated: '2026-12-22T01:27:03Z'
session: azure-spectrum-1221
parent: TCAD-70
links:
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

Profile resolution, per-slot overrides and the one-mesh vs two-mesh command line (inlay optional since 756da2b) are untested. Test the generated command and JSON without running the slicer.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:03Z session:azure-spectrum-1221] tiacad_core/tests/test_scripts/test_printing.py, 20 tests, no slicer needed.


## TASK-TCAD-77 · slice_orca.py output under /tmp fails with a misleading 'No such file': the OrcaSlicer flatpak cannot see /tmp

```yaml
status: done
priority: low
effort: 30m
tags: [printing, bug, dx]
created: '2026-12-22T01:19:14Z'
updated: '2026-12-22T01:27:03Z'
session: azure-spectrum-1221
parent: TCAD-70
links:
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

Refuse or explain: inputs and outputs must be somewhere the flatpak can read, such as under the home directory. The slice.log shows 'No such file: /tmp/.../mount.stl' for a file that exists.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:03Z session:azure-spectrum-1221] Folders the flatpak cannot see are refused with the reason.


## TASK-TCAD-78 · Print log: record model commit, settings, G-code name and the printed result

```yaml
status: done
priority: medium
effort: 3h
tags: [printing]
created: '2026-12-22T01:19:15Z'
updated: '2026-12-22T01:27:03Z'
session: azure-spectrum-1221
links:
  references:
  - docs/developer/PRINTERS.md
  relates_to:
  - TCAD-70
  commits:
  - 613c600efd6786809fa2c671729d662b1d941055
notes_next: 2
```

Results live in a tray-focused table or task notes, with nothing linking them to what was sliced. slice_print.sh has slice_log.tsv for PrusaSlicer; the OrcaSlicer path has none.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2026-12-22T01:27:03Z session:azure-spectrum-1221] print_log.tsv next to the model, and print_part.py result to record the outcome. tray_batch.py does not write it.


## TASK-TCAD-79 · Calibration print for clearance and hole size, per material and nozzle, with the measured numbers kept in the docs

```yaml
status: held
priority: medium
effort: 3h
tags: [printing]
created: '2026-12-22T01:19:16Z'
updated: '2027-01-02T04:26:39Z'
session: azure-spectrum-1221
links:
  relates_to:
  - TCAD-70
notes_next: 2
```

No measured fit figures exist for the Creator 5 Pro, so each project guesses clearance and designs its own fit plate.

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-02T04:26:39Z session:saturated-watercolor-0101] Scott, 2027-01-01: not worried about a calibration print. Do not propose it again unless he asks.


## TASK-TCAD-80 · Two-colour plates on mixed nozzles bridge with 0.4 mm lines from the 0.8 nozzle: half the plastic

```yaml
status: backlog
priority: low
effort: 1h
tags: [printing]
created: '2026-12-27T20:31:07Z'
updated: '2026-12-27T20:31:07Z'
session: azure-spectrum-1221
```

OrcaSlicer rejects bridge_line_width above the smallest declared nozzle, so slice_orca's mixed setup keeps 0.4. One-filament parts are fixed. Try bridge_density=50% with bridge_flow=2 for the mixed case, and have gcode_report warn when a bridge line is narrower than its nozzle. Affects the sticker trays only inside (over infill).

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
_(no notes yet)_


## TASK-TCAD-81 · expect(holes_in(p, d=)) passes when there is no such hole unless count= or at= is given; cylinders_in fails correctly

```yaml
status: done
priority: high
effort: 30m
tags: [language, bug, contracts]
created: '2027-01-01T04:08:24Z'
updated: '2027-01-01T04:18:46Z'
session: brave-unicorn-1231
links:
  commits:
  - b3fac4514aa5c0fb79cd280c49c21e3696a7c8e1
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-01T04:18:46Z session:brave-unicorn-1231] Also fixed: depth= and open= were ignored on a hole that goes through, so a blind hole that pierced the part passed. No shipped model relied on either gap.


## TASK-TCAD-82 · Second-kernel check: teach differential_language.py profiles (polygon, rect, circle, ngon, slot with extrude and revolve)

```yaml
status: done
priority: low
effort: 2h
tags: [language, validation]
created: '2027-01-01T04:18:12Z'
updated: '2027-01-01T04:56:43Z'
session: brave-unicorn-1231
links:
  commits:
  - 3ac66a800cc2eab29d9d2103f5a1681633508e84
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-01T04:56:43Z session:brave-unicorn-1231] 300 of 350 named pieces are compared, the production tray's body included. Still one kernel only: fillet, chamfer, where, parallel, shell, offset, sweep, loft, text, and taper of an outline that is not convex.


## TASK-TCAD-83 · Delete tiacad convert, its tests and fixtures, and the simpleeval dependency in 4.1.0

```yaml
status: backlog
priority: medium
effort: 2h
tags: [language, release]
created: '2027-01-01T23:05:21Z'
updated: '2027-01-02T04:28:44Z'
session: astral-radiation-0101
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-01T23:20:36Z session:astral-radiation-0101] 4.0.0 is set (version, changelog with upgrade notes, packaging fixed). What is left is the deletion, one release later.
- [#2 2027-01-02T03:35:16Z session:saturated-watercolor-0101] 4.0.1 is a fix release and keeps convert; delete it in 4.1.0. README, ROADMAP, CHANGELOG, developer/README and LANGUAGE_MIGRATION say 4.1.0.


## TASK-TCAD-84 · Older docs still describe the YAML engine as current: TERMINOLOGY_GUIDE (and scripts/audit_terminology.py), VALIDATION_STRENGTHENING, architecture/diagrams, ARCHITECTURE_DECISION_V3, CLEAN_ARCHITECTURE_PROPOSAL, architecture/README; archive or rewrite

```yaml
status: done
priority: low
effort: 2h
tags: [docs]
created: '2027-01-01T23:05:23Z'
updated: '2027-01-02T01:15:53Z'
session: astral-radiation-0101
links:
  commits:
  - 45c9240a9491c4d8b8f5c20af60ab880a9bcfb63
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-01T23:43:37Z session:astral-radiation-0101] 2027-01-01: the index and the current-state parts of docs/architecture/README.md are corrected; the rest of the list stands.
- [#2 2027-01-02T01:15:53Z session:saturated-watercolor-0101] Archived with dated banners: the two v3 design docs, ARCHITECTURE_NEXT_STEPS, MENTAL_MODELS_AND_LANGUAGE, TERMINOLOGY_GUIDE, diagrams/. audit_terminology.py deleted. VALIDATION_STRENGTHENING rewritten for what exists under the same section numbers (code cites them); the July plan is docs/archive/VALIDATION_STRENGTHENING_2026-07.md. architecture/README.md rewritten.


## TASK-TCAD-85 · GeometryBackend (base, mock_backend, about 850 lines) has one real backend and the language does not go through it; decide whether to drop the layer

```yaml
status: done
priority: low
effort: 3h
tags: [cleanup]
created: '2027-01-01T23:05:24Z'
updated: '2027-01-02T01:15:53Z'
session: astral-radiation-0101
links:
  commits:
  - eb3d0c17a69eb370f9c4ec7cf3843cfbd2da7dd2
notes_next: 3
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-01T23:05:36Z session:astral-radiation-0101] To be exact: the language builds shapes itself, but its parts still carry a backend, used for bounds, tessellation and distances. So the layer is thin, not unused.
- [#2 2027-01-02T01:15:53Z session:saturated-watercolor-0101] Dropped. Production used three backend methods (centre, bounds, tessellate), each with a CadQuery fallback already. Part's position and transform history went too: nothing wrote them. Property tests now move/turn/tilt/mirror/join through the language.


## TASK-TCAD-86 · tiacad_core.visualization (ModelRenderer) has no users but two demo scripts: delete it with them, or keep

```yaml
status: done
priority: low
effort: 1h
tags: [cleanup]
created: '2027-01-02T01:15:55Z'
updated: '2027-01-02T01:32:59Z'
session: saturated-watercolor-0101
links:
  commits:
  - bad780412a894dcf55b24f4fe57f8f0cb9dda41f
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-02T01:32:59Z session:saturated-watercolor-0101] Deleted on Scott's word. It could save one clean picture from a chosen angle and size; if a real use comes up, add that to tiacad render (e.g. --view front --size WxH).


## TASK-TCAD-87 · 3MF export wrote open meshes: every face had its own corners (fixed)

```yaml
status: done
priority: high
effort: 2h
tags: [export, 3mf]
created: '2027-01-02T01:16:51Z'
updated: '2027-01-02T01:16:56Z'
session: saturated-watercolor-0101
links:
  commits:
  - 4fe2e04f3a2ffd8dd117008395da47ce0ec0256a
notes_next: 2
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
- [#1 2027-01-02T01:16:56Z session:saturated-watercolor-0101] Found doing TCAD-85. PrusaSlicer on window_box's body: 61 parts and 7270 open edges before, 1 closed part after. Part.tessellate joins points per solid (bfc7cb1); test_3mf_is_a_solid.py reads every example's 3MF back with lib3mf; build warns. print_part.py and slice_orca.py slice from STL, so no recorded print was affected.


## TASK-TCAD-88 · STL export: join the mesh points, as 3MF does, so a fully rounded box or a sphere has no hairline cracks

```yaml
status: backlog
priority: low
effort: 2h
tags: [export, stl]
created: '2027-01-02T04:28:46Z'
updated: '2027-01-02T04:28:46Z'
session: saturated-watercolor-0101
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
_(no notes yet)_


## TASK-TCAD-89 · find_cylindrical_holes, find_fillets and find_chamfers in testing/dimensions.py only raise 'will be implemented in v3.2': delete them

```yaml
status: backlog
priority: low
effort: 15m
tags: [cleanup]
created: '2027-01-02T04:28:47Z'
updated: '2027-01-02T04:28:47Z'
session: saturated-watercolor-0101
```

<!-- notes: append-only log; each has a stable #id (see CLI §5) -->
### Notes
_(no notes yet)_
