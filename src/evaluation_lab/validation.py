"""FND-01 interchange plus evaluator-specific identity, split and rubric checks."""

import math
from jsonschema import Draft202012Validator
from research_contracts import validate as contract_validate
from research_contracts import validate_bundle

from .io import digest
from .schemas import MANIFEST_SHAPE, ATTEMPT_SHAPE

VERSION = "ai01-scorer-0.1.0"
PREDICATES = {"structured_bounds", "evidence_support", "tool_contract", "domain_attestation"}
STAGES = {"ingestion", "retrieval", "model", "verifier", "tool", "retry"}
STATUSES = {"success", "invalid_output", "timeout", "refusal", "provider_error", "budget_exhaustion", "unavailable_result"}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate(manifest, *, root=None):
    """Return stable path-addressed errors; never infer missing versions or splits."""
    errors = []
    def fail(code, path, message):
        errors.append({"code": code, "path": path, "message": message})
    required = ["schema_version", "scoring_version", "experiment", "dataset", "tasks", "factors",
                "data_policy", "data_policy_fingerprint", "sample_manifest", "rubric", "rubric_sha256",
                "schedule", "unsupported_cells", "bindings"]
    if not isinstance(manifest, dict):
        return [{"code": "manifest.type", "path": "", "message": "Manifest must be an object"}]
    try:
        digest(manifest)
    except (TypeError, ValueError):
        return [{"code": "json.invalid", "path": "", "message": "JSON must contain finite, serializable values"}]
    for key in required:
        if key not in manifest:
            fail("manifest.missing", "/" + key, "Required field is missing")
    if errors:
        return errors
    for e in Draft202012Validator(MANIFEST_SHAPE).iter_errors(manifest):
        fail("manifest.shape", "/" + "/".join(map(str, e.absolute_path)), "Field does not match the evaluator's declared shape")
    if errors:
        return errors
    if manifest["schema_version"] != "0.1.0" or manifest["scoring_version"] != VERSION:
        fail("version.unsupported", "/scoring_version", "Unsupported envelope or scoring version")
    for kind in ("experiment", "dataset"):
        errors.extend({**e, "path": "/" + kind + e["path"]}
                      for e in contract_validate(manifest[kind], kind, root=root))
    if errors:
        return errors
    errors.extend(validate_bundle({"experiment": manifest["experiment"], "dataset": manifest["dataset"],
                                   "bindings": manifest["bindings"]}, root=root))
    if manifest["data_policy_fingerprint"] != digest(manifest["data_policy"]):
        fail("policy.digest", "/data_policy_fingerprint", "Data policy changed")
    rubric = manifest["rubric"]
    if not isinstance(rubric, dict) or rubric.get("version") != "ai01-rubric-0.1.0":
        fail("rubric.version", "/rubric", "A supported, versioned rubric is required")
    elif manifest["rubric_sha256"] != digest(rubric):
        fail("rubric.digest", "/rubric_sha256", "Rubric is not the frozen rubric")
    tasks = manifest["tasks"]
    if not isinstance(tasks, list) or not tasks:
        fail("tasks.empty", "/tasks", "At least one explicit task is required")
        return errors
    ids, hashes, groups, ordered = set(), {}, {}, []
    test_ids, test_hashes, test_groups = set(), set(), set()
    for index, task in enumerate(tasks):
        path = f"/tasks/{index}"
        fields = ["scenario_id", "scenario_family", "split", "group_id", "input", "expected",
                  "input_artifact_hash", "expected_outcome_ref", "validity_predicate"]
        if not isinstance(task, dict) or any(key not in task for key in fields):
            fail("task.missing", path, "Task needs identity, split, inputs, truth reference and validity predicate")
            continue
        sid = task["scenario_id"]
        if not isinstance(sid, str) or not sid or sid in ids:
            fail("task.duplicate", path + "/scenario_id", "Task identity must be unique and nonempty")
        ids.add(sid)
        if task["split"] not in {"fixture", "pilot", "test", "train", "validation"}:
            fail("split.invalid", path + "/split", "Unknown task split")
        if task["validity_predicate"] not in PREDICATES:
            fail("predicate.unsupported", path, "No arbitrary executable predicate is accepted")
        inp, expected, pred = task["input"], task["expected"], task["validity_predicate"]
        if pred == "structured_bounds" and (not all(number(inp.get(k)) for k in ("minimum", "maximum")) or not number(expected.get("action"))):
            fail("task.predicate_config", path, "Numeric predicate needs finite bounds and truth")
        if pred == "evidence_support" and (not isinstance(inp.get("as_of"), str) or not isinstance(inp.get("evidence"), list)
                or any(not isinstance(e, dict) or not isinstance(e.get("evidence_id"), str) or not isinstance(e.get("available_at"), str) for e in inp.get("evidence", []))):
            fail("task.predicate_config", path, "Evidence predicate needs timestamped evidence records")
        if pred == "tool_contract" and (not isinstance(inp.get("allowed_tools"), list) or not isinstance(expected.get("arguments"), dict)):
            fail("task.predicate_config", path, "Tool predicate needs an explicit allowlist and expected arguments")
        if pred == "domain_attestation" and (not isinstance(inp.get("validator_revision"), str) or not isinstance(inp.get("source_record_hashes"), dict)):
            fail("task.predicate_config", path, "Domain predicate needs pinned validator and per-arm source hashes")
        if task["input_artifact_hash"] != digest(task["input"]):
            fail("input.digest", path + "/input_artifact_hash", "Input content does not match its hash")
        if task["expected_outcome_ref"] != {"scenario_id": sid, "sha256": digest(task["expected"])}:
            fail("truth.digest", path + "/expected_outcome_ref", "Expected outcome reference does not resolve")
        h, group = task["input_artifact_hash"], task["group_id"]
        if (h in hashes and hashes[h] != task["split"]) or (group in groups and groups[group] != task["split"]):
            fail("split.contamination", path, "Shared input/source group crosses splits")
        hashes[h], groups[group] = task["split"], task["split"]
        if task["split"] == "test":
            test_ids.add(sid); test_hashes.add(h); test_groups.add(group)
        ordered.append({"row_id": sid, "sha256": digest(task)})
    sample = manifest["sample_manifest"]
    expected_sample = {"rows": ordered, "data_policy_fingerprint": manifest["data_policy_fingerprint"]}
    if sample != {**expected_sample, "sample_manifest_id": digest(expected_sample)}:
        fail("sample.digest", "/sample_manifest", "Ordered row manifest differs from its seal")
    policy = manifest["data_policy"]
    for context in ("demonstrations", "tuning", "retrieval_answers", "judge_exemplars"):
        for index, ref in enumerate(policy.get(context, [])):
            if (ref.get("scenario_id") in test_ids or ref.get("input_artifact_hash") in test_hashes
                    or ref.get("group_id") in test_groups):
                fail("split.leakage", f"/data_policy/{context}/{index}", "Held-out material entered an evaluation context")
    declared = {rid for split in manifest["dataset"]["splits"] for rid in split["record_ids"]}
    memberships = {rid: split["name"] for split in manifest["dataset"]["splits"] for rid in split["record_ids"]}
    if declared != ids or set(manifest["experiment"]["scenario_ids"]) != ids:
        fail("identity.dataset", "/tasks", "Dataset, experiment and task identities must agree")
    if any(memberships.get(t.get("scenario_id")) != t.get("split") for t in tasks):
        fail("split.membership", "/tasks", "Task splits must match the frozen dataset memberships")
    arm_ids = {a["arm_id"] for a in manifest["experiment"]["arms"]}
    if set(manifest["factors"]) != arm_ids:
        fail("factors.coverage", "/factors", "Every executed arm needs explicit factor metadata")
    for aid, factor in manifest["factors"].items():
        for axis in ("model", "harness", "tools", "budget"):
            if not isinstance(factor.get(axis), dict) or not factor[axis].get("id") or not factor[axis].get("version"):
                fail("factor.missing", "/factors/" + aid + "/" + axis, "Identity and exact version are required")
        if not factor.get("model", {}).get("family"):
            fail("model.identity", "/factors/" + aid + "/model", "Model family or explicit no-model baseline is required")
    seen, operations = set(), set()
    for index, row in enumerate(manifest["schedule"]):
        key = row.get("run_id")
        if (not key or key in seen or row.get("scenario_id") not in ids or row.get("arm_id") not in arm_ids
                or type(row.get("repetition")) is not int or row["repetition"] < 0):
            fail("schedule.invalid", f"/schedule/{index}", "Invalid or duplicated scheduled operation")
        seen.add(key)
        operation = (row.get("scenario_id"), row.get("arm_id"), row.get("repetition"))
        if operation in operations:
            fail("schedule.duplicate", f"/schedule/{index}", "Renaming a run cannot duplicate a scheduled task/repetition")
        operations.add(operation)
    expected_operations = {(sid, aid, rep) for sid in ids for aid in arm_ids
                           for rep in range(manifest["experiment"]["repetitions_per_scenario"])}
    if operations != expected_operations:
        fail("schedule.coverage", "/schedule", "Executed cells must retain every planned task/repetition")
    return errors


def validate_trace(bundle):
    manifest = bundle.get("manifest")
    errors = validate(manifest)
    if errors:
        return errors
    schedule = {r["run_id"]: r for r in manifest["schedule"]}
    if not isinstance(bundle.get("attempts"), list) or not isinstance(bundle.get("trace_events"), list):
        return [{"code": "trace.shape", "path": "", "message": "Explicit attempts and trace_events arrays are required"}]
    seen, indices, completed, attempt_runs = set(), {}, set(), {}
    for index, attempt in enumerate(bundle.get("attempts", [])):
        path = f"/attempts/{index}"
        shape_errors = list(Draft202012Validator(ATTEMPT_SHAPE).iter_errors(attempt))
        if shape_errors:
            errors.extend({"code": "attempt.shape", "path": path + "/" + "/".join(map(str, e.absolute_path)),
                           "message": "Attempt or annotation does not match the declared shape"} for e in shape_errors)
            continue
        run = attempt.get("run_id")
        identity = attempt.get("attempt_id")
        def fail(code, message):
            errors.append({"code": code, "path": path, "message": message})
        if run not in schedule or not identity or identity in seen:
            fail("attempt.identity", "Attempt is duplicated or outside the schedule")
            continue
        seen.add(identity)
        attempt_runs[identity] = run
        if attempt.get("attempt_index") != indices.get(run, 0) or run in completed:
            fail("attempt.order", "Attempts must be ordered and stop after a final attempt")
        indices[run] = indices.get(run, 0) + 1
        if attempt.get("final") is True:
            completed.add(run)
        if attempt.get("status") not in STATUSES or type(attempt.get("final")) is not bool:
            fail("attempt.status", "Explicit supported status and final flag are required")
        latency = attempt.get("elapsed_ms")
        if not ((number(latency) and latency >= 0) or (latency is None and attempt.get("latency_missing_reason"))):
            fail("measurement.latency", "Missing latency needs a reason; known latency is nonnegative ms")
        costs = attempt.get("costs", [])
        if {c.get("stage") for c in costs} != STAGES or len(costs) != len(STAGES):
            fail("measurement.stages", "All six cost stages must be explicit, including unknown/inapplicable")
        for cost in costs:
            value = cost.get("amount")
            if not ((number(value) and value >= 0) or (value is None and cost.get("missing_reason"))):
                fail("measurement.cost", "Unknown cost must stay null with a reason")
            if not cost.get("currency") or not cost.get("price_timestamp") or cost.get("kind") not in {"observed", "synthetic", "not_applicable"}:
                fail("measurement.provenance", "Cost needs currency, price timestamp and measurement kind")
        for count in ("model_calls", "tool_calls", "input_tokens", "output_tokens"):
            if type(attempt.get(count)) is not int or attempt[count] < 0:
                fail("measurement.usage", "Usage counts must be nonnegative integers")
    last_sequence, event_ids, stages = {}, set(), {}
    for index, event in enumerate(bundle.get("trace_events", [])):
        errors.extend({**e, "path": f"/trace_events/{index}" + e["path"]}
                      for e in contract_validate(event, "trace-event"))
        if not isinstance(event, dict):
            continue
        run = event.get("run_id")
        if (event.get("request_id") not in seen or run not in schedule or attempt_runs.get(event.get("request_id")) != run
                or event.get("sequence", -1) <= last_sequence.get(run, -1)):
            errors.append({"code": "trace.identity", "path": f"/trace_events/{index}", "message": "Trace identity/order is inconsistent"})
        last_sequence[run] = event.get("sequence", -1)
        eid = event.get("event_id")
        if eid in event_ids:
            errors.append({"code": "trace.duplicate", "path": f"/trace_events/{index}", "message": "Event identity repeats"})
        event_ids.add(eid)
        stages.setdefault(event.get("request_id"), []).append(event.get("stage"))
    for attempt in bundle.get("attempts", []):
        if not isinstance(attempt, dict) or attempt.get("attempt_id") not in seen:
            continue
        observed = stages.get(attempt["attempt_id"], [])
        if not observed or observed[0] != "observation_received":
            errors.append({"code": "trace.missing", "path": "/trace_events", "message": "Every attempt needs an initial observation event"})
        if attempt.get("status") != "unavailable_result" and (not observed or observed[-1] != "completion" or "validation" not in observed):
            errors.append({"code": "trace.incomplete", "path": "/trace_events", "message": "Completed attempts need validation and completion events"})
        if observed.count("observation_received") > 1 or "completion" in observed[:-1]:
            errors.append({"code": "trace.stage_order", "path": "/trace_events", "message": "An attempt cannot restart or continue after completion"})
    return errors
