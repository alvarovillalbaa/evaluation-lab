"""Materialize the manually authored known answers as portable trace input."""

from pathlib import Path

from evaluation_lab.io import load
from .pack_builder import attempt, events, manifest, task


def build(*, root=None):
    cases = load(Path(__file__).resolve().parents[1] / "fixtures/known-answers.json")
    predicates = {"structured": "structured_bounds", "evidence": "evidence_support", "tool": "tool_contract"}
    tasks = [task(c["id"], c["family"], predicates[c["family"]], c["input"], c["expected"]) for c in cases["cases"]]
    m = manifest(tasks, root=root)
    rows = {r["scenario_id"]: r for r in m["schedule"]}
    attempts = []
    for case in cases["cases"]:
        if case["status"] == "unattempted":
            continue
        row = rows[case["id"]]
        if case.get("retry"):
            attempts.append(attempt(row, status="provider_error", final=False))
        attempts.append(attempt(row, case["output"], status=case["status"], index=int(case.get("retry", False)),
                                final=case.get("final", True), elapsed=case.get("elapsed", 2.0)))
    return {"manifest": m, "attempts": attempts, "trace_events": events(attempts)}, cases
