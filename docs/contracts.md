# Input, scoring and comparison contract

The FND-01 experiment/dataset/result/trace-event envelopes remain source of truth
for portable interchange. This project adds a versioned manifest around them:
scoring version, explicit factor metadata, task records, governing data policy,
ordered sample seal, frozen rubric and complete task/repetition schedule.

Every task has a stable scenario ID, family, split, source-group ID, input hash,
expected-outcome reference and declared validity predicate. The sample seal hashes
the exact ordered task records with the data-policy fingerprint. Moving, adding,
deleting or relabelling a row changes the seal. Dataset memberships must equal
the task declarations. Source groups and duplicate input hashes cannot cross
splits. Held-out IDs, input hashes or source groups cannot enter demonstrations,
tuning, retrieval answers or judge exemplars. These checks validate the supplied
configuration; they cannot certify unknown model pretraining or unrecorded data.

The schedule is the full product of task IDs, executed arms and declared
repetitions. Unsupported cells have a reason and no fake zero-scored arm.
Attempts join by run ID and attempt ID, never position. A final attempt closes
the task; repeated identities, foreign requests and attempts after closure fail.
Completed attempts require observation/validation/completion events; declared
partial results remain incomplete and fail the primary endpoint. A retry retains
the previous attempt, resources and failure category. Zero attempts is an
unattempted scheduled task, not an excluded record.

The primary metric is successful-and-valid completion over every scheduled task.
Task correctness and constraint validity remain separate. A truthful-looking
answer cannot authorize a tool or expand a resource limit. Explicit predicates
cover numeric bounds, available supporting citations, allowed tool contracts,
and pinned producer-owned domain attestations. The EN-03 importer checks its
archived physical residual/terminal-state assertions and service outcomes without
importing or recreating the domain's simulator. That is evidence consumption,
not independent physical validation.

Each attempt declares all six monetary cost stages: ingestion, retrieval, model,
verifier, tool and retry. Currency, price timestamp and measurement kind remain
explicit. Unknown values stay null with reasons. Different currencies cannot
be added without a conversion artifact. Task totals include every retry. Reported
coverage distinguishes known zero from missing cost/latency. Provider spend,
CPU energy, human review and evaluator wall time are separate quantities.

FND-01 result valid_count denotes successful-and-valid attempted tasks for this
metric; failed_count includes every other attempted task. Scheduled equals
attempted plus unattempted; attempted equals valid plus failed. Each aggregate
links its precise run IDs to row-level attempt hashes. Output results.json
resolves rows.json.gz relative to the report directory's explicit validation
root. Input envelopes resolve relative to the caller's declared input root.
Library scorecards retain scheduled source groups for availability analysis;
FND-01 envelopes count groups with at least one actual attempt, as that contract
requires. Neither interpretation removes unattempted tasks from the primary rate.

Comparisons require identical sample seals, data policy and scoring/rubric
versions, plus exact paired coverage. Controlled comparisons hold permitted
tools and resource budgets constant. Deployment diagnostics name and match a
total resource ceiling; tokens alone do not match total cost. Compute paired
differences within source groups before resampling groups; nested repetitions
are never independent sample additions. Binary contingency counts are diagnostic
task/repetition counts, not the independent N. Continuous comparisons retain
metric direction and units. Missing continuous outcomes make the effect unavailable
rather than selecting complete successful cases.

External human/model grades retain source, grader ID, rubric version, evidence,
calibration reference and adjudication state. Pending or disputed grades remain
unavailable. Domain validity is always computed independently. Calibration
references and human provenance are supplied attestations, not certifications
that a person performed a review. The release contains no human-graded result
or model-judge quality claim. The audit command creates a pending blinded sample
and separate identity key; it does not fabricate reviewers or agreement.

CLI and library re-scoring do not invoke providers, tools, shell commands or
untrusted predicate code. Local fixture-generation scripts are distinct from
the installed scorer. Root confinement, strict JSON, immutable outputs and
stable JSON Pointer diagnostics define the offline I/O boundary. No secrets,
hidden reasoning or production data are needed by the reference packs.
