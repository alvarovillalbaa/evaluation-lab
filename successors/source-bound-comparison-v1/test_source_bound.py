"""Meaningful complete-denominator, provenance and resource counterexamples."""

from copy import deepcopy
import unittest
from unittest.mock import patch

from evaluation_lab import score
from evaluation_lab.io import digest
from examples.pack_builder import attempt, events, factor, manifest, task
from source_bound import PLAN_VERSION, compare_sources


def fixture(arms=("a", "b"), evidence="synthetic_fixture"):
    tasks = [task(str(i), "structured", "structured_bounds", {"minimum": 0, "maximum": 4, "target": i},
                  {"action": i}, group="group-" + str(i // 2)) for i in range(4)]
    m = manifest(tasks, {aid: factor() for aid in arms}, prefix="source-bound-probe")
    m["dataset"]["evidence_class"] = evidence
    attempts = [attempt(r, {"action": int(r["scenario_id"]) if r["arm_id"] == "b" else 4}) for r in m["schedule"]]
    return {"manifest": m, "attempts": attempts, "trace_events": events(attempts)}


def registered(sources):
    return {"version": PLAN_VERSION, "control": "a", "treatment": "b", "track": "controlled",
            "metric": "successful_and_valid", "unit": "1", "direction": "maximize", "practical_effect": .05,
            "seed": 2, "bootstrap_samples": 100, "expected_source_bundle_sha256": sorted(digest(b) for b in sources)}


def evaluate(sources, cards=None, plan=None):
    return compare_sources(cards if cards is not None else [score(b) for b in sources],
                           {digest(b): b for b in sources}, plan if plan is not None else registered(sources))


class CompleteSourceComparison(unittest.TestCase):
    def test_honest_complete_and_repeatable(self):
        source = fixture()
        result = evaluate([source])
        self.assertEqual(result, evaluate([source]))
        self.assertEqual(result["statistics"]["effect_treatment_minus_control"], 1)
        self.assertEqual(result["statistics"]["paired_task_repetitions"], 4)
        self.assertEqual(result["statistics"]["independent_cluster_count"], 2)
        self.assertEqual(result["promotion_gate"]["decision"], "inconclusive")

    def test_joint_row_deletion_rejected(self):
        source = fixture()
        card = score(source)
        card["rows"] = [r for r in card["rows"] if r["group_id"] != "group-0"]
        with self.assertRaisesRegex(ValueError, "complete source replay"):
            evaluate([source], [card])

    def test_aggregate_label_and_numeric_type_tampering(self):
        source = fixture()
        for mutate in (lambda c: c["arms"]["a"].update(scheduled_count=1),
                       lambda c: c.update(evidence_class="measured"),
                       lambda c: c["rows"][0].update(successful_and_valid=0)):
            with self.subTest(mutation=mutate):
                card = score(source)
                mutate(card)
                with self.assertRaisesRegex(ValueError, "complete source replay"):
                    evaluate([source], [card])

    def test_original_trace_hash_and_source_set(self):
        source = fixture()
        plan = registered([source])
        changed = deepcopy(source)
        changed["attempts"][0]["elapsed_ms"] = 3
        with self.assertRaisesRegex(ValueError, "source hash"):
            compare_sources([score(source)], {digest(source): changed}, plan)
        with self.assertRaisesRegex(ValueError, "Source coverage"):
            compare_sources([score(source)], {}, plan)

    def test_duplicate_and_overlapping_sources(self):
        source = fixture()
        with self.assertRaisesRegex(ValueError, "Exactly one"):
            evaluate([source], [score(source), score(source)])
        duplicate_rows = deepcopy(source)
        duplicate_rows["extra_source_note"] = "same rows do not become another experiment"
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            evaluate([source, duplicate_rows])

    def test_mixed_evidence_rejects_both_orders(self):
        a, b = fixture(("a",), "measured"), fixture(("b",))
        for sources in ([a, b], [b, a]):
            with self.assertRaisesRegex(ValueError, "Evidence classes differ"):
                evaluate(sources)

    def test_measured_label_does_not_authenticate_synthetic_attempts(self):
        result = evaluate([fixture(evidence="measured")])
        self.assertEqual(result["conditional_numeric_gate"]["decision"], "pass")
        self.assertEqual(result["declared_attempt_measurement_kinds"], ["synthetic"])
        self.assertEqual(result["promotion_gate"]["decision"], "inconclusive")

    def test_controlled_actual_budget_mismatch_rejected(self):
        source = fixture()
        source["manifest"]["experiment"]["arms"][1]["budget"]["max_wall_time_ms"] = 100
        with self.assertRaisesRegex(ValueError, "executed resource"):
            evaluate([source])

    def test_deployment_actual_limits_and_currency(self):
        source = fixture()
        plan = registered([source])
        plan.update(track="deployment", matched_axis="wall_time_ms")
        self.assertEqual(evaluate([source], plan=plan)["statistics"]["track"], "deployment")
        for axis, mutation in (("wall_time_ms", lambda b: b.pop("max_wall_time_ms")),
                               ("wall_time_ms", lambda b: b.update(max_wall_time_ms=100)),
                               ("spend", lambda b: b["max_spend"].update(currency="USD"))):
            changed = deepcopy(source)
            mutation(changed["manifest"]["experiment"]["arms"][1]["budget"])
            p = registered([changed]); p.update(track="deployment", matched_axis=axis)
            with self.subTest(axis=axis), self.assertRaises(ValueError):
                evaluate([changed], plan=p)

    def test_plan_guards_and_binary_unit_direction(self):
        source = fixture()
        for field, value in (("control", "b"), ("unit", "kg"), ("direction", "minimize"),
                             ("practical_effect", -1), ("practical_effect", float("nan")),
                             ("practical_effect", 10 ** 1000), ("seed", True), ("bootstrap_samples", 2),
                             ("expected_source_bundle_sha256", []), ("unknown", 1)):
            p = registered([source]); p[field] = value
            with self.subTest(field=field), self.assertRaises((ValueError, OverflowError)):
                evaluate([source], plan=p)

    def test_missing_continuous_metric_retains_denominator(self):
        source = fixture()
        plan = registered([source]); plan.update(metric="absent", unit="J", direction="minimize")
        result = evaluate([source], plan=plan)
        self.assertEqual(len(result["statistics"]["missing_metric_rows"]), 4)
        self.assertIsNone(result["statistics"]["interval_95"])
        self.assertEqual(result["statistics"]["paired_task_repetitions"], 4)

    def test_separate_arm_sources_order_invariant(self):
        a, b = fixture(("a",)), fixture(("b",))
        self.assertEqual(evaluate([a, b]), evaluate([b, a]))

    def test_missing_attempts_and_retries_stay_in_schedule(self):
        source = fixture()
        source["attempts"].pop()
        first = source["attempts"][0]
        first.update(final=False, status="provider_error")
        retry = deepcopy(first)
        retry.update(attempt_id=first["run_id"] + "-a1", attempt_index=1, final=True, status="success")
        source["attempts"].insert(1, retry)
        source["trace_events"] = events(source["attempts"])
        result = evaluate([source])
        self.assertEqual(result["sources"][0]["scheduled_rows"], 8)
        self.assertEqual(result["sources"][0]["retained_rows"], 8)
        self.assertEqual(result["sources"][0]["attempts"], 8)
        self.assertEqual(result["statistics"]["paired_task_repetitions"], 4)
        self.assertEqual(result["statistics"]["independent_cluster_count"], 2)

    def test_continuous_outcome_types(self):
        for value in (True, "10", [], 10 ** 1000):
            source = fixture()
            for a in source["attempts"]:
                a["output"]["domain_metrics"] = {"energy": value}
            source["trace_events"] = events(source["attempts"])
            p = registered([source]); p.update(metric="energy", unit="J", direction="minimize")
            with self.subTest(value=type(value).__name__), self.assertRaises(ValueError):
                evaluate([source], plan=p)

    def test_spend_currency_cannot_be_relabelled(self):
        source = fixture()
        for arm in source["manifest"]["experiment"]["arms"]:
            arm["budget"]["max_spend"]["currency"] = "USD"
        with self.assertRaisesRegex(ValueError, "same currency"):
            evaluate([source])

    def test_factor_ceiling_cannot_disagree_with_both_executed_arms(self):
        source = fixture()
        for arm in source["manifest"]["experiment"]["arms"]:
            arm["budget"]["max_wall_time_ms"] = 100
        with self.assertRaisesRegex(ValueError, "Factor and executed"):
            evaluate([source])

    def test_changed_baseline_manifest_cannot_rebind_the_implementation(self):
        with patch("source_bound.BASELINE_SHA256", "0" * 64):
            with self.assertRaisesRegex(ValueError, "baseline manifest changed"):
                evaluate([fixture()])


if __name__ == "__main__":
    unittest.main()
