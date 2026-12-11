# Numerical audit of the manuscript tables

## Scope

These calculations use the reported integers in the [draft](../Manuscript_EN.md). No raw logs, trained model or independent test set were available. This file documents arithmetic checks and a supplementary sensitivity calculation. It cannot certify the original experiment.

## Exposed positions

| PUV-OT calculation | Targeted corruption | Clean-label scenario |
| --- | --- | --- |
| Distinct exposed positions × runs | 15 × 5 = 75 | 145 × 5 = 725 |
| Scenario diversions | (22 + 43)/75 = 86.67% | (231 + 222)/725 = 62.48% |
| Matched clean diversions | (22 + 6)/75 = 37.33% | (231 + 128)/725 = 49.52% |
| Net excess in pp | 100 × (43 − 6)/75 = 49.33 | 100 × (222 − 128)/725 = 12.97 |
| Binary disagreement | (43 + 6)/75 = 65.33% | (222 + 128)/725 = 48.28% |
| Before exposure | 292/750 = 38.93% | 272/750 = 36.27% |
| Entire exposure window in pp | 100 × (37 + 72)/750 = 14.53 | 100 × (94 − 2)/750 = 12.27 |

Use counts before rounding. In particular, subtracting 37.3 from 86.7 would give 49.4 pp instead of the correctly rounded 49.3 pp.

## Cross-checks completed

- Table 1. All six rows sum to their prescribed pair counts. Recomputing the two marginal rates and differences reproduces each displayed value.
- Tables 1 and 5. Collapsing repair and hold reconstructs both PUV-OT binary tables. Three-way agreements are 4 + 7 + 6 = 17 and 144 + 35 + 85 = 264.
- Tables 1 and 6. Run-wise net counts are 4, 10, 10, 6, 7 and 23, −2, −4, 23, 54. Their sums are 37 and 94.
- Tables 3 and 8. For all six rows, one minus missed attack observations divided by 12,720 reproduces mean recall to four decimals. Probe misses divided by 600 reproduce the reported internal ASR. Macro-F1 requires the individual confusion matrices for exact verification.
- Tables 4, 7 and 8. Clean diversion counts match by seed. Probe misses sum to 23 and 199. The label of Table 4’s first metric was clarified because these are counts out of 120, not rates.
- Table 7. Full, repair and hold sum to 450 per run. The five runs give 871 + 419 + 960 = 2250. The 419 repairs count toward both diversion and deployment.

## Additional sensitivity analysis derived from Table 6

Each row omits a single run. Subtract its net count from the pooled net count, then divide by the remaining four runs’ exposed positions. No additional model was fitted.

| Omitted run | Targeted net / 60 | Targeted pp | Backdoor net / 580 | Backdoor pp |
| --- | --- | --- | --- | --- |
| 0 | 33 | 55.00 | 71 | 12.24 |
| 1 | 27 | 45.00 | 96 | 16.55 |
| 2 | 27 | 45.00 | 98 | 16.90 |
| 3 | 31 | 51.67 | 71 | 12.24 |
| 4 | 30 | 50.00 | 40 | 6.90 |

The sign of the pooled difference remains positive under each single omission. Omitting run 4 leaves 40/580 or 6.90 pp for the clean-label scenario, compared with 12.97 pp for all five runs. This is a descriptive influence check. The two negative individual runs remain part of the primary result. No confidence interval or significance test follows from this table.

## Not independently reproduced

The 120 matching permutations, the clean-only comparisons, source-ID overlaps, random generator history, exact training settings and the record-level labels require the original artifacts. Table 2 is preserved from the source. Its rounded marginals cannot recover all pair identities.

## Net route decomposition and checks

For each of the two 3 × 3 matrices in Table 5 use each scenario row sum minus the corresponding clean column sum. Divide by 75 or 725 and multiply by 100. The targeted repair and hold margins give +18 and +19. The clean-label repair and hold margins give +71 and +23. The repair share of the positive net difference is 18/37 or 71/94. Switches within the diverted category cancel when the two differences are added.

Run the supplied aggregate check with Python 3 and SciPy installed, from the supplement directory.

~~~sh
python3 check_aggregates.py
~~~

The script reads only the enclosed CSV summaries, writes its results to standard output and never fits a model. The recorded output is in calculated.txt. The session counts are prospective planning calculations. No logs from the range are included.
