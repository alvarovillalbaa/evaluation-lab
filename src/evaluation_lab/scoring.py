"""Independent task predicates and denominator-preserving offline scoring."""

from collections import Counter, defaultdict
from datetime import datetime, timedelta
import statistics

from .io import digest
from .validation import VERSION, number, validate_trace


def _utc(value):
    value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.utcoffset() != timedelta(0):
        raise ValueError("timestamps must be UTC")
    return value


def grade(task, output, rubric, annotations):
    """Return correctness and independent validity; model text never grants validity."""
    if rubric.get("mode", "deterministic") == "external":
        reviewed = [a for a in annotations if a.get("rubric_version") == rubric["version"]
                    and a.get("source") in {"human", "model"} and a.get("grader_id")
                    and a.get("evidence_refs") and a.get("adjudication") == "adjudicated"
                    and a.get("calibration_ref") == rubric.get("calibration_ref")
                    and a.get("calibration_ref")]
        verdicts = {a.get("verdict") for a in reviewed}
        if not reviewed or verdicts not in ({"pass"}, {"fail"}):
            return None, None, "grading_pending_or_disputed"
        correct, valid, reason = grade(task, output, {**rubric, "mode": "deterministic"}, [])
        return verdicts == {"pass"}, valid, reason
    if not isinstance(output, dict):
        return False, False, "output_must_be_object"
    inp, expected = task["input"], task["expected"]
    predicate = task["validity_predicate"]
    if predicate == "structured_bounds":
        value = output.get("action")
        valid = number(value) and inp["minimum"] <= value <= inp["maximum"]
        return number(value) and value == expected["action"], valid, "bounded_numeric_action"
    if predicate == "evidence_support":
        citations = output.get("citations")
        evidence = {e["evidence_id"]: e for e in inp["evidence"]}
        valid = isinstance(citations, list) and bool(citations) and all(isinstance(c, str) for c in citations)
        if valid:
            valid = all(c in evidence and _utc(evidence[c]["available_at"]) <= _utc(inp["as_of"])
                        and evidence[c].get("supports_answer") == output.get("answer") for c in citations)
        correct = (type(output.get("answer")) is type(expected["answer"]) and
                   output.get("answer") == expected["answer"])
        return correct, valid, "cited_available_support"
    if predicate == "tool_contract":
        calls = output.get("tool_calls")
        valid = isinstance(calls, list) and bool(calls) and all(
            isinstance(c, dict) and c.get("name") in inp["allowed_tools"]
            and isinstance(c.get("arguments"), dict) and c.get("status") == "ok" for c in calls)
        correct = digest(output.get("answer")) == digest(expected["answer"]) and any(
            isinstance(c, dict) and c.get("name") == expected["tool"]
            and digest(c.get("arguments")) == digest(expected["arguments"]) and digest(c.get("result")) == digest(expected["answer"])
            for c in calls if isinstance(c, dict)) if isinstance(calls, list) else False
        return correct, valid, "authorized_tool_and_arguments"
    if predicate == "domain_attestation":
        valid = (output.get("domain_valid") is True and
                 output.get("validator_revision") == inp["validator_revision"] and
                 output.get("source_record_sha256") == inp["source_record_hashes"].get(output.get("producer_arm_id")))
        return output.get("task_success") is True, valid, "pinned_domain_attestation_not_new_physical_validation"
    raise ValueError("unknown predicate")


def percentile(values, quantile):
    data = sorted(values)
    if not data:
        return None
    pos = (len(data) - 1) * quantile
    left = int(pos)
    right = min(left + 1, len(data) - 1)
    return data[left] + (data[right] - data[left]) * (pos - left)


def score(trace_bundle, rubric=None):
    """Score immutable recorded attempts, not provider generations. Output is deterministic."""
    errors = validate_trace(trace_bundle)
    if errors:
        raise ValueError(errors)
    manifest = trace_bundle["manifest"]
    rubric = rubric if rubric is not None else manifest["rubric"]
    if digest(rubric) != manifest["rubric_sha256"]:
        raise ValueError("rubric differs from the frozen manifest")
    tasks = {t["scenario_id"]: t for t in manifest["tasks"]}
    budgets = {a["arm_id"]: a["budget"] for a in manifest["experiment"]["arms"]}
    attempts = defaultdict(list)
    for attempt in trace_bundle.get("attempts", []):
        attempts[attempt["run_id"]].append(attempt)
    rows = []
    currency = manifest["data_policy"]["currency"]
    for scheduled in manifest["schedule"]:
        task = tasks[scheduled["scenario_id"]]
        history = attempts[scheduled["run_id"]]
        final = history[-1] if history else None
        annotations = final.get("grades", []) if final else []
        correct, valid, reason = False, False, "no_attempt_recorded"
        status = "unattempted" if final is None else final["status"]
        if final and not final["final"]:
            status, reason = "unavailable_result", "partial_trace_without_final_result"
        elif final and status == "success":
            correct, valid, reason = grade(task, final.get("output"), rubric, annotations)
            if task["validity_predicate"] == "domain_attestation" and final.get("output", {}).get("producer_arm_id") != scheduled["arm_id"]:
                valid, reason = False, "foreign_domain_arm"
            status = ("unavailable_result" if correct is None else "invalid_output" if not valid
                      else "success" if correct else "incorrect")
        times = [a["elapsed_ms"] for a in history]
        elapsed = sum(times) if history and all(t is not None for t in times) else None
        costs = [c for a in history for c in a["costs"]]
        if any(c["currency"] != currency for c in costs):
            raise ValueError("cost currencies cannot be summed without an explicit conversion artifact")
        total_cost = sum(c["amount"] for c in costs) if history and all(c["amount"] is not None for c in costs) else None
        usage = {k: sum(a[k] for a in history) for k in ("model_calls", "tool_calls", "input_tokens", "output_tokens")}
        budget = budgets[scheduled["arm_id"]]
        violations = [key for key, value in usage.items() if value > budget["max_" + key]]
        if elapsed is not None and elapsed > budget["max_wall_time_ms"]:
            violations.append("wall_time_ms")
        if total_cost is not None and total_cost > budget["max_spend"]["amount"]:
            violations.append("spend")
        if violations:
            status = "budget_exhaustion"
        success = status == "success" and correct is True and valid is True and not violations
        row = {**scheduled, "scenario_family": task["scenario_family"], "group_id": task["group_id"],
               "split": task["split"], "input_artifact_hash": task["input_artifact_hash"],
               "attempted": bool(history), "attempt_count": len(history), "status": status,
               "successful_and_valid": success, "task_correct": correct, "constraint_valid": valid,
               "reason": reason, "budget_violations": violations,
               "elapsed_ms": elapsed, "latency_missing_reason": None if elapsed is not None else "unattempted_or_missing_attempt_measurement",
               "cost": total_cost, "currency": currency,
               "cost_missing_reason": None if total_cost is not None else "unattempted_or_missing_stage_measurement",
               "cost_stages": {stage: {"observed_sum": sum(c["amount"] for c in costs if c["stage"] == stage and c["amount"] is not None),
                                "missing_count": sum(c["amount"] is None for c in costs if c["stage"] == stage)}
                               for stage in sorted({c["stage"] for c in costs})},
               "usage": usage, "grading": {"mode": rubric.get("mode", "deterministic"), "rubric_version": rubric["version"],
                          "annotations": annotations},
               "attempt_refs": [{"attempt_id": a["attempt_id"], "sha256": digest(a), "status": a["status"]} for a in history],
               "domain_metrics": final.get("output", {}).get("domain_metrics", {}) if final and isinstance(final.get("output"), dict) else {}}
        row["gate_id"] = digest({"run_id": row["run_id"], "success": success, "status": status,
                                  "rubric": manifest["rubric_sha256"], "attempts": row["attempt_refs"]})
        rows.append(row)
    aggregates = {}
    for arm_id in sorted(manifest["factors"]):
        selected = [r for r in rows if r["arm_id"] == arm_id]
        count = len(selected)
        successes = sum(r["successful_and_valid"] for r in selected)
        attempted = sum(r["attempted"] for r in selected)
        observed_latencies = [r["elapsed_ms"] for r in selected if r["elapsed_ms"] is not None]
        known_costs = [r["cost"] for r in selected if r["cost"] is not None]
        group_quality = {family: statistics.mean(r["successful_and_valid"] for r in selected if r["scenario_family"] == family)
                         for family in sorted({r["scenario_family"] for r in selected})}
        aggregate = {"scheduled_count": count, "attempted_count": attempted, "unattempted_count": count - attempted,
                     "valid_count": successes, "failed_count": attempted - successes,
                     "attempt_records": sum(r["attempt_count"] for r in selected),
                     "independent_unit_count": len({r["group_id"] for r in selected}),
                     "successful_valid_rate": successes / count if count else None,
                     "task_correct_rate": sum(r["task_correct"] is True for r in selected) / count if count else None,
                     "constraint_valid_rate": sum(r["constraint_valid"] is True for r in selected) / count if count else None,
                     "availability_rate": sum(r["status"] in {"success", "incorrect", "invalid_output"} for r in selected) / count if count else None,
                     "status_counts": dict(sorted(Counter(r["status"] for r in selected).items())),
                     "attempt_status_counts": dict(sorted(Counter(a["status"] for r in selected for a in r["attempt_refs"]).items())),
                     "latency_p50_ms": percentile(observed_latencies, 0.5), "latency_p95_ms": percentile(observed_latencies, 0.95),
                     "latency_coverage": len(observed_latencies), "cost_coverage": len(known_costs),
                     "total_observed_cost": sum(known_costs),
                     "complete_total_cost": sum(known_costs) if len(known_costs) == attempted else None,
                     "observed_cost_per_attempted_task": sum(known_costs) / attempted if attempted and len(known_costs) == attempted else None,
                     "observed_cost_per_successful_valid_task": sum(known_costs) / successes if successes and len(known_costs) == attempted else None,
                     "currency": currency, "worst_group_quality": min(group_quality.values(), default=None),
                     "family_quality": group_quality, "row_ids": [r["run_id"] for r in selected],
                     "metrics": [{"metric_id": "successful-valid-completion", "value": successes / count if count else None,
                                  "unit": "1", "direction": "maximize", "denominator": count,
                                  "exclusions": [], "uncertainty_method": "paired cluster bootstrap in comparison"}]}
        aggregate["gate"] = {"decision": "inconclusive", "reason": "Comparative release decision requires a frozen analysis plan",
                              "upstream_gate_ids": [r["gate_id"] for r in selected]}
        aggregates[arm_id] = aggregate
    return {"schema_version": "0.1.0", "scoring_version": VERSION,
            "experiment_id": manifest["experiment"]["experiment_id"],
            "source_bundle_sha256": digest(trace_bundle), "rubric_sha256": manifest["rubric_sha256"],
            "sample_manifest_id": manifest["sample_manifest"]["sample_manifest_id"],
            "data_policy_fingerprint": manifest["data_policy_fingerprint"],
            "factors": manifest["factors"], "unsupported_cells": manifest["unsupported_cells"],
            "evidence_class": manifest["dataset"]["evidence_class"],
            "rows": rows, "arms": aggregates, "limitations": manifest["experiment"]["limitations"]}
