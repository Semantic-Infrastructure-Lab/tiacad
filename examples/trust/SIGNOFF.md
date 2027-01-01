# TiaCAD Trust Gallery Sign-off

Auto-refreshed (contract/render columns) at commit `b634464` by `scripts/trust_signoff.py`. The Reviewed/Reviewer/Note columns are hand-maintained — re-running the script never overwrites them; a new scenario appears as PENDING until someone actually looks at its render.

Render the gallery for review with:
```
python scripts/trust_render.py --gallery
```
then open `trust_output/gallery.html` (or the individual PNGs under `trust_output/`).

| Scenario | Contract | Reviewed | Reviewer | Note |
|---|---|---|---|---|
| `boolean_intersect` | PASS | 2026-12-31 | TIA (AI review) | A 20 mm cube, square from every side. |
| `boolean_subtract` | PASS | 2026-12-31 | TIA (AI review) | Centred round hole, through. |
| `boolean_union` | PASS | 2026-12-31 | TIA (AI review) | Plus sign from the top, no seam. |
| `box_basic` | PASS | 2026-12-31 | TIA (AI review) | Width, depth and height run the right way. |
| `chamfer_basic` | PASS | 2026-12-31 | TIA (AI review) | All twelve edges bevelled. |
| `circular_pattern` | PASS | 2026-12-31 | TIA (AI review) | Six small holes 60 degrees apart, one large one. |
| `cone_basic` | PASS | 2026-12-31 | TIA (AI review) | Point at the top. |
| `cylinder_basic` | PASS | 2026-12-31 | TIA (AI review) | Taller than wide. |
| `cylinder_on_plate` | PASS | 2026-12-31 | TIA (AI review) | Centred, standing on the plate. |
| `fillet_basic` | PASS | 2026-12-31 | TIA (AI review) | All twelve edges round. |
| `hull_spheres` | PASS | 2026-12-31 | TIA (AI review) | Rounded triangle. Drawn nearly black at the ends: the hull is many small flats and every edge between them is drawn. |
| `linear_pattern` | PASS | 2026-12-31 | TIA (AI review) | Five blocks, even gaps. |
| `loft_rect_to_circle` | PASS | 2026-12-31 | TIA (AI review) | Square foot, round rim. |
| `pcb_standoff_assembly` | PASS | 2026-12-31 | TIA (AI review) | Plate, standoffs and board in layers; the screws are inside the board, not on its edge (moved 2026-12-31). |
| `revolve_180` | PASS | 2026-12-31 | TIA (AI review) | Flat face at the back. |
| `revolve_90` | PASS | 2026-12-31 | TIA (AI review) | Flat faces at the back and below. |
| `revolve_basic` | PASS | 2026-12-31 | TIA (AI review) | Wide, narrow, wide. |
| `revolve_x_axis` | PASS | 2026-12-31 | TIA (AI review) | Lies left to right. |
| `revolve_y_axis` | PASS | 2026-12-31 | TIA (AI review) | Lies front to back. |
| `side_by_side` | PASS | 2026-12-31 | TIA (AI review) | Red left, blue right, clear gap. |
| `sphere_basic` | PASS | 2026-12-31 | TIA (AI review) | Round from every side. |
| `stacked_boxes` | PASS | 2026-12-31 | TIA (AI review) | Step with no gap, blue centred on red. |
| `sweep_basic` | PASS | 2026-12-31 | TIA (AI review) | L from the front, mitred corner. |
| `three_part_assembly` | PASS | 2026-12-31 | TIA (AI review) | Posts the same distance from the middle. |
