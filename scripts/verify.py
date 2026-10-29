"""Verify frozen inputs, every published scorecard, external lineage and contracts."""

import hashlib
import tarfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research_contracts import validate as contract_validate, validate_bundle
from evaluation_lab import compare, score, validate
from evaluation_lab.audit import agreement
from evaluation_lab.io import digest, load, write
from examples.known_answers import build


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    freeze = load(ROOT / "protocols/freeze.json")
    frozen_archive = ROOT / "protocols/frozen-source.tar.gz"
    expected_archive = (ROOT / "protocols/frozen-source.sha256").read_text().split()[0]
    require(hashlib.sha256(frozen_archive.read_bytes()).hexdigest() == expected_archive, "Frozen archive changed")
    with tarfile.open(frozen_archive) as archive:
        for name, expected in freeze["files"].items():
            original = archive.extractfile(name).read()
            require(hashlib.sha256(original).hexdigest() == expected, "Original frozen source changed: " + name)
            if name != "src/evaluation_lab/reporting.py":
                require((ROOT / name).read_bytes() == original, "Computational source changed: " + name)
    snapshots = load(ROOT / "docs/source-checksums.json")
    for name, expected in snapshots["snapshots"].items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, "Source specification snapshot changed")
    total_rows, total_attempts, envelopes = 0, 0, 0
    for stage in ("hand", "pilot", "main", "en03-import"):
        input_path = ROOT / ("fixtures/known-bundle.json.gz" if stage == "hand" else f"packs/{stage}/bundle.json.gz")
        out = ROOT / ("reports/known" if stage == "hand" else f"reports/{stage}")
        bundle = load(input_path)
        errors = validate(bundle["manifest"], root=ROOT)
        require(not errors, f"Input contract {stage}: {errors}")
        actual, saved = score(bundle), load(out / "scorecard.json.gz")
        require(actual == saved, "Scorecard replay diverged: " + stage)
        require(saved["source_bundle_sha256"] == digest(bundle), "Wrong source trace hash")
        require(load(out / "rows.json.gz") == saved["rows"], "Row archive differs from scorecard")
        for aid, a in saved["arms"].items():
            rows = [r for r in saved["rows"] if r["arm_id"] == aid]
            require(a["row_ids"] == [r["run_id"] for r in rows], "Aggregate lost row identities")
            require(a["scheduled_count"] == a["attempted_count"] + a["unattempted_count"], "Scheduled denominator mismatch")
            require(a["attempted_count"] == a["valid_count"] + a["failed_count"], "Attempted denominator mismatch")
            require(a["valid_count"] == sum(r["successful_and_valid"] for r in rows), "Success count mismatch")
            require(a["attempt_records"] == sum(r["attempt_count"] for r in rows), "Retry accounting mismatch")
        for result in load(out / "results.json"):
            errors = contract_validate(result, "result", root=out)
            require(not errors, f"Result contract {stage}: {errors}")
            errors = validate_bundle({"experiment": bundle["manifest"]["experiment"], "result": result})
            require(not errors, f"Linked result contract {stage}: {errors}")
            envelopes += 1
        total_rows += len(saved["rows"])
        total_attempts += len(bundle["attempts"])
    b, key = build()
    known = score(b)
    indexed = {r["scenario_id"]: r for r in known["rows"]}
    for c in key["cases"]:
        require(indexed[c["id"]]["status"] == c["grade"]["status"], "Manual status key mismatch")
        require(indexed[c["id"]]["task_correct"] == c["grade"]["correct"], "Manual correctness key mismatch")
        require(indexed[c["id"]]["constraint_valid"] == c["grade"]["valid"], "Manual validity key mismatch")
    protocol = load(ROOT / "protocols/study.json")
    main = load(ROOT / "reports/main/scorecard.json.gz")
    comparison = compare([main], protocol["primary_comparison"])
    require(comparison == load(ROOT / "reports/main/comparison.json"), "Paired analysis replay differs")
    require(comparison["independent_cluster_count"] == 40, "Repetitions enlarged independent N")
    require(len(main["rows"]) == 2880 and len(main["unsupported_cells"]) == 2, "Matrix coverage changed")
    require(comparison["gate"]["decision"] == "inconclusive", "Synthetic checks cannot promote a real model")
    producer = load(ROOT / "fixtures/imported/en03-analysis.json.gz")
    provenance = load(ROOT / "fixtures/imported/provenance.json")
    require(digest(producer) == provenance["source_canonical_sha256"], "Imported producer hash differs")
    require(hashlib.sha256((ROOT / "adapters/import_en03.py").read_bytes()).hexdigest() == provenance["import_adapter_sha256"], "Import adapter differs")
    energy = load(ROOT / "reports/en03-import/scorecard.json.gz")
    plan = load(ROOT / "reports/en03-import/analysis-plan.json")
    energy_comparison = compare([energy], plan)
    require(energy_comparison == load(ROOT / "reports/en03-import/comparison.json"), "Imported comparison differs")
    original_effect = producer["analysis"]["primary"]["objective"]["mean_paired_difference_mpc_minus_rule"]
    require(energy_comparison["effect_treatment_minus_control"] == original_effect, "Domain effect was reinterpreted")
    require(energy["arms"]["rule"]["valid_count"] == 25 and energy["arms"]["mpc-vintage-96"]["valid_count"] == 21,
            "Completed episodes were mistaken for successful service")
    require(energy["arms"]["rule"]["complete_total_cost"] is None, "Unknown domain costs were changed to zero")
    blind = load(ROOT / "reports/main/blind-audit.json")
    key = load(ROOT / "reports/main/audit-key.json")
    require({r["blind_id"] for r in blind["rows"]} == set(key), "Blinded audit key mismatch")
    require(all(r["annotation_state"] == "pending" for r in blind["rows"]), "No human audit was performed")
    require(agreement([])["disagreement_rate"] is None, "No human agreement estimate may be invented")
    return {"status": "PASS", "scorecard_rows": total_rows, "retained_attempt_records": total_attempts,
            "result_envelopes": envelopes, "manual_known_answers": len(indexed),
            "main_rows": 2880, "main_independent_groups": 40, "unsupported_cells": 2,
            "imported_domain_episodes": len(energy["rows"]), "human_audit": "pending; no human-graded claim"}


if __name__ == "__main__":
    import argparse, json
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    result = verify()
    if args.receipt:
        write(args.receipt, result)
    print(json.dumps(result, sort_keys=True))
