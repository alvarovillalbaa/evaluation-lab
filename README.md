# evaluation-lab

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** AI
<!-- project-family:end -->

AI-01 v0.1.0 is an offline CLI and library for scoring frozen decision traces.
It preserves every scheduled task, every attempt, explicit failure types,
unknown measurements and model/harness/tool/budget identities. Domain producers
retain ownership of physical truth; FND-01 owns interchange validation.

The opt-in [complete comparison successor](successors/source-bound-comparison-v1/README.md)
reconciles cards with registered original traces and separates conditional
numerical results from evidence credibility. The frozen 0.1 release is preserved.

Python 3.11+ and the pinned packages in requirements.lock are required. FND-01
is a separately released local package; no public registry availability is
assumed. In this workspace a compatible existing environment can use:

```sh
PYTHONPATH=src:../research-contracts/src python -m evaluation_lab validate fixtures/known-bundle.json.gz --root .
PYTHONPATH=src:../research-contracts/src python -m evaluation_lab score fixtures/known-bundle.json.gz --root . --out /tmp/ai01-scorecard
PYTHONPATH=src:../research-contracts/src python -m unittest discover -s tests/unit -v
```

Use a new output directory: commands never overwrite evidence. The CLI returns
0 for valid evaluation, 1 for manifest rejection and 2 for invalid input or
execution errors. Every file reference resolves inside an explicit --root;
no schema or payload is downloaded while evaluating.

The public API is `validate(manifest, root=None)`, `score(trace_bundle, rubric=None)`
and `compare(result_bundles, analysis_plan)`. Without root, validation checks
inline seals and metadata; with root, FND-01 also verifies referenced bytes and
protocol/dependency bindings. A different rubric cannot silently rescore an
existing frozen manifest. Changing inputs, row order or governing data policy
invalidates the ordered sample seal.

Supported deterministic tasks are bounded numeric decisions, answers citing
available supporting evidence, authorized tool-call contracts and pinned domain
attestations. Correctness and constraint validity are separate. The primary rate
is successful-and-valid outcomes over **all scheduled tasks**, including missing
results. Retries add attempts and resources, never independent tasks. Bootstrap
comparisons resample source groups after averaging nested tasks/repetitions.
Reports preserve exact row IDs, raw attempt hashes, grader provenance, resource
coverage, failure examples and unsupported cells.

`score` emits scorecard.json.gz, rows.json.gz, FND-01 results.json and a readable
scorecard.md. `compare SCORECARD... --plan PLAN --out RESULT` requires matched
inputs/scorers and a declared controlled/deployment resource contract. Unknown
costs remain null and cannot support a cost-complete promotion. Synthetic
mechanism checks always return an inconclusive real-model promotion decision.

`audit INPUT --root ROOT --out DIR` exports a randomized stratified blind packet
and a separate identity key. Human/model annotations preserve source, grader,
rubric, evidence and adjudication. External grading additionally requires a
frozen calibration reference and consistent adjudicated judgments; independent
domain validity remains a hard gate. Pending/disputed judgments remain visible.
No independent human audit or judge-calibration result is fabricated.

The [source spec](docs/specs/AI-01-evaluation-lab.md),
[frozen study plan](protocols/study.json), [contract reference](docs/contracts.md),
[research report](reports/research.md) and [release evidence](docs/release.md)
describe the exact scope and proof. The reference dataset includes manually
specified known answers and a bounded scripted matrix across three task
families, two fixture model families, three harness policies and two budgets.
Unsupported cells remain explicit. These are synthetic systems, not evaluated
hosted models. The EN-03 import exercises independently produced domain traces.
FND-02 and the other portfolio specs are optional future producers.

No hosted calls, provider spend, production integration, aircraft or grid
actuation is part of this release. No redistribution license is assigned.
The [fresh-install proof](docs/fresh-install.json) passes all 17 tests, the CLI
and full scorecard replay using installed wheels without network access.
The [reproduction procedure](docs/reproduction.md) records the task-scoped
storage exception authorized by the user; the default reserve remains 30 GiB.

[References](REFERENCES.md) · [Sources](SOURCES.md) · [Evidence limits](GAPS.md)
