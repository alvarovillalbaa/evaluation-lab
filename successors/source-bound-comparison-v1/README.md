# Complete source-bound comparisons v1.0.0

This opt-in successor reconciles each complete scorecard with its registered
original trace before paired inference. It leaves the 0.1.0 package, inputs,
frozen computational source and reported outcomes unchanged. The historical
`compare` API remains available with its original acceptance boundary.

The original comparator checks matching rows between arms, but cannot discover
rows deleted from both arms. A caller can also provide mixed evidence classes;
the first card then controls the promotion decision. The retrospective
[protocol](protocol.json) and [diagnostic](results/diagnostic.json) preserve both
counterexamples and exact replay of the original main, deployment and EN-03
comparisons. This is a corrective analysis capability, not a new experimental
confirmation or an improved treatment effect.

`source_bound.compare_sources(scorecards, sources, plan, root=None)` requires
one full card and original trace per hash explicitly registered in the new
`ai01-source-analysis-1.0.0` plan. `sources` maps canonical trace SHA-256 to the
trace object. The function checks the pinned original scorer/contracts,
recomputes every card and requires exact canonical equality, including rows,
aggregates, evidence labels and measurements. It rejects missing/extra sources,
overlapping task/arm/repetition identities, mixed evidence classes, nonfinite
or nonnumeric continuous outcomes, mismatched executed resource limits and
incompatible spend currencies. Missing attempts and continuous outcomes remain
in the scheduled denominator; nested repetitions do not increase cluster N.
Factor wall-time/spend ceilings must be present and match the executed limits;
the report also retains all executed resource ceilings explicitly.

The plan must explicitly name control, treatment, track, metric, unit,
direction, nonnegative practical threshold, seed, bootstrap sample count and
sorted unique `expected_source_bundle_sha256`. Deployment additionally names
`matched_axis` (`wall_time_ms` or `spend`); controlled comparisons omit it.
The original group bootstrap and numerical gate are retained as
`conditional_numeric_gate`. `promotion_gate` remains inconclusive because
trace agreement does not authenticate measurements, independent grading or
population validity. A declared `measured` label cannot supply those facts.

From this repository, using an existing compatible environment:

```sh
PYTHONPATH=src:../research-contracts/src:.:successors/source-bound-comparison-v1 python -m unittest discover -s successors/source-bound-comparison-v1 -v
PYTHONPATH=src:../research-contracts/src python successors/source-bound-comparison-v1/study.py --check
PYTHONPATH=src:../research-contracts/src python successors/source-bound-comparison-v1/source_bound.py --source packs/main/bundle.json.gz --scorecard reports/main/scorecard.json.gz --plan PLAN.json --root . --out NEW-RESULT.json
```

`PLAN.json` is the plan object under `replays.main.plan` in the registered
protocol, saved to a new caller-selected file. CLI output refuses overwrites.
Without root, only inline trace/metadata are checked. With root, the frozen
FND-01 0.1 validator additionally checks declared referenced bytes; it does not
prove recursive closure or inline-to-payload semantic equivalence. It writes
no source files and performs no network operations.

Completeness is relative to the supplied registered sources and schedule.
Hashes do not discover omitted studies, authenticate registration timing,
establish source-group independence, validate rights or establish physical
truth. Continuous metric units/directions remain explicit plan assertions:
the 0.1 scorer has no per-domain-metric unit binding. The retrospective
protocol reuses already inspected historical outcomes. New empirical and
independent confirmatory observation counts are both zero.

Migration is explicit: provide original complete traces and a new versioned
plan rather than passing filtered scorecards directly. No consumer API,
dependency or wire schema is automatically migrated. After first diagnostics,
changes to this protocol or computational source require a successor version
and preservation of the first source/result bindings.
