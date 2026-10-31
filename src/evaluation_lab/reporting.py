"""Audit-linked scorecards and portable FND-01 result envelopes."""

import hashlib
from pathlib import Path

from .io import write


def export_scorecard(scorecard, directory):
    directory = Path(directory)
    write(directory / "scorecard.json.gz", scorecard)
    write(directory / "rows.json.gz", scorecard["rows"])
    row_sha = hashlib.sha256((directory / "rows.json.gz").read_bytes()).hexdigest()
    envelopes = []
    for aid, arm in scorecard["arms"].items():
        envelopes.append({"schema_version": "0.1.0", "result_id": "ai01-result-" + aid, "project_id": "AI-01",
            "experiment_id": scorecard["experiment_id"], "arm_id": aid, "metric_id": "successful-valid-completion",
            "evidence_class": scorecard["evidence_class"],
            "scheduled_count": arm["scheduled_count"], "attempted_count": arm["attempted_count"],
            "unattempted_count": arm["unattempted_count"], "unattempted_reasons": ([{"reason": "no_attempt_recorded", "count": arm["unattempted_count"]}] if arm["unattempted_count"] else []),
            "valid_count": arm["valid_count"], "failed_count": arm["failed_count"],
            "independent_unit_count": len({r["group_id"] for r in scorecard["rows"]
                                           if r["arm_id"] == aid and r["attempted"]}),
            "estimate": {"status": "reported", "value": arm["successful_valid_rate"], "unit": "1",
                         "method": "Successful-and-valid tasks divided by all scheduled tasks; nested repetitions retained."},
            "failures": [{"type": k, "count": v} for k, v in arm["status_counts"].items() if k not in {"success", "unattempted"}],
            "analysis_artifact": {"artifact_id": "ai01-auditable-rows", "hash_scope": "payload", "sha256": row_sha,
                                  "locator": "rows.json.gz"}, "limitations": scorecard["limitations"]})
    write(directory / "results.json", envelopes)
    lines = ["# Offline evaluation scorecard", "", "Primary denominator: every scheduled task, including absent results.", "",
             "| Arm | Successful and valid | Scheduled | Attempts | Availability | p95 ms | Cost coverage |", "|---|---:|---:|---:|---:|---:|---:|"]
    for aid, a in scorecard["arms"].items():
        lines.append(f"| {aid} | {a['successful_valid_rate']:.4f} | {a['scheduled_count']} | {a['attempt_records']} | {a['availability_rate']:.4f} | {a['latency_p95_ms']} | {a['cost_coverage']}/{a['attempted_count']} |")
    lines += ["", "Every aggregate lists its exact run IDs in scorecard.json.gz; rows retain attempt hashes and grading provenance.",
              "Unknown measurements remain null with a reason. Synthetic latency/cost data describe fixture inputs, not observed provider performance.",
              "", "Unsupported cells:", ""]
    lines += [f"- {c['model']} / {c['harness']} / {c['budget']}: {c['reason']}" for c in scorecard["unsupported_cells"]] or ["None declared."]
    lines += ["", "Limitations:", ""] + ["- " + x for x in scorecard["limitations"]]
    path = directory / "scorecard.md"
    if path.exists():
        raise ValueError("refusing to overwrite report")
    path.write_text("\n".join(lines) + "\n")
    return envelopes
