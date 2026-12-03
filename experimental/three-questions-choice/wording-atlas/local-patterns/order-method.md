# What changes when only the two unchosen options exchange places?

Use all three archived sweeps. The initial reference is common-only, the line-sweep reference is its named empty card, and the clause-sweep reference is its shared empty card. Compare every other arm directly to the reference. The target choice is the initial majority in each language: option 2 (English story) or 3 (Japanese word). At each of the three displayed positions, two permutations put the target in that position and swap the two other menu entries. Label the lexically smaller permutation A and the other B. Retain a seed only when all four replies (arm and reference under A and B) selected the target. The compared texts then share the chosen phrase and position, the requested seed, and the sampling settings. Outputs subject to this four-way restriction can represent a selected subset of the seed blocks.

For every lexical family in the preceding atlas plus its binary sentence-form indicators, compute at each order the arm hit rate minus reference hit rate. The interaction B minus A and the pooled difference each use the same eligible seeds. A gain and loss count indicates on which side alone the marker appeared. Seed parity splits the archived observations into discovery (odd) and check (even); historical outputs and summaries were already available. A seed remains whole in each partition.

Select at most one candidate in each of the four study/language groups, without looking at the even-seed metrics. To qualify, at least 10 odd seeds and at least half of the scheduled odd seeds must be eligible. Each order needs at least two net discordances and the signs of the two net differences must oppose. The smaller net count magnitude must be at least half the larger. Rank by the smaller absolute net count (more independent seed blocks first), then by larger absolute B-minus-A interaction in percentage points, then by arm, metric and position ascending. The subset's pooled difference can be small even if both order-specific differences are appreciable. Export the discovered candidates, including those that failed screening.

On even seeds, record both order-specific differences, four cell counts, discordance and eligible seed counts regardless of signs. A candidate repeats the reversal if support passes the same minimum and the signs at **both** orders match discovery. Record whether it also clears the original magnitude/balance thresholds. The numerical 95% interval for the held-out interaction uses per-seed four-cell differences and a Student t critical value. It describes variation among these eligible seed blocks and relies on an approximate t model. Selection, correlated arms, rare binary markers and conditioning on four responses limit inference. A pass is a descriptive recurrence within this archive. No additional generation or test-set reselection takes place.

[Discovery screen](results/order-discovery.csv) · [Fixed candidates and check outcomes](results/order-selected.csv) · [Contributions and response IDs](results/order-seeds.csv). In the seed table, each binary cell can be joined to the original reason by its ID. Run `python3 -I -S order_scan.py` from this directory.

## What repeated

The screen evaluated 5,739 candidate cells. The qualifying count was 20 for initial English, 30 for initial Japanese, 25 for the line study and 18 for the clause study. Two of the four fixed candidates preserved both directions on even seeds. Only initial English met the original balance and magnitude rule again. All four approximate interaction intervals on even seeds included zero.

| Selected policy and indicator | Even seeds with all four target choices / scheduled | Order A, reference → arm hits | Order B, reference → arm hits | Interaction B minus A (approximate 95% interval, pp) |
| --- | ---: | --- | --- | --- |
| Initial English, GentleField, exchange | 24/24 | 123, 4 → 6 | 321, 4 → 2 | −16.67 (−48.82, +15.48) |
| Initial Japanese, GentleField, exchange | 23/24 | 123, 5 → 7 | 213, 20 → 13 | −39.13 (−79.82, +1.56) |
| Line study, both source lines (real-1100), curiosity | 16/16 | 123, 8 → 5 | 321, 10 → 8 | +6.25 (−24.32, +36.82) |
| Clause study, source heard + acknowledge, exchange | 15/16 | 213, 4 → 5 | 231, 1 → 5 | +20.00 (−32.12, +72.12) |

The first two rows use the same initial sweep of 48 seeds. Each half contains at most 24 seed coordinates per position/order pair. The English illustration retained all 24 even seeds. For Japanese, 23 of 24 even seeds yielded the same word choice in all four responses; its net gains and losses were +2 and −7. Those counts explain why the sign remained stable but the smaller effect missed half the larger absolute magnitude.

[Example quartets](results/order-examples.csv) are from the two groups where the reversal recurred. Within the even-seed quartets matching both discovered discordance directions, the example uses the lowest SHA-256 of `wording-order-example|` followed by the arm/A ID. One English quartet and three Japanese quartets qualified, so these examples illustrate the counted mechanism. They are selected for exhibiting that pattern.
