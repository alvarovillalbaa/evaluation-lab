"""Import an immutable third-party domain ledger, without producer internals."""

from collections import defaultdict
import hashlib
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation_lab import compare, score, validate
from evaluation_lab.io import digest, loads, write
from evaluation_lab.reporting import export_scorecard
from examples.pack_builder import attempt, events, factor, manifest, task

RELEASE = "da1ad4df12bcb0e9411cbfd34b3db4bdc881353e"


def import_ledger(source, *, source_revision):
    by_scenario = defaultdict(list)
    for row in source["runs"]:
        by_scenario[row["scenario_id"]].append(row)
    tasks = []
    for sid, rows in sorted(by_scenario.items()):
        tasks.append(task(sid, "energy-domain", "domain_attestation",
            {"validator_revision": source_revision, "source_record_hashes": {r["arm_id"]: r["record_sha256"] for r in rows},
             "site_id": sid, "source_analysis_revision": source["code_revision"]}, {}, split="test", group=sid))
    factors = {}
    for aid in sorted({r["arm_id"] for r in source["runs"]}):
        f = factor("no-model", aid, "source-2s-per-decision")
        f["model"]["version"] = source_revision
        f["budget"]["wall_time_ms"] = 192000
        f["tools"].update(id="no-tools", allowlist=[], information_scope="oracle" if aid == "oracle" else "causal")
        factors[aid] = f
    return tasks, factors


def main():
    source_repo = Path(sys.argv[1]).resolve()
    raw = subprocess.check_output(["git", "show", f"{RELEASE}:reports/main.json"], cwd=source_repo)
    source = loads(raw)
    write(ROOT / "fixtures/imported/en03-analysis.json.gz", source)
    write(ROOT / "fixtures/imported/provenance.json", {
        "producer": "EN-03", "source_revision": RELEASE, "source_path": "reports/main.json",
        "source_raw_sha256": hashlib.sha256(raw).hexdigest(), "source_canonical_sha256": digest(source),
        "import_adapter_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "mode": "Immutable external domain ledger import; no producer modules imported or modified",
        "limitations": ["Scores are domain attestations from a synthetic simulator release, not new physical validation."]})
    tasks, factors = import_ledger(source, source_revision=RELEASE)
    m = manifest(tasks, factors, prefix="en03-import", root=ROOT, revision="ai01-import-adapter-001",
                 plan={"version": "en03-import-001", "quality": "Physical validation plus no critical/noncritical unmet service"},
                 limitations=["Imported simulated outputs from synthetic EN-03 scenarios; domain producer owns validity and task truth."])
    rows = {(r["scenario_id"], r["arm_id"]): r for r in source["runs"]}
    attempts = []
    for scheduled in m["schedule"]:
        row = rows[(scheduled["scenario_id"], scheduled["arm_id"])]
        s = row["score"]
        output = None if s is None else {
            "domain_valid": s["abs_balance_kwh"] / max(s["gross_boundary_kwh"], 1e-12) < 0.001 and s["terminal_state_kwh"] >= 1,
            "task_success": s["unmet_critical_kwh"] + s["unmet_other_kwh"] < 1e-9,
            "validator_revision": RELEASE, "producer_arm_id": row["arm_id"], "source_record_sha256": row["record_sha256"],
            "domain_metrics": {"objective": s["objective"], "unmet_critical_kwh": s["unmet_critical_kwh"],
                               "unmet_other_kwh": s["unmet_other_kwh"]}}
        a = attempt(scheduled, output, status="success" if s else "provider_error", elapsed=sum(row["decision_ms"]))
        a.update(model_calls=0, tool_calls=0, input_tokens=0, output_tokens=0, measurement_kind="imported-domain-timing")
        for cost in a["costs"]:
            cost["kind"] = "not_applicable"
        a["costs"][0].update(amount=None, kind="observed", missing_reason="Domain compute/ingestion cost was not measured; zero provider spend is not total cost")
        attempts.append(a)
    bundle = {"manifest": m, "attempts": attempts, "trace_events": events(attempts),
              "import": {"producer": "EN-03", "version": "0.1.0", "source_sha256": digest(source)}}
    errors = validate(m, root=ROOT)
    # The imported contract's limitations remain in the on-disk source manifest;
    # exported scorecards add domain-specific interpretation below.
    if errors:
        raise ValueError(errors)
    write(ROOT / "packs/en03-import/bundle.json.gz", bundle)
    result = score(bundle)
    export_scorecard(result, ROOT / "reports/en03-import")
    plan = {"version": "ai01-analysis-0.1.0", "control": "rule", "treatment": "mpc-vintage-96", "track": "controlled",
            "metric": "objective", "direction": "minimize", "unit": "EUR", "practical_effect": 0,
            "bootstrap_samples": 2000, "seed": 731}
    comparison = compare([result], plan)
    write(ROOT / "reports/en03-import/analysis-plan.json", plan)
    write(ROOT / "reports/en03-import/comparison.json", comparison)
    print({"imported_episodes": len(result["rows"]), "paired_groups": comparison["independent_cluster_count"],
           "objective_difference_mpc_minus_rule": comparison["effect_treatment_minus_control"]})


if __name__ == "__main__":
    main()
