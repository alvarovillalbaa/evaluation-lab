"""Shape guards for evaluator extensions; FND-01 retains its own schemas."""

TEXT = {"type": "string", "minLength": 1}
AXIS = {"type": "object", "properties": {"id": TEXT, "version": TEXT}}
MANIFEST_SHAPE = {
    "type": "object",
    "properties": {
        "tasks": {"type": "array", "items": {"type": "object", "properties": {
            **{k: TEXT for k in ("scenario_id", "scenario_family", "split", "group_id", "input_artifact_hash", "validity_predicate")},
            "input": {"type": "object"}, "expected": {"type": "object"}, "expected_outcome_ref": {"type": "object"}}}},
        "factors": {"type": "object", "minProperties": 1, "additionalProperties": {"type": "object", "properties": {
            "model": AXIS, "harness": AXIS, "tools": AXIS, "budget": AXIS}}},
        "data_policy": {"type": "object", "required": ["currency", "rights", "demonstrations", "tuning", "retrieval_answers", "judge_exemplars"],
                        "properties": {"currency": {"type": "string", "pattern": "^[A-Z]{3}$"}, "rights": TEXT,
                         **{k: {"type": "array", "items": {"type": "object"}} for k in ("demonstrations", "tuning", "retrieval_answers", "judge_exemplars")}}},
        "schedule": {"type": "array", "minItems": 1, "items": {"type": "object", "required": ["run_id", "scenario_id", "arm_id", "repetition"],
                     "properties": {"run_id": TEXT, "scenario_id": TEXT, "arm_id": TEXT, "repetition": {"type": "integer", "minimum": 0}}}},
        "rubric": {"type": "object", "properties": {"version": TEXT, "mode": {"enum": ["deterministic", "external"]}, "calibration_ref": TEXT}},
        "unsupported_cells": {"type": "array", "items": {"type": "object", "required": ["model", "harness", "budget", "reason"]}},
    },
}

ATTEMPT_SHAPE = {"type": "object", "required": ["run_id", "attempt_id", "attempt_index", "final", "status", "elapsed_ms", "costs", "grades"],
    "properties": {"run_id": TEXT, "attempt_id": TEXT, "attempt_index": {"type": "integer", "minimum": 0}, "final": {"type": "boolean"},
        "costs": {"type": "array", "items": {"type": "object"}},
        "grades": {"type": "array", "items": {"type": "object", "required": ["source", "grader_id", "rubric_version", "verdict", "evidence_refs", "adjudication"],
                   "properties": {"source": {"enum": ["human", "model"]}, "grader_id": TEXT, "rubric_version": TEXT,
                   "verdict": {"enum": ["pass", "fail", "uncertain"]}, "evidence_refs": {"type": "array", "items": TEXT},
                   "adjudication": {"enum": ["pending", "adjudicated", "disputed"]}}}}}}
