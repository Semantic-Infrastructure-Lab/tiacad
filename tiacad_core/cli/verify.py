"""`tiacad verify` — check models against their own expect() statements."""

import glob
import json
import traceback
from pathlib import Path

from ._common import _echo_overrides, _parse_set_args
from .output import print_error, print_info, print_success, print_warning


def _verify(path, overrides, args, prefix):
    """Check one model and report it. Returns (ok, the --json record)."""
    from ..loader import load_model
    from ..testing.contracts import ContractError, check_contract

    try:
        doc = load_model(str(path), param_overrides=dict(overrides))
        if doc.metadata.get('format') == 'tiacad' and not doc.parts.list_parts():
            print_info(f"{prefix}only numbers, for other models to use(); there is no piece to check")
            return True, {'file': str(path), 'ok': True, 'part_name': None, 'warnings': [], 'violations': []}
        result = check_contract(doc)
    except ContractError as e:
        print_error(f"{prefix or path.name + ': '}{e}")
        return False, {'file': str(path), 'error': str(e)}
    except Exception as e:
        print_error(f"Verify failed: {e}")
        if args.verbose:
            traceback.print_exc()
        return False, {'file': str(path), 'error': str(e)}

    warnings = doc.model_warnings()
    for message in warnings:
        print_warning(prefix + message)
    if result.ok:
        print_success(prefix + result.summary())
    else:
        print_error(prefix + result.summary())
        if overrides:
            print_warning("Contract is written for the default parameter values; failures under --set may be expected")
    return result.ok, {
        'file': str(path),
        'ok': result.ok,
        'part_name': result.part_name,
        'warnings': warnings,
        'violations': [{'check': v.check, 'message': v.message} for v in result.violations],
    }


def cmd_verify(args):
    """
    Build each model and check every expect() in it. Exit status 0 only when all of them pass.

    With --json, one file prints one record and several print a list.
    """
    paths, missing = [], False
    for given in args.files:
        found = [given] if Path(given).is_file() else sorted(glob.glob(given, recursive=True))
        if not found:
            print_error(f"File not found: {given}")
            missing = True
        paths += map(Path, found)
    try:
        overrides = _parse_set_args(getattr(args, 'set', None))
    except Exception as e:
        print_error(f"Verify failed: {e}")
        return 1
    _echo_overrides(overrides)

    results = [_verify(path, overrides, args, f"{path}: " if len(paths) > 1 else "") for path in paths]
    failed = [record['file'] for ok, record in results if not ok]
    if len(results) > 1:
        line = f"{len(results) - len(failed)} of {len(results)} models pass"
        if failed:
            print_error(f"{line}; these do not: {', '.join(failed)}")
        else:
            print_success(line)
    if args.json and results:
        records = [record for _, record in results]
        print(json.dumps(records if len(records) > 1 else records[0], indent=2, sort_keys=True))
    return 1 if failed or missing else 0
