# Offline evaluation scorecard

Primary denominator: every scheduled task, including absent results.

| Arm | Successful and valid | Scheduled | Attempts | Availability | p95 ms | Cost coverage |
|---|---:|---:|---:|---:|---:|---:|
| fixture-alpha-single-large | 0.6042 | 240 | 231 | 0.8583 | 6.0 | 231/231 |
| fixture-alpha-single-small | 0.6208 | 240 | 231 | 0.7833 | 6.0 | 231/231 |
| fixture-alpha-tool-loop-large | 0.7292 | 240 | 233 | 0.8125 | 14.0 | 233/233 |
| fixture-alpha-tool-loop-small | 0.7667 | 240 | 235 | 0.8167 | 14.0 | 235/235 |
| fixture-alpha-verified-large | 0.7833 | 240 | 415 | 0.8333 | 14.0 | 234/234 |
| fixture-alpha-verified-small | 0.6750 | 240 | 401 | 0.7292 | 14.0 | 232/232 |
| fixture-beta-single-large | 0.5208 | 240 | 237 | 0.8417 | 6.0 | 237/237 |
| fixture-beta-single-small | 0.5458 | 240 | 236 | 0.8000 | 6.0 | 236/236 |
| fixture-beta-tool-loop-large | 0.7750 | 240 | 233 | 0.8583 | 14.0 | 233/233 |
| fixture-beta-tool-loop-small | 0.7417 | 240 | 233 | 0.7708 | 14.0 | 233/233 |
| solver-large | 0.8125 | 240 | 234 | 0.8667 | 14.0 | 234/234 |
| solver-small | 0.7542 | 240 | 232 | 0.8125 | 14.0 | 232/232 |

Every aggregate lists its exact run IDs in scorecard.json.gz; rows retain attempt hashes and grading provenance.
Unknown measurements remain null with a reason. Synthetic latency/cost data describe fixture inputs, not observed provider performance.

Unsupported cells:

- fixture-beta / verified / small: This scripted adapter has no verification-feedback channel; not a zero-scored cell.
- fixture-beta / verified / large: This scripted adapter has no verification-feedback channel; not a zero-scored cell.

Limitations:

- Synthetic evaluator fixtures, not empirical model performance or physical validation.
