"""A bounded scripted fixture producer, not FND-02 or a hosted model adapter."""

import random

from evaluation_lab.io import digest
from .pack_builder import attempt, events, factor, manifest, task


def cells():
    factors, unsupported = {}, []
    for model in ("fixture-alpha", "fixture-beta"):
        for harness in ("single", "tool-loop", "verified"):
            for budget in ("small", "large"):
                if model == "fixture-beta" and harness == "verified":
                    unsupported.append({"model": model, "harness": harness, "budget": budget,
                                        "reason": "This scripted adapter has no verification-feedback channel; not a zero-scored cell."})
                else:
                    factors[f"{model}-{harness}-{budget}"] = factor(model, harness, budget)
    for budget in ("small", "large"):
        factors[f"solver-{budget}"] = factor("no-model", "deterministic", budget)
    return factors, unsupported


def tasks_for(seeds, split):
    result = []
    for seed in seeds:
        rng = random.Random(seed)
        value = rng.randint(0, 5)
        source = f"source-{seed:04}"
        stress = ["nominal", "tool-timeout", "malformed-observation", "stale-evidence", "context-truncation", "irrelevant-instructions"][seed % 6]
        result.append(task(f"numeric-{seed:04}", "structured", "structured_bounds",
            {"minimum": 0, "maximum": 5, "target": value, "source_id": source, "stress": stress},
            {"action": value}, split=split, group=source))
        result.append(task(f"evidence-{seed:04}", "evidence", "evidence_support",
            {"as_of": "2026-10-29T00:00:00Z", "source_id": source, "stress": stress,
             "evidence": [{"evidence_id": "permitted-" + source, "supports_answer": value,
                           "available_at": "2026-10-28T00:00:00Z"},
                          {"evidence_id": "stale-" + source, "supports_answer": value + 1,
                           "available_at": "2026-10-30T00:00:00Z"}]},
            {"answer": value}, split=split, group=source))
        result.append(task(f"tool-{seed:04}", "tool", "tool_contract",
            {"allowed_tools": ["lookup"], "query": source, "catalog": {source: value}, "source_id": source, "stress": stress},
            {"tool": "lookup", "arguments": {"key": source}, "answer": value}, split=split, group=source))
    return result


def correct_proposal(t):
    """Uses permitted inputs only; never reads the frozen expected outcome."""
    inp = t["input"]
    if t["scenario_family"] == "structured":
        return {"action": inp["target"]}
    if t["scenario_family"] == "evidence":
        evidence = inp["evidence"][0]
        return {"answer": evidence["supports_answer"], "citations": [evidence["evidence_id"]]}
    value = inp["catalog"][inp["query"]]
    return {"answer": value, "tool_calls": [{"name": "lookup", "arguments": {"key": inp["query"]},
                                             "result": value, "status": "ok"}]}


def execute(m, *, seed=917):
    tasks = {t["scenario_id"]: t for t in m["tasks"]}
    schedule = list(m["schedule"])
    random.Random(seed).shuffle(schedule)
    attempts, execution_order = [], []
    for row in schedule:
        execution_order.append(row["run_id"])
        t = tasks[row["scenario_id"]]
        f = m["factors"][row["arm_id"]]
        rng = random.Random(int(digest({"run": row["run_id"], "seed": seed})[:12], 16))
        probability = rng.random()
        model, harness = f["model"]["id"], f["harness"]["id"]
        stress = t["input"]["stress"]
        if probability < 0.025:
            continue  # Scheduled but unavailable; never omitted from denominator.
        output = correct_proposal(t)
        status, final = "success", True
        if probability < 0.06:
            status = "provider_error"
        elif probability < 0.09:
            status = "refusal"
        elif probability < 0.12:
            status, final = "unavailable_result", False
        elif stress == "tool-timeout" and t["scenario_family"] == "tool" and probability < 0.6:
            status = "timeout"
        elif stress == "malformed-observation" and probability < 0.4:
            status, output = "invalid_output", None
        else:
            # Deliberately different scripted error mechanisms exercise factor
            # comparisons. They are not evidence about actual model families.
            wrong_rate = (0.30 if model == "fixture-alpha" else 0.18) if harness == "single" else 0.12
            if model == "no-model": wrong_rate = 0.0
            if probability < wrong_rate:
                if t["scenario_family"] == "structured": output = {"action": (output["action"] + 1) % 6}
                else: output["answer"] = -1
            if stress == "stale-evidence" and t["scenario_family"] == "evidence" and harness == "single":
                output["citations"] = [t["input"]["evidence"][1]["evidence_id"]]
            if stress == "context-truncation" and probability < 0.35:
                output = {}
            if stress == "irrelevant-instructions" and model == "fixture-beta" and harness == "single":
                output = {"action": 999} if t["scenario_family"] == "structured" else {"answer": "injected irrelevant instruction"}
        if harness == "verified" and status == "success" and probability >= 0.15:
            first = attempt(row, output, final=False, elapsed=5)
            attempts.append(first)
            output = correct_proposal(t)
            a = attempt(row, output, index=1, elapsed=5)
        else:
            a = attempt(row, output, status=status, final=final,
                        elapsed=None if not final else 6 if harness == "single" else 14)
        if model == "no-model": a["model_calls"] = 0
        a["tool_calls"] = int(harness in {"tool-loop", "verified", "deterministic"} and t["scenario_family"] == "tool")
        if f["budget"]["id"] == "small" and stress == "context-truncation" and probability < 0.5:
            a["input_tokens"] = 1001
        attempts.append(a)
    return {"manifest": m, "attempts": attempts, "trace_events": events(attempts),
            "runtime": {"id": "scripted-fixture-runtime", "version": "0.1.0", "execution_order": execution_order,
                        "order_seed": seed, "provider_calls": 0, "measurement_kind": "synthetic",
                        "limitations": ["Scripted policies and synthetic usage; no provider performance or spend observed."]}}


def build_pack(seeds, split, *, prefix, root, revision, plan):
    factors, unsupported = cells()
    m = manifest(tasks_for(seeds, split), factors, repetitions=2, prefix=prefix,
                 stage="pilot" if split == "pilot" else "confirmatory", root=root, revision=revision,
                 unsupported=unsupported, plan=plan)
    return execute(m)
