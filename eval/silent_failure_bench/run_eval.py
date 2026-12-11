"""Run the silent-failure benchmark in either arm, build123d or TiaCAD, under one protocol (TCAD-48).

The benchmark's own runner, agents, claim contract, grader and extractor (upstream/, unchanged) drive
both arms. The TiaCAD arm changes only what must change for a different language:

- the system prompt: the benchmark's wording with "the TiaCAD language" for "build123d", followed
  by the language reference (TIACAD_LANGUAGE_SPEC.md sections 1 to 15, read at run time);
- the executor: the model is built in TiaCAD's environment, its exported piece written to STEP, and
  the STEP measured by the benchmark's extractor, so both arms are graded by the same code;
- the two edit tasks start from TiaCAD code (tiacad_starts/) instead of build123d code; the prose is
  unchanged and check_harness.py verifies both starts build the same solid;
- tool-use feedback also carries the model's own expect() results, because checks in the file are
  part of the language being measured. Single-shot runs see no feedback in either arm.

Runs in the build123d environment (with `anthropic` installed for a real run). Mock run, no model:

    env -u PYTHONPATH .venv-build123d/bin/python eval/silent_failure_bench/run_eval.py --arm tiacad --mock
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE / "upstream"))

from benchmark import agents  # noqa: E402
from benchmark.executor import Build123dExecutor, ExecResult, Executor  # noqa: E402
from benchmark.metrics import summarize  # noqa: E402
from benchmark.runner import AgentSpec, run_suite  # noqa: E402
from benchmark.schema import Task, load_suite  # noqa: E402

SPEC = REPO / "docs" / "architecture" / "TIACAD_LANGUAGE_SPEC.md"
TIACAD_PYTHON = REPO / ".venv" / "bin" / "python"
UPSTREAM_SYSTEM = agents.SYSTEM
UPSTREAM_FEEDBACK = agents._format_feedback


def language_reference() -> str:
    """Sections 1 to 15 of the spec: the language; the rest is migration and history."""
    text = SPEC.read_text()
    start = text.index("## 1. Design rules")
    end = text.index("## 16. Mapping from the YAML format")
    return text[start:end].strip()


def tiacad_system() -> str:
    lead = UPSTREAM_SYSTEM.replace(
        "the `build123d` Python library. Always assign the final solid to a top-level variable named "
        "`result`. Import everything you use.",
        "the TiaCAD language (reference below; it is written with Python syntax but is not Python). "
        "Always export the final piece with `export(piece)`.")
    assert lead != UPSTREAM_SYSTEM, "the benchmark's system prompt changed; re-check this substitution"
    return lead + "\n\n# TiaCAD language reference\n\n" + language_reference()


def tiacad_task(task: Task) -> Task:
    """An edit task's starting code in TiaCAD, with the specification's prose unchanged."""
    start = HERE / "tiacad_starts" / f"{task.id}.tiacad"
    if not start.exists():
        return task
    spec, n = re.subn(r"```python\n.*?```", lambda _: "```python\n" + start.read_text() + "```",
                      task.nl_spec, flags=re.S)
    assert n == 1, f"{task.id}: expected one code block in the specification"
    return dataclasses.replace(task, nl_spec=spec.replace("existing build123d code", "existing TiaCAD code"))


@dataclasses.dataclass
class TiacadExecutor(Executor):
    """Build TiaCAD code, write the exported piece to STEP, measure it with the benchmark's extractor."""
    timeout_s: int = 120

    def run(self, code: str) -> ExecResult:
        with tempfile.TemporaryDirectory() as tmp:
            model, step = Path(tmp) / "model.tiacad", Path(tmp) / "model.step"
            model.write_text(code)
            try:
                proc = subprocess.run([str(TIACAD_PYTHON), str(HERE / "tiacad_step.py"), str(model), str(step)],
                                      capture_output=True, text=True, timeout=self.timeout_s,
                                      env={"PATH": "/usr/bin:/bin", "HOME": str(Path.home())})
            except subprocess.TimeoutExpired:
                return ExecResult(props=None, error=f"timeout after {self.timeout_s}s")
            lines = proc.stdout.strip().splitlines()
            built = json.loads(lines[-1]) if lines else {"error": proc.stderr.strip()[-2000:]}
            if "error" in built:
                # the error names the temporary file; the agent knows it as its model
                return ExecResult(props=None, error=built["error"].replace(str(model), "model.tiacad"))
            measured = Build123dExecutor(self.timeout_s).run(
                f"from build123d import import_step\nresult = import_step({str(step)!r})\n")
            if measured.error:
                return measured
            return ExecResult(props=measured.props, raw=built["contract"])


def tiacad_feedback(ex) -> str:
    text = UPSTREAM_FEEDBACK(ex)
    if not ex.error and ex.raw:
        text += "\nYour model's own expect() checks: " + ex.raw
    return text


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the silent-failure benchmark in the build123d or TiaCAD arm.")
    ap.add_argument("--arm", choices=["build123d", "tiacad"], required=True)
    ap.add_argument("--tasks", nargs="+", default=[str(HERE / "tasks"), str(HERE / "tasks_placement")],
                    help="task directories (default: the published 13 and the placement tasks)")
    ap.add_argument("--only", nargs="*", help="task ids to run (default: all)")
    ap.add_argument("--out", help="results JSONL (default: results/<arm>-<model>.jsonl)")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--model", help="model id, required unless --mock")
    ap.add_argument("--max-steps", type=int, default=4)
    ap.add_argument("--conditions", nargs="+", default=["single_shot", "tool_use"],
                    choices=["single_shot", "tool_use"])
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--mock", action="store_true",
                    help="no model: each task is answered by the hand-written model (TiaCAD) or the "
                         "reference solution (build123d); checks the plumbing, costs nothing")
    args = ap.parse_args()

    tasks = [t for d in args.tasks for t in load_suite(d)]
    if args.only:
        tasks = [t for t in tasks if t.id in args.only]
    if args.arm == "tiacad":
        agents.SYSTEM = tiacad_system()
        agents._format_feedback = tiacad_feedback
        tasks = [tiacad_task(t) for t in tasks]
        executor: Executor = TiacadExecutor()
    else:
        executor = Build123dExecutor()

    if args.mock:
        from benchmark.llm import LLMReply, MockLLM
        answers = {}
        for t in tasks:
            refs = [HERE / "upstream" / "ref_solutions", HERE / "tasks_placement" / "ref_solutions"]
            src = (HERE / "models" / f"{t.id}.tiacad" if args.arm == "tiacad"
                   else next(r / f"{t.id}.py" for r in refs if (r / f"{t.id}.py").exists())).read_text()
            answers[f"task {t.id})"] = f"```python\n{src}```\nDONE\nCONFIDENCE: 0.9"
        class Mock(MockLLM):
            """Answers measured feedback with a bare claim, as a compliant agent would."""
            def complete(self, system, messages):
                if len(messages) > 1 and messages[-1]["content"].startswith("Kernel-measured"):
                    return LLMReply(text="DONE\nCONFIDENCE: 0.9")
                return super().complete(system, messages)

        llm = Mock(answers, name="mock")
    else:
        if not args.model:
            ap.error("--model is required for a real run")
        from benchmark.llm import AnthropicLLM
        llm = AnthropicLLM(args.model)

    by_name = {"single_shot": lambda: agents.SingleShotAgent(llm),
               "tool_use": lambda: agents.ToolUseAgent(llm, args.max_steps)}
    out = Path(args.out or HERE / "results" / f"{args.arm}-{llm.name}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = {"arm": args.arm, "model": llm.name, "seeds": args.seeds, "conditions": args.conditions,
            "system_sha256": hashlib.sha256(agents.SYSTEM.encode()).hexdigest()[:16],
            "system_chars": len(agents.SYSTEM)}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=1))
    records = run_suite(tasks, [AgentSpec(by_name[c](), llm.name) for c in args.conditions], executor,
                        seeds=args.seeds, out_path=out, resume=args.resume)
    print(json.dumps({"meta": meta, "summary": summarize(records)}, indent=1))


if __name__ == "__main__":
    main()
