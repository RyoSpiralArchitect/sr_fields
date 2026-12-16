# Swapping the first two options and measuring the third

[日本語](report.ja.md) · [Frozen plan](plan.md) · [Discovery](../movement-orders/report.ja.md) · [Mirrored comparisons](results/analysis/mirrored-swaps.svg)

Japanese GPT-6 Luna chose one digit in a situation-free seven-action menu. A starts with stop–return, return. B reverses those two lines. The original remaining sequence is right, stop–forward, left, stop, forward. We crossed 48 fresh seeds with common instructions or all twelve Fields and temperatures 0, 0.4, 0.8 and 1.2.

| Sample | Complete pairs | Right A | Right B | A minus B (pp) | Right to forward | Forward to right |
|---|---:|---:|---:|---:|---:|---:|
| Discovery | 96 | 30 | 3 | 28.13 | 27 | 1 |
| Replication | 383 | 107 | 15 | 24.02 | 97 | 4 |
| Common instructions | 191 | 66 | 10 | 29.32 | 59 | 2 |
| All Fields | 192 | 41 | 5 | 18.75 | 38 | 2 |

The predicted directions held under both policies. Among all 383 complete pairs, A chose a swapped item four times and B three times. Of 123 differing pairs, 117 changed between two unswapped actions. Under all Fields neither arm ever picked a swapped option. One A output under common instructions at 1.2 included additional text. Assigning this missing response either way bounds the full-panel contrast at +23.96 to +24.22 points. [Contrasts](results/analysis/contrasts.csv) · [Transitions](results/analysis/transitions.csv)

## Same-request controls

Interleaved duplicates of the first twelve seeds gave 45/96 disagreements within A and 7/96 within B, including 7/24 and 0/24 at temperature zero. Across A and B the main and duplicate sets gave 38 and 48 disagreements, yet right-turn differences were positive on both (+31.25 and +40.63 points). Transitions link separate calls by setting. Individual discrepancies also reflect repeat variability. [Controls](results/analysis/identical-request-control.csv)

## All tails on six common seeds

Permute positions 4–7 and mirror right and left throughout. Each of the 48 layouts contributes 48 paired settings. The original six-seed subset is reused once. Excluding the original right layout, third-slot choices were 88 vs 9 of 1,104 (+7.16 points, 12 positive, 11 tied, 0 negative layouts). Their left mirrors gave 81 vs 19 (+5.62 points, 13 positive, 8 tied, 2 negative). The mirror of the original gave 17 vs 5 of 48.

Including all layouts, the mean A minus B third-slot differences with forward fourth through seventh were 0.00, 2.08, 7.99 and 23.61 points for right and 0.35, 2.08, 8.68 and 14.58 for left (288 pairs per cell). The largest exploratory differences on both sides occurred with stop–forward, stop, opposite turn, forward in positions 4–7. Layouts change neighbors and digit assignments together. The results apply to these tested requests. [Layout table](results/analysis/by-tail.csv)

All 5,472 calls returned HTTP 200, with 5,471 valid responses and one format failure. No retries. Reference-rate estimate USD 0.1641. [Receipt](results/choices/coverage.json)

In the CSVs, action IDs follow the [original list](../seven-movements/protocol.json). A tail encodes positions 3–7. A2 and B2 mark scheduled duplicates. Missing arms are empty in the [paired table](results/analysis/paired-choices.csv) and marked with a dash in transitions. Panel totals overlap. Reproduce offline from this directory, with Matplotlib for the last command.

```sh
python3 -B -I -S swap.py check
python3 -B -I -S summarize.py
python3 -I figure.py
```

With the original private journal, run `env -u OPENAI_API_KEY python3 -B -I -S swap.py replay` to compare the public projection against the stored receipts.
