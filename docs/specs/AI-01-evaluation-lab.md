# AI-01 — Evaluation lab

**Proposed repository:** `evaluation-lab`  
**Status:** research specification; implementation and experiments have not been performed.  
**Source intent:** “Evaluation” in [eng-research](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae). The source supplies a topic and unlabeled scores, not a benchmark definition or evidence of performance.  
**Specification date:** 2026-10-28. All targets below are proposed protocol settings, subject to a recorded preregistration before confirmatory runs.

## 1. Purpose and independently useful result

Build an evaluation product that answers **which complete decision system works for a stated task, under a stated budget, and how reliable that conclusion is**. It must distinguish a model from the surrounding harness: prompts, retrieval, tools, planning, retries, verification, memory, and stopping rules.

The standalone deliverable is an offline-capable CLI and library that accepts standard experiment manifests and trace files, computes auditable metrics, and produces a comparison report with uncertainty and failure examples. A team can use it to test its own systems without running any other repository. It is useful as a benchmark toolkit, regression gate, or evaluation service; demand or willingness to pay is not established by this specification.

HELM supplies a precedent for evaluating multiple scenarios and multiple metrics under standardized conditions; it does not establish which metrics will be valid for this portfolio. The EleutherAI harness is an existing implementation reference for language-model evaluation, not a reason to rebuild all its task loaders. Integrate suitable existing loaders behind versioned adapters. [AI-S01](https://crfm.stanford.edu/2022/11/17/helm.html), [AI-S02](https://github.com/EleutherAI/lm-evaluation-harness).

## 2. Questions, hypotheses, and scope

**RQ1:** How much observed performance variation is attributable to the model, harness, budget, and their interactions? **H1:** At least one preregistered model ranking changes when the harness changes at an equal total budget. Rejecting H1 is a useful result.

**RQ2:** Do additional agent steps improve task success enough to justify their full cost and latency? **H2:** A constrained verification harness improves the successful-and-valid completion rate over single-pass execution on held-out tasks, within a predefined cost ceiling.

**RQ3:** Do benchmark conclusions transfer across task families and stress conditions? **H3:** A selected configuration retains its minimum acceptable quality on held-out scenarios and explicit fault injection; otherwise report the boundary rather than a universal winner.

The first release covers structured decisions, evidence-grounded answers, and tool-use tasks. Numeric energy or flight outcomes are scored by domain simulators or explicit validators. Conversational quality is a separate track with human audit. Training large foundation models, providing a universal intelligence score, and certifying operational aircraft or energy controls are outside scope.

## 3. Requirements and contracts

| ID | Requirement | Verifiable behavior |
|---|---|---|
| AI-01-R01 | Consume frozen manifests and completed or partial traces | Reject missing experiment version, data split, model identity, or scoring version; list missing fields |
| AI-01-R02 | Preserve every attempted task | Distinguish success, invalid output, timeout, refusal, provider error, budget exhaustion, and unavailable result |
| AI-01-R03 | Separate model, harness, tool, and budget factors | Report the actual crossed cells and explicit unsupported combinations |
| AI-01-R04 | Support deterministic and human/model grading | Retain grading source, rubric version, evidence, and adjudication state |
| AI-01-R05 | Compute reproducible aggregates | Re-scoring identical traces with identical scoring versions reproduces machine metrics exactly |
| AI-01-R06 | Expose cost and latency tradeoffs | Include retrieval, model, verifier, tool, retry, and ingestion costs where applicable |
| AI-01-R07 | Prevent split contamination in evaluation configuration | A test example cannot appear in demonstrations, tuning sets, retrieval answers, or judge exemplars |

Inputs conform to proposed FND-01 `experiment`, `dataset`, `result`, and `trace-event` schemas. Required scenario fields include `scenario_id`, `scenario_family`, `split`, `input_artifact_hash`, `expected_outcome_ref`, and a domain-specific validity predicate. A scorer outputs `metric_id`, `value`, `unit`, `direction`, denominator, exclusions, and uncertainty method. Units are explicit: latency in milliseconds, money with currency and price timestamp, energy in joules only when actually measured or modeled with provenance, and probabilities as fractions in [0,1]. Missing measurements remain null with a reason.

Proposed interfaces are `validate(manifest)`, `score(trace_bundle, rubric)`, and `compare(result_bundles, analysis_plan)`. These are contract requirements, not implemented APIs. Reports must link each aggregate to its included scenario IDs and raw outcomes. Private payloads can be redacted while retaining hashes and authorized audit references; a redacted report must state which claims an outside reader cannot reproduce.

## 4. Experimental design

Start with a small pilot to estimate variance, task difficulty, failure categories, and runtime cost. Pilot cases are excluded from the final test set. Freeze the task generator, splits, rubrics, primary endpoint, practical effect threshold, and cost ceiling before evaluating final candidates.

The initial proposed factorial design crosses two or more model families with three harnesses: single-pass answer, bounded tool loop, and tool loop with independent verification. Add a deterministic/domain solver as a separate task baseline where meaningful. Cross at least two resource budgets. A model that cannot support a needed tool interface is an unsupported cell, not a zero score in a supposedly equivalent experiment. Record any adapter limitations.

Use two comparison tracks. The **controlled track** holds tool access, retrieval corpus, observable input, and output contract constant to estimate model/harness effects. The **deployment track** compares complete systems at matched total monetary or latency budgets. Matching tokens alone is insufficient because tokenizers, tool use, and inference effort differ. Report both quality and resource consumption rather than burying the tradeoff in an arbitrary composite score.

Task families include evidence-backed engineering questions, constrained energy dispatch from EN-03, simulated coordination from AE-04, and diagnosis/inspection summaries from AE-07. Domain projects own their simulator truth and constraint definitions. The evaluation project owns scoring orchestration and statistics. A domain can publish a compact synthetic task pack so integration does not depend on its full implementation.

Randomize execution order within provider/time blocks; retain timestamps and system versions to detect service drift. Run repeated samples for stochastic configurations, using paired task identities across systems. Test tool timeout, malformed observations, stale evidence, context truncation, and injected irrelevant instructions. All tools in this stage operate in bounded test environments.

## 5. Metrics, inference, and evidence

The primary endpoint is the task-specific **successful-and-valid completion rate** across all scheduled tasks. Report task correctness and constraint compliance separately as well. Operational availability is also shown, so provider failures cannot disappear through exclusions. Secondary metrics include p50/p95 completion latency, total observed cost per attempt and per successful valid task, worst-group quality, and failure-severity distribution.

For paired binary outcomes, use a paired comparison and confidence interval; for continuous simulator outcomes, use paired differences at the independent scenario level. Cluster resampling by task family, source document, or scenario seed when observations share material. Repeated runs of one task are not independent new tasks. Publish the chosen resampling procedure and seed.

A planning default is a two-sided 5% significance level, 80% power, and a practical effect of five percentage points for a binary endpoint. These are proposed planning choices, not a promise that a convenient sample is adequately powered. Use pilot discordance/variance to choose sample size; if budget cannot support it, report an estimation study with interval width and no superiority claim. Freeze the primary comparison; adjust or label multiple secondary comparisons as exploratory.

For subjective scoring, audit a random stratified sample with blinded human reviewers and adjudicate disagreements. Judge-model position, verbosity, and self-favoring biases are documented concerns in the MT-Bench paper; test for them locally rather than importing its agreement rates. [AI-S08](https://arxiv.org/abs/2306.05685). Do not interpret agreement with a judge as proof of task truth.

## 6. Dependencies and reuse

The only portfolio-level mandatory dependency is the released FND-01 schema package or vendored schema version. FND-02 `decision-runtime` can produce traces, but evaluation must also work on third-party trace imports. AI-02 supplies optional factuality/calibration scorers; AI-03 supplies curated task manifests; AI-04 supplies oversight policies; AI-05 supplies memory scenarios. These are artifact or plugin integrations, not mandatory imports of all five projects.

EN-03 and AE-04 consume scorecards to select candidate controllers. AE-06 can use the same reporting conventions for simulator validation. Feedback to AI-03 is a versioned error/annotation export; no evaluation result automatically enters a training split. This preserves reuse without a circular runtime dependency.

## 7. Milestones, backlog, and acceptance gates

| Stage | Concrete backlog | Exit evidence |
|---|---|---|
| M1: benchmark definition | AI-01-T01 define task taxonomy and primary metrics; AI-01-T02 freeze trace/scorer contracts | A preregistration and ten hand-scored fixtures with known answers |
| M2: offline evaluator | AI-01-T03 implement validation; AI-01-T04 implement deterministic scorers and aggregation; AI-01-T05 implement audit export | Identical re-scoring output and explicit invalid/missing-data behavior |
| M3: comparison pilot | AI-01-T06 integrate one runtime and one imported third-party trace; AI-01-T07 run pilot and calculate final sample/budget | Feasibility report with unchanged or prospectively revised protocol |
| M4: confirmatory study | AI-01-T08 execute frozen matrix; AI-01-T09 run blinded audit and uncertainty analysis | Complete results, including failures and null outcomes |
| M5: standalone release | AI-01-T10 package CLI, report template, reference dataset, reproduction guide | A fresh environment reproduces the offline published scorecards |

**AI-01-G01:** All released results resolve to source manifests and trace hashes. **AI-01-G02:** Known-answer fixtures score correctly, and deliberate leakage fixtures are rejected. **AI-01-G03:** Reported comparisons have adequate coverage and declared exclusions; absent cells remain visible. **AI-01-G04:** Human-graded claims include audit evidence and disagreement rates. **AI-01-G05:** A complete reproducible negative or inconclusive result satisfies the research gate. A positive claim additionally requires its preregistered statistical and practical thresholds.

Proposed layout: `src/evaluation_lab/{schemas,scorers,statistics,reporting}/`, `adapters/`, `tasks/`, `protocols/`, `fixtures/`, `tests/`, `reports/`, and `docs/`. Large or restricted data stay outside Git with versioned manifests. No ranking is promoted to a deployment default without its domain owner's constraint checks.

## 8. Open decisions and limitations

Choose initial task domains, allowed data, candidate models, total budget, and the practical effect threshold before the pilot becomes confirmatory evidence. “Jev” in the source is unresolved; no vendor identity or capability is assumed. Hosted-model revisions may limit exact generation replay; distinguish trace replay from independent reruns. Public benchmark contamination cannot be ruled out merely by pinning files, so include fresh held-out scenarios and state remaining uncertainty. The source's unlabeled numbers do not determine priorities or acceptance thresholds.
