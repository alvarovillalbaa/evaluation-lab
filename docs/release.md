# AI-01 release evidence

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
| M5 | Installed project/dependency wheels in a fresh isolated venv; all 17 tests, CLI and published scorecards reproduced with networking disabled; docs/fresh-install.json |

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
installation without adding either project's source path. The
[fresh-install receipt](fresh-install.json) now passes with 17 tests, the CLI,
3,595 scorecard rows, 3,905 retained attempts and all 34 FND-01 envelopes.
Both evaluation-lab and research-contracts imported from the fresh venv's
installed site packages, without inheriting either source tree or system packages.
The [fresh-install helper](reproduction.md) records the explicitly approved
reserve exception and verifies dependency hashes before offline installation.
Default reserve rejection and missing-authorization behavior both have tests.
The [updated isolated-export receipt](clean-export-16-tests.json) passes all
sixteen tests and full replay. The [installation-gate receipt](install-gate.json)
records the historical helper stopping at preflight before any environment.

The actual install-check invocation reported 17.9 GiB free against 30.1 GiB
required. The [third-turn blocker audit](blocker-audit.json) rechecked capacity
at 21.7 GiB. These are preserved pre-approval snapshots, resolved by the fresh
installation proof after the user approved a task-specific reserve exception.
The installed dependency footprint was measured before estimating
the small disposable environment; no environment or dependency installation
was attempted before that approval. Source and
compressed synthetic evidence are bounded; no unrelated files, caches or
workspaces were deleted. Existing Python 3.12.14 dependencies were read-only:
jsonschema 4.24.0, referencing 0.30.2, jsonschema-specifications 2023.7.1,
attrs 23.1.0 and rpds-py 0.30.0. Interpreter/dependency versions are retained in
each execution receipt. Provider calls and spend were zero.

The approved verification used a one-GiB reserve and left global Storage Guard
policy unchanged. Wheels were built in task-owned source exports; dependency
downloads and the venv used no shared cache. Pip's index DNS failure was resolved
by obtaining the pinned public wheels via HTTPS and checking official PyPI hashes.
Installation and replay used no network. Temporary exports, wheels and the venv
were removed; the original build/dependency environment and producer repositories
remain unchanged.

No CI/CD, infrastructure, production or automation configuration has been
changed. Repository publication is private; redistribution licensing remains
unassigned. Hosted-model, human-graded and physical validation claims remain
excluded. All selected AI-01 release gates are satisfied by the linked evidence;
the [release status](release-status.json) binds that conclusion to the M5 receipt.
