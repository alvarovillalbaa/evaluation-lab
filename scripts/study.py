"""Pilot, preregistered scripted estimation study and exact scorecard replay."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import math
from pathlib import Path
import statistics
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation_lab import compare, score, validate
from evaluation_lab.audit import export_audit
from evaluation_lab.io import digest, load, write
from evaluation_lab.reporting import export_scorecard
from examples.fixture_runtime import build_pack


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_freeze():
    freeze = load(ROOT / "protocols/freeze.json")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    for name, expected in freeze["files"].items():
        if sha(ROOT / name) != expected:
            raise ValueError("Frozen input changed: " + name)
        committed = subprocess.check_output(["git", "show", f"{revision}:{name}"], cwd=ROOT)
        if hashlib.sha256(committed).hexdigest() != expected:
            raise ValueError("Protocol and computational source must be committed before main outcomes")
    return revision


def pilot_planning(scorecard, plan):
    lookup = {(r["arm_id"], r["scenario_id"], r["repetition"]): r for r in scorecard["rows"]}
    clusters = defaultdict(list)
    for r in scorecard["rows"]:
        if r["arm_id"] == plan["treatment"]:
            c = lookup[(plan["control"], r["scenario_id"], r["repetition"])]
            clusters[r["group_id"]].append(int(r["successful_and_valid"]) - int(c["successful_and_valid"]))
    values = [statistics.mean(v) for v in clusters.values()]
    variance = statistics.variance(values)
    needed = math.ceil(((1.96 + 0.84) ** 2) * variance / plan["practical_effect"] ** 2)
    return {"pilot_groups": len(values), "pilot_group_difference_variance": variance,
            "approximate_groups_for_five_point_effect": needed,
            "formula": "((1.96+0.84)^2 * pilot variance) / practical_effect^2; descriptive planning approximation",
            "main_allocation": 40, "decision": "bounded estimation study, no superiority claim",
            "limitations": "Six pilot groups and scripted error mechanisms do not establish power for real models."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["pilot", "main", "replay"])
    args = parser.parse_args()
    protocol = load(ROOT / "protocols/study.json")
    if args.mode == "replay":
        bundle = load(ROOT / "packs/main/bundle.json.gz")
        old = load(ROOT / "reports/main/scorecard.json.gz")
        fresh = score(bundle)
        if fresh != old:
            raise ValueError("Machine scorecard replay differs")
        original = load(ROOT / "reports/main/comparison.json")
        if compare([fresh], protocol["primary_comparison"]) != original:
            raise ValueError("Comparison replay differs")
        print({"status": "PASS", "scheduled_rows": len(fresh["rows"]), "arms": len(fresh["arms"]),
               "independent_groups": protocol["main_group_count"]})
        return
    if (ROOT / f"reports/{args.mode}/scorecard.json.gz").exists():
        raise ValueError("Preserve original outcomes; create a new versioned study")
    revision = check_freeze() if args.mode == "main" else subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    seeds = protocol["pilot_seeds"] if args.mode == "pilot" else list(
        range(protocol["main_seed_start"], protocol["main_seed_start"] + protocol["main_group_count"]))
    started_at = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    bundle = build_pack(seeds, "pilot" if args.mode == "pilot" else "test", prefix=args.mode,
                        root=ROOT, revision=revision, plan=protocol)
    errors = validate(bundle["manifest"], root=ROOT)
    if errors:
        raise ValueError(errors)
    write(ROOT / f"packs/{args.mode}/bundle.json.gz", bundle)
    scorecard = score(bundle)
    export_scorecard(scorecard, ROOT / f"reports/{args.mode}")
    comparison = compare([scorecard], protocol["primary_comparison"])
    write(ROOT / f"reports/{args.mode}/comparison.json", comparison)
    deployment = {**protocol["primary_comparison"], "track": "deployment", "matched_axis": "wall_time_ms"}
    write(ROOT / f"reports/{args.mode}/deployment-comparison.json", compare([scorecard], deployment))
    blind, key = export_audit(bundle, scorecard)
    write(ROOT / f"reports/{args.mode}/blind-audit.json", blind)
    write(ROOT / f"reports/{args.mode}/audit-key.json", key)
    if args.mode == "pilot":
        write(ROOT / "reports/pilot/planning.json", pilot_planning(scorecard, protocol["primary_comparison"]))
    write(ROOT / f"reports/{args.mode}/execution.json", {
        "source_revision": revision, "protocol_sha256": sha(ROOT / "protocols/study.json"),
        "source_bundle_sha256": digest(bundle), "scorecard_sha256": digest(scorecard),
        "started_at": started_at, "finished_at": datetime.now(timezone.utc).isoformat(),
        "wall_seconds": time.perf_counter() - started, "python": sys.version,
        "python_executable": Path(sys.executable).name,
        "dependencies": {name: version(name) for name in ("jsonschema", "referencing", "jsonschema-specifications", "attrs", "rpds-py")},
        "provider_calls": 0, "provider_spend_eur": 0,
        "latency_cost_input_kind": "synthetic; evaluator wall time recorded separately"})
    print({"stage": args.mode, "scheduled": len(scorecard["rows"]),
           "attempt_records": len(bundle["attempts"]), "decision": comparison["gate"]["decision"],
           "reason": comparison["gate"]["reason"]})


if __name__ == "__main__":
    main()
