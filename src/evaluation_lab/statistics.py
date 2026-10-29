"""Paired cluster resampling; repetitions never enlarge independent N."""

from collections import defaultdict
import random
import statistics

from .io import digest
from .scoring import percentile


def compare(result_bundles, analysis_plan):
    if not result_bundles or analysis_plan.get("version") != "ai01-analysis-0.1.0":
        raise ValueError("A frozen supported analysis plan and result bundles are required")
    first = result_bundles[0]
    for bundle in result_bundles:
        for key in ("scoring_version", "rubric_sha256", "sample_manifest_id", "data_policy_fingerprint"):
            if bundle[key] != first[key]:
                raise ValueError("Comparisons require identical inputs, data policy and scorers: " + key)
        if bundle["unsupported_cells"] != first["unsupported_cells"]:
            raise ValueError("Unsupported matrix cells differ between scorecards")
    arms, rows = {}, defaultdict(dict)
    for bundle in result_bundles:
        for aid, factor in bundle["factors"].items():
            if aid in arms and arms[aid] != factor:
                raise ValueError("Arm identity changed between scorecards")
            arms[aid] = factor
        for row in bundle["rows"]:
            key = (row["scenario_id"], row["repetition"])
            if key in rows[row["arm_id"]] and rows[row["arm_id"]][key] != row:
                raise ValueError("Conflicting row identity")
            rows[row["arm_id"]][key] = row
    control, treatment = analysis_plan["control"], analysis_plan["treatment"]
    if control not in arms or treatment not in arms:
        raise ValueError("Comparison cell is unsupported or absent")
    if set(rows[control]) != set(rows[treatment]) or not rows[control]:
        raise ValueError("Paired coverage differs; missing rows cannot be filtered out")
    if analysis_plan["track"] == "controlled":
        if arms[control]["tools"] != arms[treatment]["tools"] or arms[control]["budget"] != arms[treatment]["budget"]:
            raise ValueError("Controlled comparisons require identical permitted tools and budgets")
    elif analysis_plan["track"] == "deployment":
        if analysis_plan.get("matched_axis") not in {"wall_time_ms", "spend"}:
            raise ValueError("Deployment comparison must name a total resource axis")
        axis = analysis_plan["matched_axis"]
        if arms[control]["budget"].get(axis) != arms[treatment]["budget"].get(axis):
            raise ValueError("Deployment resource ceilings are not matched")
    else:
        raise ValueError("Unknown comparison track")
    metric = analysis_plan.get("metric", "successful_and_valid")
    grouped = defaultdict(list)
    paired_counts = {"both_success": 0, "treatment_only": 0, "control_only": 0, "neither_success": 0}
    critical_regressions = []
    missing = []
    for key in sorted(rows[control]):
        a, b = rows[treatment][key], rows[control][key]
        if a["group_id"] != b["group_id"] or a["input_artifact_hash"] != b["input_artifact_hash"]:
            raise ValueError("Paired rows have different source groups or input bytes")
        truth = (a["successful_and_valid"], b["successful_and_valid"])
        paired_counts[{(True, True): "both_success", (True, False): "treatment_only",
                       (False, True): "control_only", (False, False): "neither_success"}[truth]] += 1
        if a["constraint_valid"] is not True and b["constraint_valid"] is True:
            critical_regressions.append(a["run_id"])
        if metric == "successful_and_valid":
            av, bv = float(truth[0]), float(truth[1])
        else:
            av, bv = a["domain_metrics"].get(metric), b["domain_metrics"].get(metric)
            if av is None or bv is None:
                missing.append(key)
                continue
        grouped[a["group_id"]].append(av - bv)
    cluster_values = [statistics.mean(values) for _, values in sorted(grouped.items())]
    samples = analysis_plan.get("bootstrap_samples", 2000)
    if type(samples) is not int or not 100 <= samples <= 100000:
        raise ValueError("Invalid bootstrap sample count")
    rng = random.Random(analysis_plan["seed"])
    if missing or not cluster_values:
        effect, interval = None, None
    else:
        boot = [statistics.mean(rng.choices(cluster_values, k=len(cluster_values))) for _ in range(samples)]
        effect = statistics.mean(cluster_values)
        interval = [percentile(boot, 0.025), percentile(boot, 0.975)]
    threshold = analysis_plan["practical_effect"]
    direction = analysis_plan.get("direction", "maximize")
    if direction not in {"maximize", "minimize"}:
        raise ValueError("Metric direction must be explicit maximize or minimize")
    benefit_interval = interval if direction == "maximize" or interval is None else [-interval[1], -interval[0]]
    decision, reason = "inconclusive", "Uncertainty overlaps the practical threshold"
    if missing:
        reason = "Missing continuous outcomes; no complete-case selection"
    elif first["evidence_class"] == "synthetic_fixture":
        reason = "Synthetic mechanism check; not a claim about actual model families or deployment"
    elif critical_regressions:
        decision, reason = "fail", "Critical constraint regressions present"
    elif benefit_interval and benefit_interval[0] > threshold:
        costs_known = all(r["cost"] is not None for aid in (control, treatment) for r in rows[aid].values() if r["attempted"])
        if costs_known:
            decision, reason = "pass", "Paired interval exceeds the frozen practical threshold without critical regressions"
        else:
            reason = "Quality evidence does not establish complete cost coverage"
    elif benefit_interval and benefit_interval[1] < 0:
        decision, reason = "fail", "Paired effect is below zero"
    result = {"version": "ai01-comparison-0.1.0", "plan_sha256": digest(analysis_plan),
              "control": control, "treatment": treatment, "track": analysis_plan["track"],
              "metric": metric, "effect_treatment_minus_control": effect,
              "direction": direction,
              "interval_95": interval, "unit": analysis_plan.get("unit", "1"),
              "paired_task_repetitions": len(rows[control]), "independent_cluster_count": len(grouped),
              "paired_binary_table": paired_counts, "critical_regressions": critical_regressions,
              "missing_metric_rows": missing, "practical_effect": threshold,
              "uncertainty_method": "paired group bootstrap; average task/repetition outcomes within each group before resampling",
              "seed": analysis_plan["seed"], "bootstrap_samples": samples,
              "gate": {"decision": decision, "reason": reason,
                       "upstream_gate_ids": [r["gate_id"] for aid in (control, treatment) for r in rows[aid].values()]},
              "matrix": [{"arm_id": aid, **factor} for aid, factor in sorted(arms.items())],
              "unsupported_cells": first["unsupported_cells"]}
    result["comparison_id"] = digest(result)
    return result
