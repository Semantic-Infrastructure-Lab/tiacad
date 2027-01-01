"""The built model: parts, parameters, exports and contracts.

The language front end produces a TiaCADDocument, and everything downstream (CLI, exporters, contracts,
renders, `watch`) reads only this. See docs/architecture/TIACAD_LANGUAGE_SPEC.md section 20.1.
"""

import logging
from typing import Any, Callable, Dict, List, Optional, Set

from .backend_support import require_cadquery_part
from .part import PartRegistry
from .utils.exceptions import TiaCADParserError

logger = logging.getLogger(__name__)

class TiaCADDocument:
    """A model that has been read and built, ready to check, draw or export."""

    def __init__(self,
                 metadata: Dict[str, Any],
                 parameters: Dict[str, Any],
                 parts: PartRegistry,
                 export_config: Optional[Dict[str, Any]] = None,
                 expect: Optional[List[Dict[str, Any]]] = None,
                 file_path: Optional[str] = None,
                 dependencies: Optional[Dict[str, List[str]]] = None,
                 read_names: Optional[Set[str]] = None,
                 model_warnings: Optional[Callable[[], List[str]]] = None,
                 sources: Optional[Dict[str, Dict[str, Any]]] = None,
                 evaluate: Optional[Callable[[str], Any]] = None):
        """
        Args:
            metadata: the model's name and description
            parameters: {name: value} for its numbers and text
            parts: every named piece
            export_config: {"default_part": name, "exports": [names]}
            expect: one entry for each expect(...), and the checks every exported piece gets (testing/contracts.py)
            file_path: where it was read from
            dependencies: {piece: the pieces it is built from}
            read_names: every name some expression, check or export reads
            model_warnings: finds what builds but is probably a mistake, as messages
            sources: {name: {line, source, inputs}} for every name in the file
            evaluate: the value of an expression over the model's names, e.g. "plate.top"
        """
        self.metadata = metadata
        self.parameters = parameters
        self.parts = parts
        self.export_config = export_config or {}
        self.expect = expect or []
        self.file_path = file_path
        self.dependencies = dependencies or {}
        self.read_names = read_names or set()
        self.model_warnings = model_warnings or list
        self.sources = sources or {}
        self.evaluate = evaluate

    def default_part_name(self, explicit: Optional[str] = None) -> str:
        """The part used when none is named: the first export(), else the first part."""
        if explicit is not None:
            return explicit
        if self.export_config.get('default_part') is not None:
            return self.export_config['default_part']
        names = self.parts.list_parts()
        if not names:
            raise TiaCADParserError("Document has no parts to assemble")
        return names[0]

    def consumed_part_names(self) -> Set[str]:
        """Parts that some other part is built from (renders hide these intermediates)."""
        return {name for inputs in self.dependencies.values() for name in inputs}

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
            part_name: Part to export (if None, the first export)

        Raises:
            TiaCADParserError: If export fails
        """
        try:
            part_name = self.default_part_name(part_name)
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
            part_name: Part to export (if None, the first export)

        Raises:
            TiaCADParserError: If export fails
        """
        try:
            part_name = self.default_part_name(part_name)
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
            part_name: Part to export (if None: everything the model exports)

        Raises:
            TiaCADParserError: If export fails

        Example:
            >>> doc = load_model("window_box.tiacad")
            >>> doc.export_3mf("output.3mf")  # Everything it exports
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
                # What it exports, not the cutters and halves it is built from
                chosen = PartRegistry()
                for name in self.export_config["exports"]:
                    chosen.add(self.parts.get(name))
                export_3mf(chosen, output_path, self.metadata)
            else:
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
            part_name = self.default_part_name(part_name)
            return self.parts.get(part_name).geometry
        except Exception as e:
            raise TiaCADParserError(
                f"Failed to get assembly part '{part_name}': {str(e)}"
            ) from e

    def __repr__(self) -> str:
        part_count = len(self.parts.list_parts())
        return f"TiaCADDocument(parts={part_count}, metadata={self.metadata.get('name', 'Unnamed')})"
