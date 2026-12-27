"""The one way to load a model: picks the front end from the file's content.

Everything that reads a model file goes through load_model(), so the YAML format and the TiaCAD
language (docs/architecture/TIACAD_LANGUAGE_SPEC.md) can live side by side while models migrate.
The extension does not decide the format: examples/validation/negative*/*.tiacad files are YAML.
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
_LANGUAGE_LINE = re.compile(r'^(?:[A-Za-z_]\w*\s*=(?!=)|(?:export|expect)\s*\()', re.M)


def detect_format(text: str) -> str:
    """'tiacad' if the text is the TiaCAD language, else 'yaml'.

    YAML block mappings (`parts:` with indented children) are not valid Python. YAML that does
    parse as Python is a bare value (a flow mapping, a plain word) or flat `key: value` lines, which
    Python reads as annotations; the language uses neither. Any other statement (an assignment, a
    call, or a loop or import the language then rejects with its own message) marks the language."""
    try:
        tree = ast.parse(_UNIT.sub(r'(\1)', text))
    except SyntaxError:
        # Not Python: a YAML model, or a language model with a typo. A language statement starts a
        # line with `name =` or `export(`/`expect(`; a top-level YAML key ends in `:` instead. Sending
        # a mistyped language file to the YAML parser gave errors with no line (TCAD-56).
        return LANGUAGE if _LANGUAGE_LINE.search(text) else YAML
    for node in tree.body:
        if isinstance(node, ast.AnnAssign):
            continue
        if not isinstance(node, ast.Expr) or isinstance(node.value, ast.Call):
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
    if not Path(path).read_text(encoding="utf-8").strip():
        raise TiaCADParserError(f"{path}: the file is empty", file_path=path)
    if fmt == LANGUAGE:
        from .language import build_document
        return build_document(path, param_overrides=param_overrides)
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
