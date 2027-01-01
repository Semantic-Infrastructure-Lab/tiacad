"""Unit tests for trust renderer helper behavior."""

import pyvista as pv

from tiacad_core.geometry import MockBackend
from tiacad_core.part import Part
from tiacad_core.validation.validation_types import Severity, ValidationIssue
import numpy as np
import pytest

from tiacad_core.visual.trust_renderer import (
    _DEPTH_SHADE_MIN,
    _annotate_issues,
    _cap_at_plane,
    _depth_shaded,
    parse_section_spec,
    _maybe_start_xvfb,
    _part_to_pyvista,
    _project_world_to_pixel,
    _subplot_pixel_rect,
)


def test_maybe_start_xvfb_ignores_startup_errors(monkeypatch):
    def boom():
        raise RuntimeError("xvfb unavailable")

    monkeypatch.setattr(
        "tiacad_core.visual.trust_renderer.pv.start_xvfb", boom, raising=False
    )
    _maybe_start_xvfb()


def test_part_to_pyvista_uses_backend_tessellation():
    backend = MockBackend()
    part = Part("mock_box", backend.create_box(10, 10, 10), backend=backend)

    mesh = _part_to_pyvista(part)

    assert mesh is not None
    assert mesh.n_points > 0


def _top_down_plotter(width=200, height=100):
    """A 1x2 off-screen plotter with a parallel top-down camera on each subplot."""
    plotter = pv.Plotter(shape=(1, 2), off_screen=True, window_size=[width, height])
    for col in range(2):
        plotter.subplot(0, col)
        plotter.camera_position = [(0, 0, 10), (0, 0, 0), (0, 1, 0)]
        plotter.camera.parallel_projection = True
        plotter.camera.parallel_scale = 5
        plotter.render()
    return plotter


def test_subplot_pixel_rect_splits_window_by_viewport():
    plotter = _top_down_plotter(width=200, height=100)

    left = _subplot_pixel_rect(plotter.renderers[0], 200, 100)
    right = _subplot_pixel_rect(plotter.renderers[1], 200, 100)

    assert left == (0, 0, 100, 100)
    assert right == (100, 0, 200, 100)
    plotter.close()


def test_project_world_to_pixel_maps_origin_to_subplot_center():
    plotter = _top_down_plotter(width=200, height=100)

    px, py = _project_world_to_pixel(plotter.renderers[0], (0, 0, 0), 100)

    # Origin is dead-center of the left subplot (0-100 x, 0-100 y).
    assert abs(px - 50) < 1e-6
    assert abs(py - 50) < 1e-6
    plotter.close()


def test_annotate_issues_noop_without_located_issues():
    render_img = pv.Plotter  # any object works: function must return before touching it
    _annotate_issues(render_img, plotter=None, issues=None, width=200, height=100)
    _annotate_issues(
        render_img, plotter=None,
        issues=[ValidationIssue(severity=Severity.WARNING, category="geometry", message="no location")],
        width=200, height=100,
    )


def test_annotate_issues_draws_marker_in_correct_subplot():
    from PIL import Image

    plotter = _top_down_plotter(width=200, height=100)
    render_img = Image.new("RGB", (200, 100), color=(255, 255, 255))
    issue = ValidationIssue(
        severity=Severity.ERROR, category="geometry", message="at origin",
        world_position=(0, 0, 0),
    )

    _annotate_issues(render_img, plotter, [issue], width=200, height=100)

    pixels = render_img.load()
    # Marker ring (vivid red) should appear on the left subplot's crosshair rim,
    # not anywhere in the right subplot.
    assert pixels[60, 50] != (255, 255, 255)
    assert all(pixels[x, y] == (255, 255, 255) for x in (150, 199) for y in (0, 99))
    plotter.close()


def test_parse_section_spec_accepts_axis_and_value():
    assert parse_section_spec("y=79.5") == ("y", 79.5)
    assert parse_section_spec("Z=-3") == ("z", -3.0)


@pytest.mark.parametrize("spec", ["", "y", "w=1", "y=abc", "=5"])
def test_parse_section_spec_rejects_malformed_specs(spec):
    with pytest.raises(ValueError, match="Invalid section"):
        parse_section_spec(spec)


def _u_prism(depth=10.0):
    """U-shaped (concave) solid extruded along +Y; its XZ outline area is 226.0."""
    outline = [(0, 0), (74, 0), (74, 50), (73.2, 50), (73.2, 2), (0.8, 2), (0.8, 50), (0, 50)]
    pts = np.array([(x, 0.0, z) for x, z in outline])
    face = [len(pts), *range(len(pts))]
    solid = pv.PolyData(pts, np.array(face)).extrude((0, depth, 0), capping=True)
    return solid.triangulate().clean()


def test_cap_at_plane_fills_concave_profile_exactly():
    cap = _cap_at_plane(_u_prism(), axis_idx=1, value=5.0)

    area = cap.compute_cell_sizes(length=False, volume=False).cell_data["Area"].sum()
    # 74*2 floor + 2 * (0.8 * 48) walls; a convex fill would also cover the notch.
    assert area == pytest.approx(74 * 2 + 2 * 0.8 * 48)


def test_cap_at_plane_returns_none_when_plane_misses_the_solid():
    assert _cap_at_plane(_u_prism(), axis_idx=1, value=999.0) is None


def test_depth_shaded_darkens_far_points_and_keeps_near_points_full_colour():
    box = pv.Box(bounds=(0, 1, 0, 1, 0, 10)).triangulate()

    shaded = _depth_shaded(box, (1.0, 0.5, 0.0), view_dir=(0, 0, 1))

    rgb = shaded.point_data["depth_rgb"].astype(float)
    near = rgb[box.points[:, 2] == 10][0]
    far = rgb[box.points[:, 2] == 0][0]
    assert tuple(near) == (255, 127, 0)
    assert far[0] == pytest.approx(255 * _DEPTH_SHADE_MIN, abs=1)
    assert "depth_rgb" not in box.point_data  # input mesh untouched


def test_a_cut_face_is_outlined_and_nothing_is_drawn_across_it():
    """A cut through the axis of an egg cup drew a line across solid material (2026-12-31)."""
    from pathlib import Path

    from tiacad_core.loader import load_model
    from tiacad_core.visual.trust_renderer import _cap_at_plane, _cap_outline, _part_to_pyvista
    cup = _part_to_pyvista(load_model(str(Path(__file__).resolve().parents[3] / "examples/language/egg_cup.tiacad")).get_part("cup"))
    cup.clear_data()
    outline = _cap_outline(_cap_at_plane(cup.clean(), 1, 0.0))
    middles = outline.cell_centers().points
    inside = (abs(middles[:, 0]) > 2) & (abs(middles[:, 0]) < 18) & (middles[:, 2] < -24) & (middles[:, 2] > -31)
    assert outline.n_cells > 100 and not inside.any()
