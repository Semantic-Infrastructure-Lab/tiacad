"""`tiacad describe` — a piece of a TiaCAD language model in words (tiacad_core/language/describe.py)."""

import json
import traceback
from pathlib import Path

from ._common import _parse_set_args
from .output import print_error


def cmd_describe(args):
    """Print a piece's sides, size, marks, join steps and neighbours, as text or --json."""
    from ..language.describe import describe, format_description
    from ..loader import LANGUAGE, detect_file_format

    input_file = Path(args.input)
    if not input_file.exists():
        print_error(f"File not found: {input_file}")
        return 1
    if detect_file_format(input_file) != LANGUAGE:
        print_error(f"{input_file}: this is not in the TiaCAD language; rewrite a YAML model with 'tiacad convert'")
        return 1
    try:
        overrides = _parse_set_args(getattr(args, 'set', None))
        name = args.part
        if name is None:
            from ..loader import load_model
            name = load_model(str(input_file), param_overrides=overrides).default_part_name()
        result = describe(input_file, name, overrides)
    except Exception as e:
        print_error(f"Describe failed: {e}")
        if args.verbose:
            traceback.print_exc()
        return 1
    print(json.dumps(result, indent=2) if args.json else format_description(result))
    return 0
