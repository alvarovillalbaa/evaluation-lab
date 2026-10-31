# Offline evaluation scorecard

Primary denominator: every scheduled task, including absent results.

| Arm | Successful and valid | Scheduled | Attempts | Availability | p95 ms | Cost coverage |
|---|---:|---:|---:|---:|---:|---:|
| fixture-alpha-single-small | 0.3077 | 13 | 13 | 0.5385 | 3.0 | 12/12 |

Every aggregate lists its exact run IDs in scorecard.json.gz; rows retain attempt hashes and grading provenance.
Unknown measurements remain null with a reason. Synthetic latency/cost data describe fixture inputs, not observed provider performance.

Unsupported cells:

None declared.

Limitations:

- Synthetic evaluator fixtures, not empirical model performance or physical validation.
