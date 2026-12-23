#!/usr/bin/env python3
"""Convert every YAML model with tiacad_core/language/convert.py and accept each with
scripts/compare_models.py; print a coverage report (TCAD-38 phase 5, TCAD-44).

Writes the converted files under OUT (default test_out/convert/, gitignored; never under examples/,
whose test gates scan it recursively) and never touches the originals.

    env -u PYTHONPATH .venv/bin/python scripts/convert_corpus.py [--out DIR] [--only SUBSTRING] [-j JOBS]
"""

import argparse
import collections
import glob
import importlib.util
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def corpus():
    from tiacad_core.loader import YAML, detect_file_format
    files = glob.glob(str(REPO / "examples/**/*.yaml"), recursive=True) + \
        glob.glob(str(REPO / "examples/**/*.tiacad"), recursive=True) + \
        glob.glob(str(REPO / "tiacad_core/stdlib/**/*.yaml"), recursive=True)
    return sorted(f for f in set(files) if detect_file_format(f) == YAML)


def one(job):
    """Convert and compare one model: (status, reason or None, line to print or None, only when verbose)."""
    f, out_dir = job
    from tiacad_core.language.convert import Unsupported, convert_file
    from tiacad_core.loader import load_model
    spec = importlib.util.spec_from_file_location("compare_models", REPO / "scripts/compare_models.py")
    cm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cm)

    rel = str(Path(f).relative_to(REPO))
    out = out_dir / (rel.replace("/", "__").rsplit(".", 1)[0] + ".tiacad")
    try:
        load_model(f)
    except Exception:
        return "YAML itself fails (negative test)", None, f"NEG  {rel}", True
    try:
        src, renamed = convert_file(f)
    except Unsupported as e:
        reason = re.sub(r"^\S+: ", "", str(e).replace(f, ""))
        key = re.sub(r"'[^']*'|\[[^\]]*\]|\{.*\}|\d+", "_", reason)[:70]
        return "unsupported", key, f"UNSUPPORTED {rel}: {e}", True
    except Exception as e:
        return "converter crashed", None, f"CRASH {rel}: {type(e).__name__}: {e}", False
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(src)
    try:
        results = cm.compare(f, out, renamed=renamed)
    except Exception as e:
        first = str(e).splitlines()[0]
        return "fails to build or compare", "build: " + first[:80], f"ERROR {rel}: {first[:160]}", False
    if results and all(ok for _, ok, _ in results):
        from tiacad_core.testing.contracts import check_contract
        contract = check_contract(load_model(out))
        if not contract.ok:
            why = "; ".join(f"[{v.check}] {v.message}" for v in contract.violations)
            return "same solids, but a contract fails", None, f"CONTRACT {rel}: {why[:200]}", False
        return "accepted", None, f"OK   {rel}", True
    bad = "; ".join(f"{n}: {m}" for n, ok, m in results if not ok)
    return "mismatch", None, f"BAD  {rel}: {bad[:200]}", False


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=REPO / "test_out/convert")
    ap.add_argument("--only", default="")
    ap.add_argument("-j", "--jobs", type=int, default=4, help="models converted at the same time (default 4)")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    status, reasons = collections.Counter(), collections.Counter()
    jobs = [(f, args.out) for f in corpus() if args.only in str(Path(f).relative_to(REPO))]
    with ProcessPoolExecutor(args.jobs) as pool:
        for state, reason, line, quiet in pool.map(one, jobs):
            status[state] += 1
            if reason:
                reasons[reason] += 1
            if args.verbose or not quiet:
                print(line)
    total = sum(status.values())
    print(f"\n{total} YAML models: " + ", ".join(f"{k} {v}" for k, v in status.most_common()))
    print("\nunsupported, by construct:")
    for k, v in reasons.most_common():
        print(f"  {v:3d}  {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
