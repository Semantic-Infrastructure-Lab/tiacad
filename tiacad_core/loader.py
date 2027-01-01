"""The one way to load a model.

Every command and script that reads a model file goes through load_model(). Models are written in the TiaCAD language
(docs/architecture/TIACAD_LANGUAGE_SPEC.md). The YAML format they used to be in is recognised only to say what to do about it:
`tiacad convert`.
"""

import ast
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple

from .utils.exceptions import TiaCADParserError

if TYPE_CHECKING:
    from .document import TiaCADDocument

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
        # a mistyped language file to YAML would hide the line of the mistake (TCAD-56).
        return LANGUAGE if _LANGUAGE_LINE.search(text) else YAML
    for node in tree.body:
        if isinstance(node, ast.AnnAssign):
            continue
        if not isinstance(node, ast.Expr) or isinstance(node.value, ast.Call):
            return LANGUAGE
    return YAML


def detect_file_format(path) -> str:
    return detect_format(Path(path).read_text(encoding="utf-8"))


def load_model(path, *, param_overrides: Optional[Dict[str, Any]] = None) -> "TiaCADDocument":
    """Build the model in `path` and return its document."""
    path = str(path)
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        raise TiaCADParserError(f"File not found: {path}", file_path=path)
    if not text.strip():
        raise TiaCADParserError(f"{path}: the file is empty", file_path=path)
    if detect_format(text) == YAML:
        raise TiaCADParserError(f"{path}: this is not in the TiaCAD language. If it is a YAML model, TiaCAD no longer reads those; "
                                f"rewrite it with: tiacad convert {path} -o {Path(path).stem}.tiacad")
    from .language import build_document
    return build_document(path, param_overrides=param_overrides)


def validate_model(path) -> Tuple[bool, List[str]]:
    """Load the model and report (ok, errors) instead of raising."""
    try:
        load_model(path)
        return True, []
    except TiaCADParserError as e:
        return False, [str(e)]
    except Exception as e:   # a builder bug still reports, as validate_file always did
        return False, [f"Unexpected error: {e}"]
