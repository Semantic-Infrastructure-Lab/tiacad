"""Measuring and checking built parts: sizes, contracts, golden files, a second kernel. docs/developer/TESTING_GUIDE.md says when to use which."""

from .dimensions import (
    get_dimensions,
    get_volume,
    get_surface_area,
)

from .geometry_summary import (
    summarize_part_geometry,
    summarize_part_registry,
    GeometrySummaryError,
)

from .golden_step import (
    topology_signature,
    topology_signature_from_step,
    check_against_golden_step,
    export_golden_step,
    TopologySignature,
    GoldenStepError,
)

__all__ = [
    'get_dimensions',
    'get_volume',
    'get_surface_area',
    'summarize_part_geometry',
    'summarize_part_registry',
    'GeometrySummaryError',
    'topology_signature',
    'topology_signature_from_step',
    'check_against_golden_step',
    'export_golden_step',
    'TopologySignature',
    'GoldenStepError',
    'VisualRegressionTester',
    'VisualDiffResult',
    'RenderConfig',
    'pytest_visual_compare',
    'check_pieces',
    'PieceResult',
]


def __getattr__(name):
    """Lazily import heavy visual-regression / differential-testing helpers on demand."""
    if name in {
        'VisualRegressionTester',
        'VisualDiffResult',
        'RenderConfig',
        'pytest_visual_compare',
    }:
        from .visual_regression import (
            RenderConfig,
            VisualDiffResult,
            VisualRegressionTester,
            pytest_visual_compare,
        )

        exports = {
            'VisualRegressionTester': VisualRegressionTester,
            'VisualDiffResult': VisualDiffResult,
            'RenderConfig': RenderConfig,
            'pytest_visual_compare': pytest_visual_compare,
        }
        return exports[name]

    if name in {'check_pieces', 'PieceResult'}:
        from . import differential
        return getattr(differential, name)

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
