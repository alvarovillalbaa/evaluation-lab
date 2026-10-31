"""T2 synthetic contracts, denominators, contamination and independent answer key."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from evaluation_lab import compare, score, validate
from evaluation_lab.audit import agreement, export_audit
from evaluation_lab.io import canonical, load, loads, local_file
from examples.known_answers import build
from examples.pack_builder import factor, seal


class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.bundle, self.key = build()

    def test_independent_hand_scored_answer_key(self):
        self.assertEqual(validate(self.bundle["manifest"]), [])
        result = score(self.bundle)
        rows = {r["scenario_id"]: r for r in result["rows"]}
        for case in self.key["cases"]:
            row = rows[case["id"]]
            self.assertEqual(row["task_correct"], case["grade"]["correct"], case["id"])
            self.assertEqual(row["constraint_valid"], case["grade"]["valid"], case["id"])
            self.assertEqual(row["status"], case["grade"]["status"], case["id"])
        arm = next(iter(result["arms"].values()))
        for key, expected in self.key["aggregate"].items():
            self.assertEqual(arm[key], expected, key)

    def test_exact_replay_and_retry_accounting(self):
        first = score(self.bundle)
        self.assertEqual(canonical(first), canonical(score(deepcopy(self.bundle))))
        retry = next(r for r in first["rows"] if r["scenario_id"] == "retry-good")
        self.assertEqual(retry["attempt_count"], 2)
        self.assertEqual(retry["elapsed_ms"], 4)
        self.assertEqual([a["status"] for a in retry["attempt_refs"]], ["provider_error", "success"])

    def test_missing_versions_splits_and_model_identity_are_explicit(self):
        for key in ("scoring_version", "data_policy", "experiment"):
            m = deepcopy(self.bundle["manifest"])
            del m[key]
            self.assertIn("/" + key, [e["path"] for e in validate(m)])
        m = deepcopy(self.bundle["manifest"])
        del m["tasks"][0]["split"]
        self.assertIn("task.missing", [e["code"] for e in validate(m)])
        m = deepcopy(self.bundle["manifest"])
        del next(iter(m["factors"].values()))["model"]
        self.assertIn("model.identity", [e["code"] for e in validate(m)])

    def test_governing_seals_and_truth_references(self):
        for mutation in ("input", "row-order", "truth", "rubric", "policy"):
            m = deepcopy(self.bundle["manifest"])
            if mutation == "input": m["tasks"][0]["input"]["target"] = 999
            if mutation == "row-order": m["tasks"].reverse()
            if mutation == "truth": m["tasks"][0]["expected"]["action"] = 999
            if mutation == "rubric": m["rubric"]["mode"] = "external"
            if mutation == "policy": m["data_policy"]["rights"] = "different"
            self.assertTrue(validate(m), mutation)

    def test_all_four_leakage_channels_reject_renamed_heldout_content(self):
        for context in ("demonstrations", "tuning", "retrieval_answers", "judge_exemplars"):
            m = deepcopy(self.bundle["manifest"])
            m["tasks"][0]["split"] = "test"
            m["data_policy"][context] = [{"scenario_id": "renamed-answer", "input_artifact_hash": m["tasks"][0]["input_artifact_hash"]}]
            seal(m)
            self.assertIn("split.leakage", [e["code"] for e in validate(m)], context)

    def test_unknown_measurements_remain_null(self):
        b = deepcopy(self.bundle)
        a = b["attempts"][0]
        a["elapsed_ms"], a["latency_missing_reason"] = None, "not recorded"
        a["costs"][0]["amount"], a["costs"][0]["missing_reason"] = None, "price unavailable"
        result = score(b)
        self.assertIsNone(result["rows"][0]["elapsed_ms"])
        self.assertIsNone(result["rows"][0]["cost"])
        self.assertIsNone(next(iter(result["arms"].values()))["complete_total_cost"])

    def test_false_success_cannot_expand_budget_or_tool_authority(self):
        b = deepcopy(self.bundle)
        b["attempts"][0]["model_calls"] = 99
        self.assertEqual(score(b)["rows"][0]["status"], "budget_exhaustion")
        b = deepcopy(self.bundle)
        a = next(a for a in b["attempts"] if a["output"] and "tool_calls" in a["output"])
        a["output"]["tool_calls"][0]["name"] = "unapproved-write"
        row = next(r for r in score(b)["rows"] if r["scenario_id"] == "tool-good")
        self.assertFalse(row["constraint_valid"])

    def test_trace_identity_and_attempt_order_reject_corruption(self):
        for kind in ("duplicate", "index", "event-sequence"):
            b = deepcopy(self.bundle)
            if kind == "duplicate": b["attempts"].append(deepcopy(b["attempts"][0]))
            if kind == "index": b["attempts"][0]["attempt_index"] = 2
            if kind == "event-sequence": b["trace_events"][1]["sequence"] = 0
            with self.assertRaises(ValueError): score(b)

    def test_trace_and_source_split_cannot_be_relabelled(self):
        b = deepcopy(self.bundle)
        b["trace_events"][0]["run_id"] = b["attempts"][1]["run_id"]
        with self.assertRaises(ValueError): score(b)
        m = deepcopy(self.bundle["manifest"])
        m["tasks"][0]["split"] = "test"
        seal(m)
        self.assertIn("split.membership", [e["code"] for e in validate(m)])

    def test_external_graders_require_provenance_calibration_and_adjudication(self):
        b = deepcopy(self.bundle)
        b["manifest"]["rubric"].update(mode="external", calibration_ref="frozen-calibration-001")
        seal(b["manifest"])
        self.assertEqual(score(b)["rows"][0]["status"], "unavailable_result")
        b["attempts"][0]["grades"] = [{"source": "model", "grader_id": "synthetic-judge-001", "rubric_version": "ai01-rubric-0.1.0",
            "verdict": "pass", "evidence_refs": ["fixture-answer-key"], "adjudication": "adjudicated", "calibration_ref": "frozen-calibration-001"}]
        self.assertTrue(score(b)["rows"][0]["successful_and_valid"])

    def test_blinded_audit_and_disagreement_accounting(self):
        public, key = export_audit(self.bundle, score(self.bundle))
        self.assertEqual(len(key), len(public["rows"]))
        self.assertNotIn("fixture-alpha", json.dumps(public))
        self.assertTrue(all(r["annotation_state"] == "pending" for r in public["rows"]))
        audit = agreement([{"blind_id": "blind-1", "source": "human", "verdict": "pass", "adjudication": "adjudicated"},
                           {"blind_id": "blind-1", "source": "model", "verdict": "fail", "adjudication": "pending"}])
        self.assertEqual(audit["disagreement_rate"], 1)
        self.assertFalse(audit["authoritative"])

    def test_strict_json_and_root_confinement(self):
        for value in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}'):
            with self.assertRaises(ValueError): loads(value)
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / "safe.json").write_text("{}")
            self.assertEqual(local_file(root, "safe.json"), (root / "safe.json").resolve())
            for path in ("../safe.json", "/etc/passwd", "https://example.com/data", "safe.json#fragment", "%2e%2e/file"):
                with self.assertRaises((ValueError, FileNotFoundError)): local_file(root, path)

    def test_malformed_containers_and_duplicate_schedules_fail_closed(self):
        for field in ("tasks", "factors", "schedule", "data_policy", "rubric"):
            m = deepcopy(self.bundle["manifest"])
            m[field] = "malformed"
            self.assertTrue(validate(m), field)
        m = deepcopy(self.bundle["manifest"])
        m["schedule"].append({**m["schedule"][0], "run_id": "renamed-duplicate"})
        self.assertIn("schedule.duplicate", [e["code"] for e in validate(m)])

    def test_paired_statistics_count_groups_not_repetitions(self):
        f = factor()
        bundle = {"scoring_version":"v1", "rubric_sha256":"rubric", "sample_manifest_id":"sample", "data_policy_fingerprint":"policy",
                  "evidence_class":"synthetic_fixture", "factors":{"a":f,"b":f}, "unsupported_cells":[], "rows":[]}
        for aid in ("a", "b"):
            for index in range(4):
                bundle["rows"].append({"arm_id":aid,"scenario_id":str(index),"repetition":0,"group_id":str(index//2),
                    "input_artifact_hash":str(index),"run_id":aid+str(index),"successful_and_valid":aid=="b" and index<2,
                    "constraint_valid":True,"attempted":True,"cost":0,"gate_id":aid+str(index),"domain_metrics":{}})
        plan={"version":"ai01-analysis-0.1.0","control":"a","treatment":"b","track":"controlled","practical_effect":0.05,"seed":2,"bootstrap_samples":500}
        result=compare([bundle],plan)
        self.assertEqual(result["independent_cluster_count"],2)
        self.assertEqual(result["effect_treatment_minus_control"],0.5)
        self.assertEqual(result,compare([bundle],plan))
        self.assertEqual(result["gate"]["decision"],"inconclusive")
        bundle["rows"].pop()
        with self.assertRaises(ValueError): compare([bundle],plan)


if __name__ == "__main__":
    unittest.main()
