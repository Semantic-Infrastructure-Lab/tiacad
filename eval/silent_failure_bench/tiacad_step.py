"""Build a TiaCAD model and write its exported piece to STEP, for the benchmark's own extractor.

Runs in TiaCAD's environment. Prints one JSON line: {"step": path, "piece": name, "contract": text}
on success, or {"error": text} when the model does not build (the text is what `tiacad build`
would show the user, file and line included). A failed contract is reported but does not stop the
export: the benchmark grades the geometry, and an agent may claim success despite its own checks.

    env -u PYTHONPATH .venv/bin/python eval/silent_failure_bench/tiacad_step.py MODEL.tiacad OUT.step
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import cadquery as cq  # noqa: E402

from tiacad_core.loader import load_model  # noqa: E402
from tiacad_core.testing.contracts import ContractError, check_contract  # noqa: E402


def export_step(model: str, out: str) -> dict:
    try:
        doc = load_model(model)
        name = doc.default_part_name()
        shape = doc.get_part(name).geometry.val()
    except Exception as e:  # noqa: BLE001 - every build failure is reported, not raised
        return {"error": f"{type(e).__name__}: {e}"}
    cq.exporters.export(cq.Workplane().add(shape), out, exportType="STEP")
    try:
        contract = check_contract(doc).summary()
    except ContractError as e:
        contract = f"no contract checked ({e})"
    except Exception as e:  # noqa: BLE001
        contract = f"contract check failed to run: {type(e).__name__}: {e}"
    return {"step": out, "piece": name, "contract": contract}


if __name__ == "__main__":
    print(json.dumps(export_step(sys.argv[1], sys.argv[2])))
