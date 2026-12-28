"""Frozen retrospective diagnostic; no new empirical or confirmatory sample."""

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))

from evaluation_lab import compare, score
from evaluation_lab.io import digest, load, write
from source_bound import PLAN_VERSION, compare_sources
from test_source_bound import fixture, registered


def check_freeze():
    frozen = load(HERE / "freeze.json")
    for name, expected in frozen["files"].items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError("Frozen diagnostic source/input differs: " + name)
    return digest(frozen)


def refusal(call):
    try:
        call()
    except ValueError as exc:
        return {"status": "refused", "reason": str(exc)}
    raise AssertionError("Counterexample was accepted")


def summarize(result):
    return {k: result[k] for k in ("paired_task_repetitions", "independent_cluster_count",
                                  "effect_treatment_minus_control", "interval_95", "gate")}


def diagnostic():
    freeze_hash = check_freeze()
    protocol = load(HERE / "protocol.json")
    results = {}
    for name, spec in protocol["replays"].items():
        source, card = load(ROOT / spec["source"]), load(ROOT / spec["scorecard"])
        result = compare_sources([card], {digest(source): source}, spec["plan"], root=ROOT)
        original = load(ROOT / spec["original_comparison"])
        expected_statistics = {k: v for k, v in original.items() if k not in {"version", "plan_sha256", "comparison_id", "gate"}}
        if result["statistics"] != expected_statistics:
            raise AssertionError("Existing statistical calculation changed: " + name)
        results[name] = result
    main_spec = protocol["replays"]["main"]
    main = load(ROOT / main_spec["scorecard"])
    source = load(ROOT / main_spec["source"])
    old_plan = load(ROOT / "protocols/study.json")["primary_comparison"]
    incomplete = deepcopy(main)
    incomplete["rows"] = [r for r in incomplete["rows"] if r["group_id"] != protocol["removed_group"]]
    deletion = {"removed_group": protocol["removed_group"], "original_rows": len(main["rows"]),
                "remaining_rows": len(incomplete["rows"]), "aggregates_left_unchanged": incomplete["arms"] == main["arms"],
                "legacy_complete": summarize(compare([main], old_plan)),
                "legacy_incomplete": summarize(compare([incomplete], old_plan)),
                "successor": refusal(lambda: compare_sources([incomplete], {digest(source): source}, main_spec["plan"]))}
    a, b = fixture(("a",), "measured"), fixture(("b",))
    cards = [score(a), score(b)]
    plan = registered([a, b])
    legacy_plan = {k: v for k, v in plan.items() if k != "expected_source_bundle_sha256"}
    legacy_plan["version"] = "ai01-analysis-0.1.0"
    mixed = {"fixture_truth": "Both sources and all attempts are authored synthetic fixtures; measured is a deliberately false label.",
             "source_hashes": sorted([digest(a), digest(b)]),
             "legacy_measured_first": compare(cards, legacy_plan)["gate"],
             "legacy_synthetic_first": compare(list(reversed(cards)), legacy_plan)["gate"],
             "successor_measured_first": refusal(lambda: compare_sources(cards, {digest(a): a, digest(b): b}, plan)),
             "successor_synthetic_first": refusal(lambda: compare_sources(list(reversed(cards)), {digest(a): a, digest(b): b}, plan))}
    relabelled = fixture(evidence="measured")
    label_result = compare_sources([score(relabelled)], {digest(relabelled): relabelled}, registered([relabelled]))
    return {"version": "ai01-source-diagnostic-1.0.0", "freeze_sha256": freeze_hash,
            "protocol_sha256": digest(protocol), "study_kind": "retrospective replay and constructed counterexamples",
            "replays": results, "joint_deletion": deletion, "mixed_evidence_order": mixed,
            "uniform_false_label": {"declared_evidence": label_result["evidence_class"],
                                    "declared_attempt_measurement_kinds": label_result["declared_attempt_measurement_kinds"],
                                    "conditional_numeric_gate": label_result["conditional_numeric_gate"],
                                    "promotion_gate": label_result["promotion_gate"]},
            "new_empirical_observations": 0, "new_independent_confirmatory_groups": 0,
            "physical_or_hosted_model_validation": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = diagnostic()
    path = HERE / "results/diagnostic.json"
    if args.check:
        if result != load(path):
            raise ValueError("First source-bound diagnostic changed")
    else:
        write(path, result)
    print(json.dumps({"status": "PASS", "mode": "replay" if args.check else "first diagnostic",
                      "replays": sorted(result["replays"]), "deleted_group_refused": True,
                      "mixed_classes_refused_in_both_orders": True, "empirical_observations": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
