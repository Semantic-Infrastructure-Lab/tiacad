"""The one way to load a model: picks the front end from the file's content.

Everything that reads a model file goes through load_model(), so the YAML format and the TiaCAD
language (docs/architecture/TIACAD_LANGUAGE_SPEC.md) can live side by side while models migrate.
The extension does not decide the format: today's examples/validation/*.tiacad files are YAML.
"""

import ast
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple, List

from .utils.exceptions import TiaCADParserError

if TYPE_CHECKING:
    from .document import TiaCADDocument
    from .geometry import GeometryBackend

YAML, LANGUAGE = "yaml", "tiacad"
_UNIT = re.compile(r'(?<![\w.])(\d+(?:\.\d+)?)(mm|cm|in|ft)\b')   # 9.5in is a number, not a syntax error


def detect_format(text: str) -> str:
    """'tiacad' if the text is the TiaCAD language, else 'yaml'.

    The language is a subset of Python's expression grammar whose statements are assignments and
    export()/expect() calls. YAML block mappings (`parts:`) are not valid Python, and a YAML flow
    mapping that happens to parse as Python has no assignment, so neither is mistaken for it."""
    try:
        tree = ast.parse(_UNIT.sub(r'(\1)', text))
    except SyntaxError:
        return YAML
    for node in tree.body:
        if isinstance(node, ast.Assign):
            return LANGUAGE
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) \
                and getattr(node.value.func, "id", None) in ("export", "expect"):
            return LANGUAGE
    return YAML


def detect_file_format(path) -> str:
    return detect_format(Path(path).read_text(encoding="utf-8"))


def load_model(
    path,
    *,
    param_overrides: Optional[Dict[str, Any]] = None,
    validate_schema: bool = False,
    build_graph: bool = False,
    backend: Optional["GeometryBackend"] = None,
) -> "TiaCADDocument":
    """Build the model in `path` and return its document.

    `validate_schema` applies to YAML only (the language checks every name and keyword itself)."""
    path = str(path)
    try:
        fmt = detect_file_format(path)
    except FileNotFoundError:
        raise TiaCADParserError(f"File not found: {path}", file_path=path)
    if fmt == LANGUAGE:
        raise TiaCADParserError(
            f"{path} is written in the TiaCAD language, whose front end is not built yet "
            "(TIACAD_LANGUAGE_SPEC.md section 20.2, phase 2)", file_path=path)
    from .parser.tiacad_parser import TiaCADParser
    return TiaCADParser.parse_file(path, validate_schema=validate_schema, build_graph=build_graph,
                                   backend=backend, param_overrides=param_overrides)


def validate_model(path) -> Tuple[bool, List[str]]:
    """Load the model and report (ok, errors) instead of raising."""
    try:
        load_model(path)
        return True, []
    except TiaCADParserError as e:
        return False, [str(e)]
    except Exception as e:   # a builder bug still reports, as validate_file always did
        return False, [f"Unexpected error: {e}"]
