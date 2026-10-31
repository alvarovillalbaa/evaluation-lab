"""Blinded annotation exports and agreement diagnostics; no invented human judgments."""

from collections import Counter, defaultdict
import random

from .io import digest


def export_audit(bundle, scorecard, *, seed=29, per_family=4):
    tasks = {t["scenario_id"]: t for t in bundle["manifest"]["tasks"]}
    attempts = {a["attempt_id"]: a for a in bundle.get("attempts", [])}
    by_family = defaultdict(list)
    for row in scorecard["rows"]:
        if row["attempt_refs"]:
            by_family[row["scenario_family"]].append(row)
    rng = random.Random(seed)
    selected = []
    for family in sorted(by_family):
        selected.extend(rng.sample(by_family[family], min(per_family, len(by_family[family]))))
    rng.shuffle(selected)
    public, key = [], {}
    for index, row in enumerate(selected):
        token = digest({"seed": seed, "slot": index, "row": row["run_id"]})
        attempt = attempts[row["attempt_refs"][-1]["attempt_id"]]
        public.append({"blind_id": token, "scenario_family": row["scenario_family"],
                       "input": tasks[row["scenario_id"]]["input"], "output": attempt.get("output"),
                       "rubric": bundle["manifest"]["rubric"], "annotation_state": "pending"})
        key[token] = {"run_id": row["run_id"], "attempt_id": attempt["attempt_id"],
                      "source_bundle_sha256": scorecard["source_bundle_sha256"]}
    return {"schema_version": "0.1.0", "seed": seed, "rows": public,
            "limitations": ["Pending audit export; no human judgments or calibration are claimed."]}, key


def agreement(annotations):
    groups = defaultdict(list)
    pending = 0
    for annotation in annotations:
        if annotation.get("adjudication") != "adjudicated":
            pending += 1
        groups[annotation["blind_id"]].append(annotation)
    paired, disagreements, critical_false_negatives = 0, 0, 0
    by_source = Counter()
    for row in groups.values():
        verdicts = [a["verdict"] for a in row if a.get("source") in {"human", "model"}]
        by_source.update(a.get("source", "unknown") for a in row)
        if len(verdicts) >= 2:
            paired += 1
            disagreements += len(set(verdicts)) > 1
        critical_false_negatives += any(a.get("reference_critical_failure") is True and a["verdict"] == "pass" for a in row)
    return {"paired_audited_rows": paired, "disagreements": disagreements,
            "disagreement_rate": disagreements / paired if paired else None,
            "missing_reason": None if paired else "No independently paired judgments supplied",
            "pending_annotations": pending, "critical_false_negatives": critical_false_negatives,
            "by_source": dict(by_source), "authoritative": paired > 0 and pending == 0 and critical_false_negatives == 0}
