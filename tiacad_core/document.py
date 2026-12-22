"""The built model: parts, parameters, exports and contracts, whatever language it was written in.

Every front end produces a TiaCADDocument, and everything downstream (CLI, exporters, contracts,
renders, the watcher) reads only this. See docs/architecture/TIACAD_LANGUAGE_SPEC.md section 20.1.
"""

import logging
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Set

from .backend_support import require_cadquery_part
from .part import PartRegistry
from .utils.exceptions import TiaCADParserError

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from .dag import ModelGraph
    from .parser.yaml_with_lines import LineTracker


def resolve_default_part_name(
    parts: PartRegistry,
    operations: Optional[Dict[str, Any]] = None,
    export_config: Optional[Dict[str, Any]] = None,
    explicit_part_name: Optional[str] = None,
) -> str:
    """Resolve the default/final part name used by export and assembly paths."""
    if explicit_part_name is not None:
        return explicit_part_name

    export_config = export_config or {}
    if export_config.get('default_part') is not None:
        return export_config['default_part']

    if operations:
        return list(operations.keys())[-1]

    part_names = parts.list_parts()
    if not part_names:
        raise TiaCADParserError("Document has no parts to assemble")
    return part_names[0]


class TiaCADDocument:
    """
    Executable TiaCAD document.

    Represents a parsed and built TiaCAD model ready for export.

    Attributes:
        metadata: Document metadata
        parameters: Resolved parameters
        parts: Registry of all parts
        final_geometry: Final combined geometry (if applicable)
    """

    def __init__(self,
                 metadata: Dict[str, Any],
                 parameters: Dict[str, Any],
                 parts: PartRegistry,
                 operations: Optional[Dict[str, Any]] = None,
                 references: Optional[Dict[str, Any]] = None,
                 export_config: Optional[Dict[str, Any]] = None,
                 expect: Optional[Dict[str, Any]] = None,
                 line_tracker: Optional["LineTracker"] = None,
                 yaml_string: Optional[str] = None,
                 file_path: Optional[str] = None,
                 graph: Optional['ModelGraph'] = None,
                 dependencies: Optional[Dict[str, List[str]]] = None,
                 read_names: Optional[Set[str]] = None,
                 model_warnings: Optional[Callable[[], List[str]]] = None,
                 sources: Optional[Dict[str, Dict[str, Any]]] = None,
                 evaluate: Optional[Callable[[str], Any]] = None):
        """
        Initialize TiaCAD document.

        Args:
            metadata: Document metadata from YAML
            parameters: Resolved parameters
            parts: Registry with all parts (primitives + operations)
            operations: Optional operations spec for reference
            references: Optional spatial references dictionary (name -> spec)
            export_config: Optional export configuration (default_part, formats, etc.)
            expect: Optional embedded ground-truth contract (see testing/contracts.py)
            line_tracker: Optional YAML line tracker for error reporting
            yaml_string: Optional original YAML string for error context
            file_path: Optional file path for error messages
            graph: Optional dependency graph (for incremental rebuilds)
            dependencies: Optional {part name: names it is built from}. A front end that knows
                its dependencies directly passes them; YAML documents derive them from operations.
            read_names: Language models only: every name some expression, check or export reads
            sources: Language models only: {name: {line, source, inputs}} for every name in the file
            evaluate: Language models only: the value of an expression over the model's names, e.g. "plate.top"
            model_warnings: Language models only: finds what builds but is probably a mistake, as messages
        """
        self.metadata = metadata
        self.parameters = parameters
        self.parts = parts
        self.operations = operations or {}
        self.references = references or {}
        self.export_config = export_config or {}
        self.expect = expect or {}
        self.line_tracker = line_tracker
        self.yaml_string = yaml_string
        self.file_path = file_path
        self.graph = graph
        self.dependencies = dependencies
        self.read_names = read_names
        self.model_warnings = model_warnings or list
        self.sources = sources
        self.evaluate = evaluate

    def default_part_name(self, explicit: Optional[str] = None) -> str:
        """The part export and contracts use when none is named: export's default_part, else the last
        operation, else the first part."""
        return resolve_default_part_name(self.parts, self.operations, self.export_config, explicit)

    def consumed_part_names(self) -> Set[str]:
        """Parts that some other part is built from (renders hide these intermediates)."""
        if self.dependencies is not None:
            return {name for inputs in self.dependencies.values() for name in inputs}
        from .parser.operation_inputs import consumed_part_names   # YAML-shaped operations
        return consumed_part_names(self.operations, self.parts.list_parts())

    def get_part(self, name: str):
        """
        Get a part by name.

        Args:
            name: Part name

        Returns:
            Part object with CadQuery geometry

        Raises:
            KeyError: If part doesn't exist
        """
        return self.parts.get(name)

    def export_stl(self, output_path: str, part_name: Optional[str] = None):
        """
        Export part to STL file.

        Args:
            output_path: Path to output STL file
            part_name: Part to export (if None, uses export config or last operation)

        Raises:
            TiaCADParserError: If export fails
        """
        try:
            part_name = resolve_default_part_name(
                self.parts, self.operations, self.export_config, part_name
            )
            part = self.parts.get(part_name)
            require_cadquery_part(part, "STL export")
            part.geometry.val().exportStl(output_path)
            logger.info(f"Exported part '{part_name}' to {output_path}")
        except Exception as e:
            raise TiaCADParserError(
                f"Failed to export part '{part_name}' to STL: {str(e)}"
            ) from e

    def export_step(self, output_path: str, part_name: Optional[str] = None):
        """
        Export part to STEP file.

        Args:
            output_path: Path to output STEP file
            part_name: Part to export (if None, uses export config or last operation)

        Raises:
            TiaCADParserError: If export fails
        """
        try:
            part_name = resolve_default_part_name(
                self.parts, self.operations, self.export_config, part_name
            )
            part = self.parts.get(part_name)
            require_cadquery_part(part, "STEP export")
            part.geometry.val().exportStep(output_path)
            logger.info(f"Exported part '{part_name}' to {output_path}")
        except Exception as e:
            raise TiaCADParserError(
                f"Failed to export part '{part_name}' to STEP: {str(e)}"
            ) from e

    def export_3mf(self, output_path: str, part_name: Optional[str] = None):
        """
        Export parts to 3MF file with multi-material support.

        3MF is the modern standard for 3D printing, supporting:
        - Multi-color/multi-material parts
        - Material properties (from TiaCAD color system)
        - Assembly information
        - Metadata

        Unlike STL (single part) or STEP (CAD-focused), 3MF is perfect
        for multi-material 3D printing workflows.

        Args:
            output_path: Path to output .3mf file
            part_name: Part to export (if None: a language model's exports, or every part of a YAML model)

        Raises:
            TiaCADParserError: If export fails

        Example:
            >>> doc = load_model("multi_material.yaml")
            >>> doc.export_3mf("output.3mf")  # Export all parts
            >>> doc.export_3mf("output.3mf", "final_part")  # Export single part
            # Open in PrusaSlicer/BambuStudio with materials auto-assigned!
        """
        try:
            from .exporters import export_3mf
            from .part import PartRegistry

            # Determine which parts to export
            if part_name is not None:
                # Export single specified part
                temp_registry = PartRegistry()
                part = self.parts.get(part_name)
                temp_registry.add(part.clone(part_name))
                export_3mf(temp_registry, output_path, self.metadata)
                logger.info(f"Exported part '{part_name}' to {output_path}")
            elif self.export_config.get("exports"):
                # A language model: what it exports, not the cutters and halves it is built from
                chosen = PartRegistry()
                for name in self.export_config["exports"]:
                    chosen.add(self.parts.get(name))
                export_3mf(chosen, output_path, self.metadata)
            else:
                # YAML: all parts with materials
                export_3mf(self.parts, output_path, self.metadata)

        except ImportError as e:
            raise TiaCADParserError(
                "3MF export requires lib3mf. Install with: pip install lib3mf"
            ) from e
        except Exception as e:
            raise TiaCADParserError(
                f"Failed to export 3MF: {str(e)}"
            ) from e

    def get_assembly(self, part_name: Optional[str] = None):
        """
        Get the final assembled geometry as a CadQuery Workplane.

        Returns the "final" part of the model — same priority as export_stl:
        1. Explicitly named part_name
        2. export_config default_part
        3. Last operation result (convention: final assembled result)
        4. First part if no operations

        Args:
            part_name: Specific part to return (optional)

        Returns:
            CadQuery Workplane object suitable for rendering or export

        Raises:
            TiaCADParserError: If no parts exist or named part not found
        """
        if not self.parts.list_parts():
            raise TiaCADParserError("Document has no parts to assemble")

        try:
            part_name = resolve_default_part_name(
                self.parts, self.operations, self.export_config, part_name
            )
            return self.parts.get(part_name).geometry
        except Exception as e:
            raise TiaCADParserError(
                f"Failed to get assembly part '{part_name}': {str(e)}"
            ) from e

    def __repr__(self) -> str:
        part_count = len(self.parts.list_parts())
        return f"TiaCADDocument(parts={part_count}, metadata={self.metadata.get('name', 'Unnamed')})"
