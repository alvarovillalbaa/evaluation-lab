"""Complete trace-to-scorecard reconciliation before paired comparisons."""

import argparse
from copy import deepcopy
import hashlib
import math
from pathlib import Path
import re

import evaluation_lab
import research_contracts
from evaluation_lab import compare, score, validate
from evaluation_lab.io import canonical, digest, load, write

VERSION = "ai01-source-comparison-1.0.0"
PLAN_VERSION = "ai01-source-analysis-1.0.0"
BASELINE_SHA256 = "3b0982ab0361877253e1aed214d8223d088a767f185660fc045781ad7e7c4ec6"
HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def finite(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def check_implementation():
    """Bind both imported local packages; do not silently use an installed fork."""
    roots = {"evaluation_lab": Path(evaluation_lab.__file__).resolve().parent,
             "research_contracts": Path(research_contracts.__file__).resolve().parent}
    require(hashlib.sha256((HERE / "baseline.json").read_bytes()).hexdigest() == BASELINE_SHA256,
            "Pinned scorer/contracts baseline manifest changed")
    expected = load(HERE / "baseline.json")
    actual = {}
    for package, root in roots.items():
        for path in sorted(root.rglob("*")):
            if path.is_file() and path.suffix in {".py", ".json"}:
                actual[package + "/" + path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    require(actual == expected["package_files"], "Imported scorer/contracts differ from the pinned comparison implementation")
    return {"baseline_sha256": digest(expected),
            "successor_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def check_plan(plan):
    require(isinstance(plan, dict), "A registered analysis plan is required")
    canonical(plan)
    fields = {"version", "control", "treatment", "track", "metric", "unit", "direction",
              "practical_effect", "seed", "bootstrap_samples", "expected_source_bundle_sha256"}
    require(set(plan) in (fields, fields | {"matched_axis"}), "Plan fields must be explicit and supported")
    require(plan["version"] == PLAN_VERSION, "Unsupported source analysis version")
    require(all(isinstance(plan[k], str) and plan[k] for k in ("control", "treatment", "metric", "unit")), "Nonempty arm, metric and unit identities required")
    require(plan["control"] != plan["treatment"], "Control and treatment must be different arms")
    require(plan["direction"] in {"maximize", "minimize"}, "Metric direction must be explicit")
    require(finite(plan["practical_effect"]) and plan["practical_effect"] >= 0, "Practical effect must be finite and nonnegative")
    require(type(plan["seed"]) is int, "Bootstrap seed must be an integer")
    require(type(plan["bootstrap_samples"]) is int and 100 <= plan["bootstrap_samples"] <= 100000, "Invalid bootstrap sample count")
    require(plan["track"] in {"controlled", "deployment"}, "Unsupported comparison track")
    if plan["track"] == "deployment":
        require(plan.get("matched_axis") in {"wall_time_ms", "spend"}, "Deployment requires an explicit resource axis")
    else:
        require("matched_axis" not in plan, "Controlled comparisons have no deployment axis")
    if plan["metric"] == "successful_and_valid":
        require(plan["unit"] == "1" and plan["direction"] == "maximize", "Successful-valid outcomes have unit 1 and maximize direction")
    refs = plan["expected_source_bundle_sha256"]
    require(isinstance(refs, list) and refs and all(isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h) for h in refs), "Register every original source trace hash")
    require(refs == sorted(set(refs)), "Registered source hashes must be unique and sorted")


def compare_sources(scorecards, sources, plan, *, root=None):
    """Recompute every complete card from the exact registered original trace.

    sources maps canonical SHA-256 to trace bundle. A caller-supplied plan hash
    is an identity seal, not proof of preregistration or measurement truth.
    root optionally enables the unchanged FND-01 0.1 referenced-byte checks.
    """
    binding = check_implementation()
    check_plan(plan)
    expected = set(plan["expected_source_bundle_sha256"])
    require(isinstance(sources, dict) and set(sources) == expected, "Source coverage differs from the registered plan")
    require(isinstance(scorecards, list) and len(scorecards) == len(expected), "Exactly one complete scorecard per registered source is required")
    cards, source_rows, caps, occupied, classes, kinds = {}, [], {}, set(), set(), set()
    for supplied in scorecards:
        require(isinstance(supplied, dict), "Scorecards must be objects")
        h = supplied.get("source_bundle_sha256")
        require(h in expected and h not in cards, "Missing, unregistered or duplicate scorecard source identity")
        source = sources[h]
        require(digest(source) == h, "Original trace bytes do not match the registered source hash")
        require(isinstance(source, dict) and isinstance(source.get("manifest"), dict), "Trace manifest required")
        if root is not None:
            errors = validate(source["manifest"], root=root)
            require(not errors, "Referenced source validation failed: " + str(errors[:3]))
        regenerated = score(source)
        require(canonical(regenerated) == canonical(supplied), "Scorecard differs from complete source replay (rows, aggregates, metadata or measurements)")
        cards[h] = regenerated
        classes.add(regenerated["evidence_class"])
        for attempt in source["attempts"]:
            kinds.add(attempt.get("measurement_kind", "undeclared"))
        for arm in source["manifest"]["experiment"]["arms"]:
            aid, budget = arm["arm_id"], arm["budget"]
            require(budget["max_spend"]["currency"] == source["manifest"]["data_policy"]["currency"],
                    "Executed spend ceiling and measured costs must use the same currency")
            factor_budget = source["manifest"]["factors"][aid]["budget"]
            require(factor_budget.get("wall_time_ms") == budget["max_wall_time_ms"]
                    and factor_budget.get("spend") == budget["max_spend"]["amount"],
                    "Factor and executed resource ceilings differ or are missing")
            require(aid not in caps or canonical(caps[aid]) == canonical(budget), "Executed arm resource limits changed between sources")
            caps[aid] = budget
        for row in regenerated["rows"]:
            identity = (row["arm_id"], row["scenario_id"], row["repetition"])
            require(identity not in occupied, "Overlapping task/arm/repetition across source scorecards")
            occupied.add(identity)
            if plan["metric"] != "successful_and_valid":
                metrics = row["domain_metrics"]
                require(isinstance(metrics, dict), "Continuous domain outcomes must be an object")
                value = metrics.get(plan["metric"])
                require(value is None or finite(value), "Continuous outcomes must be finite numbers or explicit missing values")
        source_rows.append({"source_bundle_sha256": h, "scorecard_sha256": digest(regenerated),
                            "scheduled_rows": len(source["manifest"]["schedule"]),
                            "retained_rows": len(regenerated["rows"]), "attempts": len(source["attempts"])})
    require(len(classes) == 1, "Evidence classes differ between complete source scorecards")
    control, treatment = plan["control"], plan["treatment"]
    require(control in caps and treatment in caps, "Registered comparison arm is absent")
    if plan["track"] == "controlled":
        require(canonical(caps[control]) == canonical(caps[treatment]), "Controlled comparisons require identical executed resource limits")
    else:
        axis = plan["matched_axis"]
        values = []
        for aid in (control, treatment):
            budget = caps[aid]
            if axis == "wall_time_ms":
                value = budget.get("max_wall_time_ms")
                require(finite(value) and value > 0, "Deployment wall-time limit must be known and positive")
                values.append(value)
            else:
                spend = budget.get("max_spend", {})
                require(isinstance(spend, dict) and finite(spend.get("amount")) and spend["amount"] >= 0
                        and isinstance(spend.get("currency"), str) and re.fullmatch(r"[A-Z]{3}", spend["currency"]), "Deployment spend limit needs a finite amount and currency")
                values.append((spend["amount"], spend["currency"]))
        require(values[0] == values[1], "Executed deployment resource ceilings/currencies differ")
    old_plan = {k: v for k, v in plan.items() if k != "expected_source_bundle_sha256"}
    old_plan["version"] = "ai01-analysis-0.1.0"
    # The frozen comparator also checks factor tools/budgets, paired coverage,
    # source groups and inputs. All cards now share one evidence class.
    old = compare([cards[h] for h in sorted(cards)], old_plan)
    statistics = deepcopy({k: v for k, v in old.items() if k not in {"version", "plan_sha256", "comparison_id", "gate"}})
    result = {"version": VERSION, "plan_sha256": digest(plan), "implementation": binding,
              "sources": sorted(source_rows, key=lambda r: r["source_bundle_sha256"]),
              "evidence_class": next(iter(classes)), "declared_attempt_measurement_kinds": sorted(kinds),
              "executed_resource_limits": {aid: deepcopy(caps[aid]) for aid in sorted(caps)},
              "reference_validation": "FND-01 0.1 explicit-root checks" if root is not None else "inline trace and metadata only",
              "statistics": statistics, "conditional_numeric_gate": deepcopy(old["gate"]),
              "promotion_gate": {"decision": "inconclusive", "reason": "Trace reconciliation does not authenticate evidence class, measurements, independent grading or population validity"},
              "limitations": ["Complete means every row of every source registered in this supplied plan; omitted studies or altered plans are not discovered.",
                              "Plan/source hashes do not establish prospective registration, experimental independence, rights or physical truth.",
                              "Continuous metric units/direction are plan assertions; the 0.1 scorer has no per-domain-metric unit binding.",
                              "Optional FND-01 0.1 byte checks do not establish recursive manifest closure or inline-to-payload semantic equivalence.",
                              "The frozen paired group bootstrap and practical threshold are unchanged; their statistical adequacy remains study-specific."]}
    result["comparison_id"] = digest(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, nargs="+", required=True)
    parser.add_argument("--scorecard", type=Path, nargs="+", required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sources = {}
    for path in args.source:
        source = load(path)
        h = digest(source)
        require(h not in sources, "Duplicate CLI source")
        sources[h] = source
    result = compare_sources([load(p) for p in args.scorecard], sources, load(args.plan), root=args.root)
    write(args.out, result)
    print(result["comparison_id"])


if __name__ == "__main__":
    main()
