"""Author FND-01-compatible synthetic packs without importing producer internals."""

from collections import defaultdict
from copy import deepcopy
import hashlib
from pathlib import Path

from evaluation_lab.io import canonical, digest, write
from evaluation_lab.validation import STAGES, VERSION

STAMP = "2026-10-29T00:00:00Z"
LIMITATIONS = ["Synthetic evaluator fixtures, not empirical model performance or physical validation."]


def raw_hash(value):
    return hashlib.sha256(canonical(value) + b"\n").hexdigest()


def task(sid, family, predicate, inp, expected, *, split="fixture", group=None):
    return {"scenario_id": sid, "scenario_family": family, "validity_predicate": predicate,
            "split": split, "group_id": group or sid, "input": inp, "expected": expected,
            "input_artifact_hash": digest(inp), "expected_outcome_ref": {"scenario_id": sid, "sha256": digest(expected)}}


def factor(model="fixture-alpha", harness="single", budget="small"):
    return {"model": {"id": model, "family": model, "version": "fixture-revision-001"},
            "harness": {"id": harness, "version": "local-policy-001"},
            "tools": {"id": "local-read-only-lookup", "version": "fixture-001", "allowlist": ["lookup"]},
            "budget": {"id": budget, "version": "budget-001", "wall_time_ms": 25 if budget == "small" else 100, "spend": 0}}


def seal(manifest):
    manifest["data_policy_fingerprint"] = digest(manifest["data_policy"])
    manifest["rubric_sha256"] = digest(manifest["rubric"])
    sample = {"rows": [{"row_id": t["scenario_id"], "sha256": digest(t)} for t in manifest["tasks"]],
              "data_policy_fingerprint": manifest["data_policy_fingerprint"]}
    manifest["sample_manifest"] = {**sample, "sample_manifest_id": digest(sample)}
    return manifest


def manifest(tasks, factors=None, *, repetitions=1, prefix="hand", stage="fixture", root=None,
             revision="fixture-revision-001", unsupported=None, plan=None, limitations=None):
    factors = deepcopy(factors or {"fixture-alpha-single-small": factor()})
    limits = limitations or LIMITATIONS
    base = f"packs/{prefix}"
    files = {}
    def put(name, value):
        files[name] = value
        return {"artifact_id": prefix + "-" + Path(name).stem, "sha256": raw_hash(value),
                "hash_scope": "payload", "locator": name}
    payload_ref = put(base + "/tasks.json", tasks)
    artifact = {"schema_version": "0.1.0", "artifact_id": payload_ref["artifact_id"], "project_id": "AI-01",
                "artifact_type": "evaluation-task-pack", "producer_version": "0.1.0", "payload_path": payload_ref["locator"],
                "payload_sha256": payload_ref["sha256"], "payload_schema": "ai01-task-pack-0.1.0",
                "evidence_class": "synthetic_fixture", "units": {"probability": "1", "latency": "ms"},
                "provenance": {"source_refs": ["local-authored-synthetic-fixtures"], "created_at": STAMP,
                               "producer_revision": revision, "parent_artifact_ids": []}, "limitations": limits}
    artifact_ref = put(base + "/artifact.json", artifact)
    artifact_ref["hash_scope"] = "manifest"
    splits = defaultdict(list)
    for t in tasks:
        splits[t["split"]].append(t["scenario_id"])
    dataset = {"schema_version": "0.1.0", "dataset_id": prefix + "-dataset", "project_id": "AI-01",
               "payload": payload_ref, "source_url": "urn:ai01:local-fixture:001", "source_version": revision,
               "accessed_on": "2026-10-29", "evidence_class": "synthetic_fixture",
               "rights": {"status": "permission_confirmed", "basis": "Task-authored synthetic material for internal evaluation and replay; redistribution license unassigned.",
                          "allowed_uses": ["internal-evaluation", "replay"], "redistribution": "requires_review"},
               "sensitivity": "synthetic_only", "row_count": len(tasks),
               "splits": [{"name": name, "record_ids": ids} for name, ids in sorted(splits.items())],
               "split_policy": {"grouping_key": "group_id", "time_policy": "Whole generated groups kept within one split; no learned forecasts.",
                                "deduplication_policy": "Stable task identities, input hashes and group IDs.",
                                "holdout_access_policy": "Main group seeds disjoint from pilot; frozen before evaluation."},
               "parent_dataset_ids": [], "limitations": limits}
    dataset_ref = put(base + "/dataset.json", dataset)
    dataset_ref["hash_scope"] = "manifest"
    protocol = plan or {"version": "fixture-protocol-001", "purpose": "Known-answer conformance, no population inference"}
    protocol_ref = put(base + "/protocol.json", protocol)
    dependency_ref = put(base + "/dependencies.json", {"runtime": "evaluation-lab-0.1.0", "contracts": "research-contracts-0.1.0"})
    arms = []
    for aid, f in sorted(factors.items()):
        config = put(base + f"/configs/{aid}.json", f)
        small = f["budget"]["id"] == "small"
        arms.append({"arm_id": aid, "kind": "classical" if f["model"]["id"] == "no-model" else "mock",
                     "configuration_ref": config["locator"], "configuration_sha256": config["sha256"],
                     "budget": {"max_model_calls": 2 if small else 4, "max_tool_calls": 2 if small else 6,
                                "max_input_tokens": 1000, "max_output_tokens": 1000,
                                "max_wall_time_ms": f["budget"]["wall_time_ms"], "max_spend": {"amount": f["budget"]["spend"], "currency": "EUR"}}})
    experiment = {"schema_version": "0.1.0", "experiment_id": prefix + "-experiment", "project_id": "AI-01",
                  "study_stage": stage, "protocol_id": prefix + "-protocol", "protocol_sha256": protocol_ref["sha256"],
                  "code_revision": revision, "dependency_lock_sha256": dependency_ref["sha256"],
                  "input_artifacts": [payload_ref], "input_manifests": [artifact_ref, dataset_ref], "arms": arms,
                  "scenario_ids": [t["scenario_id"] for t in tasks], "seed_policy": "Frozen synthetic task and runtime seeds; all repetitions remain nested within group.",
                  "repetitions_per_scenario": repetitions, "independent_unit": "Group ID, not attempt or repeated task.",
                  "split_policy": "Whole pilot and main groups remain disjoint; no training step.",
                  "metrics": [{"metric_id": "successful-valid-completion", "definition": "Correct and independently valid final task outcome within all frozen resource limits.",
                               "unit": "1", "direction": "maximize", "denominator": "All scheduled tasks including unattempted tasks.",
                               "aggregation": "Scheduled task fraction; paired uncertainty resamples whole source groups."}],
                  "primary_metric_id": "successful-valid-completion", "failure_policy": "Keep every attempt; absent/partial tasks remain in the scheduled denominator; unknown measurements are null with reasons.",
                  "analysis_plan": "Paired group bootstrap, fixed seed and frozen practical threshold. Synthetic findings cannot promote a real model.",
                  "stopping_rule": "Execute the full frozen schedule once, retaining all failures.", "limitations": limits}
    put(base + "/experiment.json", experiment)
    schedule = [{"run_id": f"{t['scenario_id']}-{aid}-r{rep}", "scenario_id": t["scenario_id"],
                 "arm_id": aid, "repetition": rep} for t in tasks for aid in sorted(factors) for rep in range(repetitions)]
    result = seal({"schema_version": "0.1.0", "scoring_version": VERSION, "experiment": experiment,
                   "dataset": dataset, "tasks": tasks, "factors": factors,
                   "data_policy": {"currency": "EUR", "rights": "internal-synthetic-only", "demonstrations": [],
                                   "tuning": [], "retrieval_answers": [], "judge_exemplars": []},
                   "rubric": {"version": "ai01-rubric-0.1.0", "mode": "deterministic"},
                   "schedule": schedule, "unsupported_cells": unsupported or [],
                   "bindings": {"protocol": {"locator": protocol_ref["locator"], "sha256": protocol_ref["sha256"]},
                                "dependency_lock": {"locator": dependency_ref["locator"], "sha256": dependency_ref["sha256"]}}})
    if root is not None:
        for name, value in files.items():
            path = Path(root) / name
            if path.exists():
                if path.read_bytes() != canonical(value) + b"\n":
                    raise ValueError("immutable pack file changed: " + name)
            else:
                write(path, value)
    return result


def attempt(row, output=None, *, status="success", index=0, final=True, elapsed=2.0):
    return {"attempt_id": row["run_id"] + f"-a{index}", "run_id": row["run_id"], "attempt_index": index,
            "final": final, "status": status, "output": output, "elapsed_ms": elapsed,
            "latency_missing_reason": "Unobserved partial fixture" if elapsed is None else None,
            "model_calls": 1, "tool_calls": 0, "input_tokens": 10, "output_tokens": 10,
            "costs": [{"stage": stage, "amount": 0, "currency": "EUR", "price_timestamp": STAMP,
                       "kind": "synthetic", "missing_reason": None} for stage in sorted(STAGES)],
            "grades": [], "measurement_kind": "synthetic", "started_at": STAMP, "target_revision": "local-fixture-001"}


def events(attempts):
    counters, result = defaultdict(int), []
    for a in attempts:
        stages = ["observation_received"] + ([] if a["status"] == "unavailable_result" else ["validation", "completion"])
        for stage in stages:
            seq = counters[a["run_id"]]
            result.append({"schema_version": "0.1.0", "event_id": a["attempt_id"] + "-" + stage,
                           "run_id": a["run_id"], "request_id": a["attempt_id"], "sequence": seq,
                           "timestamp": STAMP, "stage": stage, "status": "ok" if a["status"] == "success" else "error",
                           "input_refs": [], "output_refs": [], "redaction": "synthetic_no_redaction_needed",
                           "message": "Observable synthetic fixture event; no hidden reasoning."})
            counters[a["run_id"]] += 1
    return result
