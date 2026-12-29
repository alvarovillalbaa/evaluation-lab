# Evaluation accounting

## Questions and order

1. Can the evaluator reproduce the answer key and reject seeded leakage?
2. Do retries or failures distort task-level estimates?

## Hypotheses

Working interpretation of the [study scope](../../../docs/specs/AI-01-evaluation-lab.md). Task-level accounting should preserve the original schedule even when attempt counts differ.

## Reasoning

Dropping failed tasks or counting retries as independent tasks changes the denominator.

## Method

Compare the frozen traces against the manual key and retain every scheduled task in paired estimates. Use the [recorded method or acceptance criteria](../../../protocols/study.json). This outline leaves the original protocols and thresholds unchanged.

## Evidence and status

See the [study record](../../../README.md) and [supporting references](../../../REFERENCES.md) for existing results. Mechanical checks on scripted traces cannot calibrate a judge or establish production accuracy. The next review should check the first question against the recorded assumptions before extending the comparison.
