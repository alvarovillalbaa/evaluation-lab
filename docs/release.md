# Release-candidate evidence and remaining gate

AI-01 is the next dependency-ready part of the ZIP's recommended first slice.
FND-01 and EN-03 remain unchanged. This repository supplies an offline evaluator,
reference packs, a scripted runtime demonstration, imported domain traces,
uncertainty/reporting tools and annotation/audit support. It does not implement
FND-02 or any other portfolio spec.

| Source requirement | Evidence |
|---|---|
| R01, frozen/partial inputs | FND-01 experiment/dataset validation, scorer/rubric versions, sample/data seals and partial-trace fixtures |
| R02, every attempted task | Schedule/attempt joins, explicit failure partition, retry resources and absent scheduled tasks |
| R03, independent factors | Model/harness/tools/budget metadata, twelve executed and two unsupported cells |
| R04, deterministic/human/model grading | Independent task predicates; annotation source/rubric/evidence/adjudication; pending blinded audit; no human-graded claim |
| R05, exact machine replay | Main, pilot, known-answer and EN-03 scorecards replay byte-equivalent as canonical objects |
| R06, costs/latencies | Six cost stages, price timestamps/currency, synthetic/observed provenance, null missing values, coverage and separate budgets |
| R07, contamination | Cross-split input/group checks and all four leaked-context fixtures rejected |
| M1–M2 / G01–G02 | Thirteen manually specified known answers, offline CLI/API, every aggregate bound to row IDs and raw attempt hashes |
| M3 | Scripted runtime plus pinned external EN-03 import; pilot variance and 233-group planning estimate retained |
| M4 / G03–G05 | Frozen 2,880-task estimation matrix, forty independent groups, complete outcomes, inconclusive gate and explicit exclusions; blinded packet pending, no subjective/human claims |
| M5 | CLI, report template, reference packs and reproduction tools implemented; **fresh installation remains pending** |

The [verification receipt](verification.json) records conformance evidence:
3,595 scored rows, 3,905 attempts, 34 FND-01 envelopes,
forty main groups and 270 imported episodes. Tests cover thirteen hand-scored
answers, four leakage channels, corrupt seals, missing versions, duplicate and
foreign identities, resource caps, partial/missing measurements, grading states,
cluster counts and the corrected unattempted-group export.

The source study is described in [the research report](../reports/research.md).
The original frozen computational source and original outcomes are preserved;
the post-study export metadata correction changes no outcomes or statistics.
Current result envelopes are validated using each report directory as the file
root. Historical nonconformant metadata is explicitly labelled and retained.

Verification in a compatible pinned environment:

```sh
PYTHONPATH=src:../research-contracts/src python -m unittest discover -s tests/unit -v
PYTHONPATH=src:../research-contracts/src python scripts/verify.py
PYTHONPATH=src:../research-contracts/src python scripts/study.py replay
python scripts/verify_release.py --contracts-src ../research-contracts/src --receipt docs/clean-export.json
git diff --check main
```

The export check uses isolated Python with networking disabled and explicitly
declared existing FND-01 sources/dependencies. It is not proof of a fresh install.
The [clean-export receipt](clean-export.json) passed all fifteen tests, the CLI
and full scorecard/contract replay with networking disabled.
The same tool's --fresh-python option checks an independently created clean
installation without adding either project's source path. That step must wait
for Storage Guard to pass or an authorized clean remote environment.
The [fresh-install helper](reproduction.md) prepares a disposable wheel-based
installation only after that preflight succeeds. Its negative guard fixture
adds a sixteenth test and verifies that rejection prevents exports, downloads
and environment creation. The real installation remains unexecuted.
The [updated isolated-export receipt](clean-export-16-tests.json) passes all
sixteen tests and full replay. The [installation-gate receipt](install-gate.json)
records the real helper stopping at preflight before creating any environment.

The actual install-check invocation reported 17.9 GiB free against 30.1 GiB
required. The [third-turn blocker audit](blocker-audit.json) rechecked capacity
at 21.7 GiB: M5 remains blocked, with no managed remote executor tool exposed.
The installed dependency footprint was measured before estimating
the small disposable environment; no environment/dependency creation, large
worktree, app build or database was attempted after the failure. Source and
compressed synthetic evidence are bounded; no unrelated files, caches or
workspaces were deleted. Existing Python 3.12.14 dependencies were read-only:
jsonschema 4.24.0, referencing 0.30.2, jsonschema-specifications 2023.7.1,
attrs 23.1.0 and rpds-py 0.30.0. Interpreter/dependency versions are retained in
each execution receipt. Provider calls and spend were zero.

No CI/CD, infrastructure, dependency environment, production or automation
configuration has been changed. Repository publication is private; redistribution
licensing remains unassigned. Do not mark the release complete or merge the
candidate while the required fresh-installation gate remains unverified.
