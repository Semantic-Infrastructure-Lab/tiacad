"""
FinishingBuilder - Execute finishing operations on Part objects

Handles finishing operations (fillet, chamfer) to add professional
finishing touches to parts.

Supported Operations:
- fillet: Round edges with specified radius
- chamfer: Bevel edges with specified length(s)
- Edge selection: Various selector strategies (all, direction, parallel, perpendicular)

Author: TIA
Version: 0.1.0-alpha (Phase 2)
"""

import logging
from typing import Dict, Any, List, Union, Optional

from ..part import Part, PartRegistry
from ..utils.exceptions import TiaCADError
from .parameter_resolver import ParameterResolver

logger = logging.getLogger(__name__)


class FinishingBuilderError(TiaCADError):
    """Error during finishing operations"""
    def __init__(self, message: str, operation_name: Optional[str] = None):
        super().__init__(message)
        self.operation_name = operation_name


class FinishingBuilder:
    """
    Executes finishing operations on Part objects.

    Finishing operations modify parts in-place by adding professional
    finishing touches like rounded (filleted) or beveled (chamfered) edges.

    Supports:
    - fillet: Round edges with specified radius
    - chamfer: Bevel edges with specified length(s)
    - Edge selection: various selector strategies

    Usage:
        builder = FinishingBuilder(part_registry, parameter_resolver)
        builder.execute_finishing_operation('finished_part', {
            'finish': 'fillet',
            'input': 'box_part',
            'radius': 2.0,
            'edges': 'all'
        })
    """

    def __init__(self,
                 part_registry: PartRegistry,
                 parameter_resolver: ParameterResolver):
        """
        Initialize finishing builder.

        Args:
            part_registry: Registry of available parts
            parameter_resolver: Resolver for ${...} expressions
        """
        self.registry = part_registry
        self.resolver = parameter_resolver

    def _require_valid_result(self, result, name: str, op_label: str, input_name: str, size_desc: str) -> None:
        """
        Reject a fillet/chamfer result that OCCT itself flags as geometrically
        invalid (self-intersecting shells, degenerate faces), instead of
        silently registering broken geometry that only surfaces later as a
        non-watertight mesh at export/validate-geometry time.

        The most common real-world cause: the requested radius/length is too
        large relative to the local wall thickness or the edge selector swept
        up two edges (e.g. an outer rim and a nearby inner bore rim) whose
        fillets collide with each other.
        """
        try:
            is_valid = result.val().isValid()
        except Exception:
            # If validity itself can't be determined, don't block on it --
            # the original geometry op already succeeded without raising.
            return

        if not is_valid:
            raise FinishingBuilderError(
                f"{op_label} operation '{name}' on '{input_name}' produced invalid geometry "
                f"({size_desc} is likely too large for the local wall thickness, or the edge "
                f"selector matched two edges whose {op_label.lower()}s overlap each other). "
                f"Reduce the size or narrow the 'edges' selector.",
                operation_name=name
            )

    def execute_finishing_operation(self, name: str, spec: Dict[str, Any]):
        """
        Execute a finishing operation and update part in registry.

        Note: Finishing operations modify the part in-place rather than
        creating a new part, as they are refinements of existing geometry.

        Args:
            name: Operation name (for error messages and tracking)
            spec: Operation specification with 'finish' field

        Raises:
            FinishingBuilderError: If operation fails
        """
        # Resolve parameters first
        resolved_spec = self.resolver.resolve(spec)

        # Validate finish field
        if 'finish' not in resolved_spec:
            raise FinishingBuilderError(
                f"Finishing operation '{name}' missing 'finish' field",
                operation_name=name
            )

        finish_type = resolved_spec['finish']

        # Execute based on finish type
        try:
            if finish_type == 'fillet':
                self._execute_fillet(name, resolved_spec)
            elif finish_type == 'chamfer':
                self._execute_chamfer(name, resolved_spec)
            elif finish_type == 'shell':
                self._execute_shell(name, resolved_spec)
            else:
                raise FinishingBuilderError(
                    f"Unknown finishing operation '{finish_type}'. "
                    f"Supported: fillet, chamfer, shell",
                    operation_name=name
                )

            logger.info(f"Finishing operation '{finish_type}' completed for '{name}'")

        except FinishingBuilderError:
            raise
        except Exception as e:
            raise FinishingBuilderError(
                f"Finishing operation '{finish_type}' failed for '{name}': {str(e)}",
                operation_name=name
            ) from e

    def _execute_fillet(self, name: str, spec: Dict[str, Any]):
        """
        Execute fillet operation - round edges.

        Args:
            name: Operation name (for error messages)
            spec: Specification with 'input', 'radius', and 'edges' fields

        Raises:
            FinishingBuilderError: If operation fails
        """
        # Validate required fields
        if 'input' not in spec:
            raise FinishingBuilderError(
                f"Fillet operation '{name}' missing 'input' field",
                operation_name=name
            )

        if 'radius' not in spec:
            raise FinishingBuilderError(
                f"Fillet operation '{name}' missing 'radius' field",
                operation_name=name
            )

        input_name = spec['input']
        radius = spec['radius']
        edges_spec = spec.get('edges', 'all')

        # Validate radius is numeric
        if not isinstance(radius, (int, float)):
            raise FinishingBuilderError(
                f"Fillet operation '{name}' radius must be a number, got: {type(radius).__name__}",
                operation_name=name
            )

        if radius <= 0:
            raise FinishingBuilderError(
                f"Fillet operation '{name}' radius must be positive, got: {radius}",
                operation_name=name
            )

        # Retrieve input part
        if not self.registry.exists(input_name):
            available = ', '.join(self.registry.list_parts())
            raise FinishingBuilderError(
                f"Fillet operation '{name}' input part '{input_name}' not found. "
                f"Available parts: {available}",
                operation_name=name
            )

        part = self.registry.get(input_name)

        # Build edge selector
        edge_selector = self._build_edge_selector(edges_spec, name)

        # Apply fillet
        try:
            if edge_selector is None:
                # Fillet all edges
                result = part.geometry.edges().fillet(radius)
            else:
                # Fillet selected edges
                result = part.geometry.edges(edge_selector).fillet(radius)

            self._require_valid_result(result, name, "Fillet", input_name, f"radius {radius}")

            # Register result as a new named part (consistent with all other builders)
            metadata = dict(part.metadata)
            metadata['finishing_ops'] = list(metadata.get('finishing_ops', [])) + [{
                'type': 'fillet',
                'radius': radius,
                'edges': edges_spec
            }]
            self.registry.add(Part(name=name, geometry=result, metadata=metadata, backend=part.backend))

            logger.debug(f"Fillet: applied radius={radius} to part '{input_name}' → '{name}'")

        except FinishingBuilderError:
            raise
        except Exception as e:
            raise FinishingBuilderError(
                f"Fillet operation '{name}' failed applying fillet to '{input_name}': {str(e)}",
                operation_name=name
            ) from e

    def _validate_chamfer_spec(self, name: str, spec: Dict[str, Any]) -> tuple:
        """Validate chamfer spec. Returns (input_name, length, length2, edges_spec)."""
        for field in ('input', 'length'):
            if field not in spec:
                raise FinishingBuilderError(
                    f"Chamfer operation '{name}' missing '{field}' field",
                    operation_name=name
                )

        input_name = spec['input']
        length = spec['length']
        length2 = spec.get('length2')
        edges_spec = spec.get('edges', 'all')

        if not isinstance(length, (int, float)):
            raise FinishingBuilderError(
                f"Chamfer operation '{name}' length must be a number, got: {type(length).__name__}",
                operation_name=name
            )
        if length <= 0:
            raise FinishingBuilderError(
                f"Chamfer operation '{name}' length must be positive, got: {length}",
                operation_name=name
            )
        if length2 is not None:
            if not isinstance(length2, (int, float)):
                raise FinishingBuilderError(
                    f"Chamfer operation '{name}' length2 must be a number, got: {type(length2).__name__}",
                    operation_name=name
                )
            if length2 <= 0:
                raise FinishingBuilderError(
                    f"Chamfer operation '{name}' length2 must be positive, got: {length2}",
                    operation_name=name
                )
        if not self.registry.exists(input_name):
            available = ', '.join(self.registry.list_parts())
            raise FinishingBuilderError(
                f"Chamfer operation '{name}' input part '{input_name}' not found. "
                f"Available parts: {available}",
                operation_name=name
            )
        return input_name, length, length2, edges_spec

    def _apply_chamfer_geometry(self, geometry, edge_selector, length, length2):
        """Apply chamfer to all or selected edges with optional asymmetric length2."""
        edges = geometry.edges() if edge_selector is None else geometry.edges(edge_selector)
        return edges.chamfer(length) if length2 is None else edges.chamfer(length, length2)

    def _execute_chamfer(self, name: str, spec: Dict[str, Any]):
        """
        Execute chamfer operation - bevel edges.

        Args:
            name: Operation name (for error messages)
            spec: Specification with 'input', 'length', optional 'length2', and 'edges' fields

        Raises:
            FinishingBuilderError: If operation fails
        """
        input_name, length, length2, edges_spec = self._validate_chamfer_spec(name, spec)
        part = self.registry.get(input_name)
        edge_selector = self._build_edge_selector(edges_spec, name)

        try:
            result = self._apply_chamfer_geometry(
                part.geometry, edge_selector, length, length2
            )

            size_desc = f"length {length}" if length2 is None else f"length {length}/{length2}"
            self._require_valid_result(result, name, "Chamfer", input_name, size_desc)

            # Register result as a new named part (consistent with all other builders)
            op_info = {'type': 'chamfer', 'length': length, 'edges': edges_spec}
            if length2 is not None:
                op_info['length2'] = length2
            metadata = dict(part.metadata)
            metadata['finishing_ops'] = list(metadata.get('finishing_ops', [])) + [op_info]
            self.registry.add(Part(name=name, geometry=result, metadata=metadata, backend=part.backend))
            logger.debug(f"Chamfer: applied length={length} to part '{input_name}' → '{name}'")

        except FinishingBuilderError:
            raise
        except Exception as e:
            raise FinishingBuilderError(
                f"Chamfer operation '{name}' failed applying chamfer to '{input_name}': {str(e)}",
                operation_name=name
            ) from e

    def _execute_shell(self, name: str, spec: Dict[str, Any]):
        """Hollow a solid to walls of ``thickness``, measured inward from its outside.

        ``faces`` is a CadQuery face selector (for example ``">Z"``) naming the faces
        to remove, which leaves those sides open; without it the solid becomes a
        closed hollow body.
        """
        input_name = spec.get('input')
        if not input_name or not self.registry.exists(input_name):
            raise FinishingBuilderError(
                f"Shell operation '{name}' input part {input_name!r} not found",
                operation_name=name
            )
        thickness = spec.get('thickness')
        if not isinstance(thickness, (int, float)) or isinstance(thickness, bool) or thickness <= 0:
            raise FinishingBuilderError(
                f"Shell operation '{name}' needs a positive thickness, got {thickness!r}",
                operation_name=name
            )
        faces = spec.get('faces')
        if faces is not None and not isinstance(faces, str):
            raise FinishingBuilderError(
                f"Shell operation '{name}' faces must be a face selector string such as '>Z'",
                operation_name=name
            )

        part = self.registry.get(input_name)
        try:
            removed = part.geometry.faces(faces).vals() if faces else []
            if faces and not removed:
                raise FinishingBuilderError(
                    f"Shell operation '{name}': selector {faces!r} matched no face of '{input_name}'",
                    operation_name=name
                )
            # Workplane.shell removes the selected faces; with none selected it makes a closed hollow.
            target = part.geometry.faces(faces) if faces else part.geometry
            result = target.shell(-thickness)
        except FinishingBuilderError:
            raise
        except Exception as e:
            raise FinishingBuilderError(
                f"Shell operation '{name}' failed on '{input_name}' (thickness {thickness}): {e}. "
                f"A thickness close to the part's own size, or a selector that removes "
                f"faces meeting at a sharp feature, are the usual causes.",
                operation_name=name
            ) from e
        self._require_valid_result(result, name, "Shell", input_name, f"thickness {thickness}")

        op_info = {'type': 'shell', 'thickness': thickness, 'faces': faces}
        metadata = dict(part.metadata)
        metadata['finishing_ops'] = list(metadata.get('finishing_ops', [])) + [op_info]
        self.registry.add(Part(name=name, geometry=result, metadata=metadata, backend=part.backend))

    def _build_edge_selector(self, edges_spec: Union[str, Dict[str, Any]], operation_name: str) -> Optional[str]:
        """
        Build CadQuery edge selector from YAML specification.

        Args:
            edges_spec: Edge selection specification
            operation_name: Operation name (for error messages)

        Returns:
            CadQuery selector string or None (for all edges)

        Raises:
            FinishingBuilderError: If selector specification is invalid
        """
        # Case 1: "all" - select all edges
        if edges_spec == 'all':
            return None

        # Case 2: Dictionary with selector strategy
        if isinstance(edges_spec, dict):
            # Direction selector: edges aligned with direction
            if 'direction' in edges_spec:
                axis = self._normalize_axis(edges_spec['direction'], operation_name)
                return f">{axis}"

            # Parallel-to selector: edges parallel to direction
            elif 'parallel_to' in edges_spec:
                axis = self._normalize_axis(edges_spec['parallel_to'], operation_name)
                return f"|{axis}"

            # Perpendicular-to selector: edges perpendicular to direction
            elif 'perpendicular_to' in edges_spec:
                axis = self._normalize_axis(edges_spec['perpendicular_to'], operation_name)
                return f"#{axis}"

            # String selector: direct pass-through to CadQuery
            elif 'selector' in edges_spec:
                return edges_spec['selector']

            else:
                raise FinishingBuilderError(
                    f"Invalid edge selector specification for '{operation_name}'. "
                    f"Expected 'direction', 'parallel_to', 'perpendicular_to', or 'selector', "
                    f"got: {list(edges_spec.keys())}",
                    operation_name=operation_name
                )

        # Invalid specification
        raise FinishingBuilderError(
            f"Invalid edge selector specification for '{operation_name}'. "
            f"Expected 'all' or dict with selector strategy, got: {type(edges_spec).__name__}",
            operation_name=operation_name
        )

    def _normalize_axis(self, axis: Union[str, List[float]], operation_name: str) -> str:
        """
        Normalize axis specification to CadQuery axis string (X, Y, Z).

        Args:
            axis: Axis specification (string or vector)
            operation_name: Operation name (for error messages)

        Returns:
            CadQuery axis string ('X', 'Y', or 'Z')

        Raises:
            FinishingBuilderError: If axis specification is invalid
        """
        # String axis (X, Y, Z)
        if isinstance(axis, str):
            if axis in ['X', 'Y', 'Z']:
                return axis
            else:
                raise FinishingBuilderError(
                    f"Invalid axis '{axis}' in operation '{operation_name}'. "
                    f"Expected 'X', 'Y', or 'Z'",
                    operation_name=operation_name
                )

        # Vector axis [x, y, z]
        if isinstance(axis, (list, tuple)):
            if len(axis) != 3:
                raise FinishingBuilderError(
                    f"Invalid axis vector {axis} in operation '{operation_name}'. "
                    f"Expected 3 components [x, y, z]",
                    operation_name=operation_name
                )

            # Map standard unit vectors to axis strings
            if axis == [1, 0, 0] or axis == [1.0, 0.0, 0.0]:
                return 'X'
            elif axis == [0, 1, 0] or axis == [0.0, 1.0, 0.0]:
                return 'Y'
            elif axis == [0, 0, 1] or axis == [0.0, 0.0, 1.0]:
                return 'Z'
            else:
                raise FinishingBuilderError(
                    f"Unsupported axis vector {axis} in operation '{operation_name}'. "
                    f"Only standard unit vectors supported: [1,0,0], [0,1,0], [0,0,1]",
                    operation_name=operation_name
                )

        raise FinishingBuilderError(
            f"Invalid axis type in operation '{operation_name}'. "
            f"Expected string (X/Y/Z) or vector [x,y,z], got: {type(axis).__name__}",
            operation_name=operation_name
        )

    def __repr__(self) -> str:
        return f"FinishingBuilder(parts={len(self.registry)}, resolver={self.resolver})"
