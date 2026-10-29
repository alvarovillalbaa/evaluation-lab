# Offline evaluation scorecard

Primary denominator: every scheduled task, including absent results.

| Arm | Successful and valid | Scheduled | Attempts | Availability | p95 ms | Cost coverage |
|---|---:|---:|---:|---:|---:|---:|
| fixture-alpha-single-large | 0.6667 | 36 | 32 | 0.7500 | 6.0 | 32/32 |
| fixture-alpha-single-small | 0.4722 | 36 | 35 | 0.7778 | 6.0 | 35/35 |
| fixture-alpha-tool-loop-large | 0.6944 | 36 | 35 | 0.8056 | 14.0 | 35/35 |
| fixture-alpha-tool-loop-small | 0.7778 | 36 | 36 | 0.8333 | 14.0 | 36/36 |
| fixture-alpha-verified-large | 0.8333 | 36 | 64 | 0.8611 | 14.0 | 35/35 |
| fixture-alpha-verified-small | 0.6944 | 36 | 62 | 0.8056 | 14.0 | 36/36 |
| fixture-beta-single-large | 0.5556 | 36 | 35 | 0.8333 | 6.0 | 35/35 |
| fixture-beta-single-small | 0.4444 | 36 | 33 | 0.7222 | 6.0 | 33/33 |
| fixture-beta-tool-loop-large | 0.8056 | 36 | 36 | 0.8889 | 14.0 | 36/36 |
| fixture-beta-tool-loop-small | 0.6667 | 36 | 35 | 0.7778 | 14.0 | 35/35 |
| solver-large | 0.7500 | 36 | 35 | 0.8333 | 14.0 | 35/35 |
| solver-small | 0.6667 | 36 | 33 | 0.7778 | 14.0 | 33/33 |

Every aggregate lists its exact run IDs in scorecard.json.gz; rows retain attempt hashes and grading provenance.
Unknown measurements remain null with a reason. Synthetic latency/cost data describe fixture inputs, not observed provider performance.

Unsupported cells:

- fixture-beta / verified / small: This scripted adapter has no verification-feedback channel; not a zero-scored cell.
- fixture-beta / verified / large: This scripted adapter has no verification-feedback channel; not a zero-scored cell.

Limitations:

- Synthetic evaluator fixtures, not empirical model performance or physical validation.
