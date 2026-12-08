#!/usr/bin/env python3
"""Convert every YAML model with tiacad_core/language/convert.py and accept each with
scripts/compare_models.py; print a coverage report (TCAD-38 phase 5, TCAD-44).

Writes the converted files under OUT (default test_out/convert/, gitignored; never under examples/,
whose test gates scan it recursively) and never touches the originals.

    env -u PYTHONPATH .venv/bin/python scripts/convert_corpus.py [--out DIR] [--only SUBSTRING]
"""

import argparse
import collections
import glob
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def corpus():
    from tiacad_core.loader import YAML, detect_file_format
    files = glob.glob(str(REPO / "examples/**/*.yaml"), recursive=True) + \
        glob.glob(str(REPO / "examples/**/*.tiacad"), recursive=True) + \
        glob.glob(str(REPO / "tiacad_core/stdlib/**/*.yaml"), recursive=True)
    return sorted(f for f in set(files) if detect_file_format(f) == YAML)


def main():
    from tiacad_core.language.convert import Unsupported, convert_file
    from tiacad_core.loader import load_model
    spec = importlib.util.spec_from_file_location("compare_models", REPO / "scripts/compare_models.py")
    cm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cm)

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=REPO / "test_out/convert")
    ap.add_argument("--only", default="")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()

    status, reasons = collections.Counter(), collections.Counter()
    for f in corpus():
        rel = str(Path(f).relative_to(REPO))
        if args.only not in rel:
            continue
        out = args.out / (rel.replace("/", "__").rsplit(".", 1)[0] + ".tiacad")
        try:
            load_model(f)
        except Exception:
            status["YAML itself fails (negative test)"] += 1
            if args.verbose:
                print(f"NEG  {rel}")
            continue
        try:
            src, renamed = convert_file(f)
        except Unsupported as e:
            reason = re.sub(r"^\S+: ", "", str(e).replace(f, ""))
            key = re.sub(r"'[^']*'|\[[^\]]*\]|\{.*\}|\d+", "_", reason)[:70]
            status["unsupported"] += 1
            reasons[key] += 1
            if args.verbose:
                print(f"UNSUPPORTED {rel}: {e}")
            continue
        except Exception as e:
            status["converter crashed"] += 1
            print(f"CRASH {rel}: {type(e).__name__}: {e}")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(src)
        try:
            results = cm.compare(f, out, renamed=renamed)
        except Exception as e:
            status["fails to build or compare"] += 1
            reasons["build: " + str(e).splitlines()[0][:80]] += 1
            print(f"ERROR {rel}: {str(e).splitlines()[0][:160]}")
            continue
        if results and all(ok for _, ok, _ in results):
            status["accepted"] += 1
            if args.verbose:
                print(f"OK   {rel}")
        else:
            status["mismatch"] += 1
            bad = "; ".join(f"{n}: {m}" for n, ok, m in results if not ok)
            print(f"BAD  {rel}: {bad[:200]}")
    total = sum(status.values())
    print(f"\n{total} YAML models: " + ", ".join(f"{k} {v}" for k, v in status.most_common()))
    print("\nunsupported, by construct:")
    for k, v in reasons.most_common():
        print(f"  {v:3d}  {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
