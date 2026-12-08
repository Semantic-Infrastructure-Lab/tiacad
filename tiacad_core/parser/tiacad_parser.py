"""Main public parser entry points for TiaCAD YAML documents."""

import logging
import yaml
from typing import TYPE_CHECKING, Any, Dict, Optional

from ..part import PartRegistry
from .component_importer import ComponentImporter
from .parameter_resolver import ParameterResolver
from .yaml_with_lines import parse_yaml_with_lines, LineTracker
from .errors import TiaCADParserError
from ..document import TiaCADDocument, resolve_default_part_name  # noqa: F401  (re-exported)
from .parse_pipeline import (
    apply_parameter_overrides, parse_tiacad_dict, normalize_yaml_aliases, extract_yaml_sections,
)

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from ..dag import ModelGraph
    from ..geometry import GeometryBackend


class TiaCADParser:
    """
    Main parser for TiaCAD YAML files.

    Usage:
        # Parse from file
        doc = TiaCADParser.parse_file("model.yaml")

        # Export
        doc.export_stl("output.stl")

        # Access parts
        part = doc.get_part("my_part")
    """

    SUPPORTED_SCHEMA_VERSIONS = ["3.0"]

    @staticmethod
    def parse_file(
        file_path: str,
        validate_schema: bool = False,
        build_graph: bool = False,
        backend: Optional["GeometryBackend"] = None,
        param_overrides: Optional[Dict[str, Any]] = None,
    ) -> TiaCADDocument:
        """
        Parse a TiaCAD YAML file.

        Args:
            file_path: Path to YAML file
            validate_schema: If True, validate against JSON schema before parsing
            build_graph: If True, build dependency graph (for DAG features)
            param_overrides: Replace declared top-level parameters (unknown names rejected)

        Returns:
            TiaCADDocument ready for export

        Raises:
            TiaCADParserError: If parsing fails
        """
        logger.info(f"Parsing TiaCAD file: {file_path}")

        # Load YAML with line tracking
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                yaml_string = f.read()
            yaml_data, line_tracker = parse_yaml_with_lines(yaml_string, filename=file_path)
        except FileNotFoundError:
            raise TiaCADParserError(f"File not found: {file_path}", file_path=file_path)
        except yaml.YAMLError as e:
            raise TiaCADParserError(f"Invalid YAML: {str(e)}", file_path=file_path)
        except Exception as e:
            raise TiaCADParserError(f"Failed to load file: {str(e)}", file_path=file_path)

        # Parse the loaded YAML
        return TiaCADParser.parse_dict(
            yaml_data,
            file_path=file_path,
            validate_schema=validate_schema,
            build_graph=build_graph,
            line_tracker=line_tracker,
            yaml_string=yaml_string,
            backend=backend,
            param_overrides=param_overrides,
        )

    @staticmethod
    def parse_string(
        yaml_string: str,
        backend: Optional["GeometryBackend"] = None,
    ) -> TiaCADDocument:
        """
        Parse a TiaCAD YAML string.

        Args:
            yaml_string: YAML content as string

        Returns:
            TiaCADDocument ready for export

        Raises:
            TiaCADParserError: If parsing fails
        """
        try:
            yaml_data, line_tracker = parse_yaml_with_lines(yaml_string)
        except (yaml.YAMLError, ValueError) as e:
            raise TiaCADParserError(f"Invalid YAML: {str(e)}")

        return TiaCADParser.parse_dict(
            yaml_data,
            line_tracker=line_tracker,
            yaml_string=yaml_string,
            backend=backend,
        )

    @staticmethod
    def _normalize_yaml_aliases(yaml_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize YAML aliases to canonical field names.

        Supports user-friendly aliases:
        - 'anchors:' -> 'references:' (v3.2+)

        Args:
            yaml_data: Parsed YAML data

        Returns:
            Normalized YAML data with canonical field names

        Raises:
            TiaCADParserError: If both alias and canonical names are present
        """
        return normalize_yaml_aliases(yaml_data)

    @staticmethod
    def _maybe_build_graph(yaml_data: Dict[str, Any], file_path: Optional[str], build_graph: bool):
        """Build dependency graph if requested; returns graph or None."""
        from .parse_pipeline import maybe_build_graph

        return maybe_build_graph(yaml_data, file_path, build_graph)

    @staticmethod
    def _resolve_color_palette(colors_palette: Dict, param_resolver: ParameterResolver) -> Dict:
        """Resolve parameter expressions in all palette color values."""
        from .parse_pipeline import resolve_color_palette

        return resolve_color_palette(colors_palette, param_resolver)

    @staticmethod
    def _build_sketches_from_spec(sketches_spec: Dict, param_resolver: ParameterResolver) -> Dict:
        """Build all sketches from YAML spec."""
        from .parse_pipeline import build_sketches_from_spec

        return build_sketches_from_spec(sketches_spec, param_resolver)

    @staticmethod
    def _resolve_references(references_spec: Dict, param_resolver: ParameterResolver) -> Dict:
        """Resolve parameter expressions in all spatial references."""
        from .parse_pipeline import resolve_references

        return resolve_references(references_spec, param_resolver)

    @staticmethod
    def _build_export_config(export_spec: Dict) -> Dict:
        """Build export configuration dict from YAML export section."""
        from .parse_pipeline import build_export_config

        return build_export_config(export_spec)

    @staticmethod
    def _extract_yaml_sections(yaml_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract all top-level YAML sections into a named dict."""
        return extract_yaml_sections(yaml_data)

    @staticmethod
    def parse_dict(
        yaml_data: Dict[str, Any],
        file_path: Optional[str] = None,
        validate_schema: bool = False,
        build_graph: bool = False,
        line_tracker: Optional[LineTracker] = None,
        yaml_string: Optional[str] = None,
        backend: Optional["GeometryBackend"] = None,
        param_overrides: Optional[Dict[str, Any]] = None,
    ) -> TiaCADDocument:
        """Parse TiaCAD data from a dict; returns TiaCADDocument or raises TiaCADParserError."""
        return parse_tiacad_dict(
            apply_parameter_overrides(yaml_data, param_overrides, file_path=file_path),
            document_factory=TiaCADDocument,
            supported_schema_versions=TiaCADParser.SUPPORTED_SCHEMA_VERSIONS,
            load_imports=ComponentImporter.load_imports,
            file_path=file_path,
            validate_schema=validate_schema,
            build_graph=build_graph,
            line_tracker=line_tracker,
            yaml_string=yaml_string,
            backend=backend,
        )

    @staticmethod
    def validate_file(file_path: str) -> tuple[bool, list[str]]:
        """
        Validate a TiaCAD YAML file without building geometry.

        Args:
            file_path: Path to YAML file

        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []

        try:
            # Try to parse
            TiaCADParser.parse_file(file_path)
            return (True, [])
        except TiaCADParserError as e:
            errors.append(str(e))
            return (False, errors)
        except Exception as e:
            errors.append(f"Unexpected error: {str(e)}")
            return (False, errors)


# Convenience function for quick usage
def parse(file_path: str) -> TiaCADDocument:
    """
    Quick parse function.

    Args:
        file_path: Path to TiaCAD YAML file

    Returns:
        TiaCADDocument

    Example:
        from tiacad_core.parser import parse
        doc = parse("model.yaml")
        doc.export_stl("output.stl")
    """
    return TiaCADParser.parse_file(file_path)


# CLI invocation detection and deprecation warning
if __name__ == '__main__':
    import sys
    print("\n" + "=" * 70, file=sys.stderr)
    print("⚠️  WARNING: Direct parser module invocation is DEPRECATED", file=sys.stderr)
    print("=" * 70, file=sys.stderr)
    print(file=sys.stderr)
    print("You are using:", file=sys.stderr)
    print("  python -m tiacad_core.parser.tiacad_parser file.yaml", file=sys.stderr)
    print(file=sys.stderr)
    print("Please use the modern CLI instead:", file=sys.stderr)
    print("  tiacad build file.yaml", file=sys.stderr)
    print(file=sys.stderr)
    print("Benefits of the new CLI:", file=sys.stderr)
    print("  ✅ Defaults to modern 3MF format (not legacy STL)", file=sys.stderr)
    print("  ✅ Progress indicators and colored output", file=sys.stderr)
    print("  ✅ Better error messages with context", file=sys.stderr)
    print("  ✅ Multiple output formats: 3MF, STEP, STL", file=sys.stderr)
    print("  ✅ Validation and info subcommands", file=sys.stderr)
    print(file=sys.stderr)
    print("=" * 70, file=sys.stderr)
    print("\nContinuing with legacy STL output...\n", file=sys.stderr)

    # Legacy behavior: parse and export to STL
    if len(sys.argv) < 2:
        print("Usage: python -m tiacad_core.parser.tiacad_parser <file.yaml>", file=sys.stderr)
        sys.exit(1)

    file_path = sys.argv[1]
    try:
        from pathlib import Path
        doc = TiaCADParser.parse_file(file_path)
        output_path = Path(file_path).stem + ".stl"
        doc.export_stl(output_path)
        print(f"✓ Exported to {output_path} (legacy STL format)", file=sys.stderr)
        print(f"\nTIP: Use 'tiacad build {file_path}' for modern 3MF output\n", file=sys.stderr)
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        sys.exit(1)
