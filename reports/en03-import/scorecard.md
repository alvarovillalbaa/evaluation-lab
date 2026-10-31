# Offline evaluation scorecard

Primary denominator: every scheduled task, including absent results.

| Arm | Successful and valid | Scheduled | Attempts | Availability | p95 ms | Cost coverage |
|---|---:|---:|---:|---:|---:|---:|
| fault-mpc | 0.7000 | 30 | 30 | 1.0000 | 843.9227638678847 | 0/30 |
| mpc-persistence-96 | 0.7000 | 30 | 30 | 1.0000 | 2527.878334806882 | 0/30 |
| mpc-vintage-16 | 0.7000 | 30 | 30 | 1.0000 | 1281.3571315346035 | 0/30 |
| mpc-vintage-4 | 0.8333 | 30 | 30 | 1.0000 | 356.65019550651766 | 0/30 |
| mpc-vintage-96 | 0.7000 | 30 | 30 | 1.0000 | 940.9725840640016 | 0/30 |
| oracle | 0.8333 | 30 | 30 | 1.0000 | 433.383622372639 | 0/30 |
| robust-persistence-96 | 0.7000 | 30 | 30 | 1.0000 | 2701.4625999145196 | 0/30 |
| robust-vintage-96 | 0.7000 | 30 | 30 | 1.0000 | 706.042331186472 | 0/30 |
| rule | 0.8333 | 30 | 30 | 1.0000 | 331.11105560965336 | 0/30 |

Every aggregate lists its exact run IDs in scorecard.json.gz; rows retain attempt hashes and grading provenance.
Unknown measurements remain null with a reason. Synthetic latency/cost data describe fixture inputs, not observed provider performance.

Unsupported cells:

None declared.

Limitations:

- Imported simulated outputs from synthetic EN-03 scenarios; domain producer owns validity and task truth.
