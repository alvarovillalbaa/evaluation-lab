# AI-01: auditable offline evaluation

This release implements the evaluation product: frozen input validation,
deterministic task scorers, complete failure/resource accounting, paired clustered
comparisons, annotation provenance and blinded audit export. Its quantitative
study is a **synthetic estimation check**, not an evaluation of hosted models.
The fresh-install release gate also passes: 17 tests, the CLI and all published
scorecards reproduce from installed wheels in a new isolated environment.

## Question and evidence boundary

The [source spec](../docs/specs/AI-01-evaluation-lab.md) asks which complete
decision system works on a stated task under a stated budget. The implementation
separates model, harness, tools and budget instead of attributing all variation
to model identity. The installed scorer is offline; it does not run providers,
tools or arbitrary predicate code. FND-01 owns evidence envelopes and each domain
producer owns its physical truth. EN-03 is imported through its immutable public
ledger, without importing producer modules or modifying its repository.

The first-release task families are numeric structured decisions, evidence-backed
answers and read-only tool contracts. Thirteen manually specified agent-authored
fixtures supply the known-answer key. Four are successful and valid out of
thirteen scheduled; twelve tasks were attempted, one was unattempted, and a
retained retry makes thirteen attempt records. The expected key predates scorer
execution. It is not independent human review or a human-graded performance claim.

## Frozen study

The scripted fixture runtime supplies two artificial model families, single-pass,
tool-loop and verified policies, and small/large budgets, plus a model-free
baseline at both budgets. The fixture-beta adapter lacks verification feedback;
both corresponding cells are declared unsupported. Twelve cells execute and
two remain visible as absent cells, rather than receiving invented zero scores.
Allowed input, tools, output contract and budget are held fixed in controlled
comparisons. A separate deployment diagnostic matches the total wall-time
ceiling. Usage, prices and latency in these producer traces are labelled
synthetic; actual evaluator wall time is recorded separately.

The pilot used six source groups and produced 432 scheduled tasks and 471
attempt records. The paired group-difference variance was 0.074074. The simple
5%/80% planning approximation for a five-percentage-point effect requested
233 groups. The bounded final allocation was forty groups, so this is an
estimation study with interval width and no superiority claim. No observed
effect was used to tune the final candidates or exclusions.

The [protocol](../protocols/study.json), generator, runtime, scorers, tests and
dependency lock were frozen at commit
`73c581851123c6aa0723ba96e99b011c272969ae` before main execution.
[freeze.json](../protocols/freeze.json) records exact computational input hashes;
the [source snapshot](../protocols/frozen-source.tar.gz) retains the original bytes.
Main groups 100..139 are disjoint from pilot groups 0..5. Each group contains
three related task families with two nested repetitions. Operations were
shuffled using seed 917 and every scheduled operation remains in the ledger.
Local Git ordering is not external preregistration.

## Results

The main schedule contains 2,880 tasks and 3,151 retained attempt records. Every
task remains in its arm's denominator, including unattempted and partial traces.
Failures preserve incorrect responses, invalid output, timeouts, refusals,
provider-error signals, budget exhaustion and unavailable results. These are
scripted fault mechanisms, not observed provider incidents. Stress families
cover tool timeout, malformed observations, stale evidence, context truncation
and irrelevant instructions.

| Selected cell | Successful and valid / scheduled | Rate |
|---|---:|---:|
| Fixture alpha, single, small | 149 / 240 | 0.620833 |
| Fixture alpha, verified, small | 162 / 240 | 0.675000 |
| Fixture alpha, single, large | 145 / 240 | 0.604167 |
| Fixture beta, single, large | 125 / 240 | 0.520833 |
| Fixture alpha, tool loop, large | 175 / 240 | 0.729167 |
| Fixture beta, tool loop, large | 186 / 240 | 0.775000 |

The registered verified-minus-single small-budget effect was +0.054167, with
95% paired source-group bootstrap interval [-0.033333, 0.137500]. The paired
task/repetition table was 109 both successful, 53 treatment-only, 40 control-only
and 38 neither. Its independent N is **40 groups**, not 240 repeated tasks or
the total attempt count. The interval crosses zero and does not clear the
five-point threshold. The official gate is inconclusive; synthetic mechanisms
cannot promote a real model even when a fixture contrast is positive.

The scripted ranking reverses between the selected large-budget single and
tool-loop cells. That confirms factor-aware reporting can expose a designed
interaction, not that actual model rankings reverse in deployment. Other
comparisons are exploratory and carry no multiplicity-adjusted winner claim.
For unequal group sizes the implemented comparison estimand is the equal-weight
mean of within-group differences, which need not equal an unweighted task-rate
difference. This study has equal group sizes.

The scorer validates governing data-policy fingerprints and ordered sample
seals. Deliberate leakage through demonstrations, tuning, retrieval answers and
judge exemplars is rejected, including renamed examples with matching input
hashes or source groups. This verifies supplied configuration, not unknown
pretraining exposure or unrecorded external data.

## External EN-03 import

The adapter imported 270 domain episodes from release
`da1ad4df12bcb0e9411cbfd34b3db4bdc881353e`. The source raw/canonical hashes,
adapter hash, per-arm record hashes and validator identity remain explicit.
The original MPC-minus-rule objective difference +2.508748 hypothetical EUR was
reproduced across thirty paired site groups. The domain result remains inconclusive.

Task success additionally requires no critical or noncritical unmet service,
so the imported rule has 25/30 successful-and-valid episodes and nominal vintage
MPC 21/30. Completing a physically balanced episode does not imply successful
supply during an outage. These are consumer interpretations of pinned domain
attestations, not fresh physical validation. Unknown domain compute/ingestion
costs remain null; zero provider spend is not treated as complete total cost.

## Audit, correction and reproducibility

Human/model grading supports rubric/version/evidence provenance and adjudication.
Unresolved or disputed judgments remain unavailable. The stratified blinded
audit packet and separate key are exported, with all annotations pending. There
are no human agreement rates or model-judge quality claims; subjective quality
and human audit studies remain excluded.

The full conformance check reproduced 3,595 scorecard rows from 3,905 retained
attempts across known-answer, pilot, main and imported packs, and validated 34
FND-01 result envelopes. Fifteen focused tests pass. A post-study check found
one export metadata bug: the known-answer result counted thirteen scheduled
source groups as FND-01 independent units despite only twelve attempted groups.
The exporter now reports twelve attempted groups while keeping thirteen tasks
in the rate denominator. The original nonconformant envelope and pre-correction
source/outcomes remain preserved. No task, score, interval or comparison was
changed or rerun; replay still matches every saved scorecard exactly.

The original computational source is retained by digest. The only post-study
library correction is the FND-01 reporting adapter; core scorers, data and
statistics match the frozen bytes. The added regression test checks this exact
unattempted-group boundary. Historical nonconformant results are explicitly
named and are not active released scorecards.

M5 requires reproduction from a fresh installed package. After the original
thirty-GiB preflight blocked it, the user explicitly authorized proceeding with
a smaller reserve for this task. The real preflight passed at a one-GiB reserve.
Both projects were built as wheels from committed sources and installed into a
new venv without system site packages. The five pinned public dependency wheels
were obtained via HTTPS and checked against PyPI SHA-256 metadata after pip's
index connection failed. Installation used --no-index; evaluation then ran with
networking disabled and reproduced every published scorecard and contract check.
The [receipt](../docs/fresh-install.json) records the tested revision, wheel
hashes, dependency sources and scoped authorization. The disposable environment
and source exports were removed after completion; the shared environment was
not changed. Clean export and fresh installation remain separate proof records.
No hosted model, actual provider price, operational reliability, empirical
population performance, training contamination guarantee or deployment is claimed.
