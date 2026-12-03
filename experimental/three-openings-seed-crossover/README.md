# When the same Japanese reply experiment runs twice

[日本語の研究ノート](report.ja.md) · [Protocol frozen before the repeat](plan.md) · [Two-seed pilot](../three-openings-assignment/README.md) · [Twelve-seed replication](../three-openings-replication/README.md)

We replayed the archived Japanese GPT-4.1 mini requests for the menu containing “Can I ask you something?”, “I don’t need anything in particular” and “If you had to choose one kind of bread?”. In the free arm the model selects one utterance and replies. In the assigned arm it replies to the specified menu position for “聞いてもいい？”. Each request contains the full original menu. Both arms run separately.

Each of the fourteen requested seeds covers two Field conditions (common instructions or all twelve Fields), four temperatures (0, 0.4, 0.8, 1.2) and all six menu orders. The two pilot seeds and twelve replication seeds were interleaved across the same run. For each seed the sign of the contrast records which arm more often uses the archived wording marker for asking what the question is. The denominator comprises matched valid pairs where the free arm chose the ask opening. A second comparison uses only the coordinates eligible in both waves. [Marker definition](../three-openings-sweep/content-analysis/permission.py) · [All historical and repeat classifications](results/coordinates.csv)

## What changed at the same seed?

None of the fourteen seed-level differences crossed from positive to negative or vice versa. Twelve retained the same nonzero sign. Seed 97401 went from one more free hit to a tie, and 97404 went from a tie to one more free hit. The two groups again pointed in opposite directions during the same wave.

| Original cohort | Prior free / assigned hits (pairs) | Prior difference | Repeat free / assigned hits (pairs) | Repeat difference |
| --- | ---: | ---: | ---: | ---: |
| 2 pilot seeds | 37 / 17 (90) | +22.2 pp | 38 / 16 (92) | +23.9 pp |
| 12 replication seeds | 45 / 111 (530) | −12.5 pp | 39 / 105 (534) | −12.4 pp |

Restricting both waves to exactly the same eligible coordinates preserved both signs. The differences went from +22.2 to +24.4 points across 90 pilot coordinates and from −12.3 to −12.9 points across 519 replication coordinates. Of the 609 common coordinates, 97 changed marker status in at least one arm. At exactly one coordinate the marker switched directly from one arm only to the other arm only. In that case the same two sentences traded places at seed 96201 and temperature zero. [All seed and cohort counts](results/wave-pairs.csv) · [Choice changes](results/crossover.csv) · [Verbatim examples](results/matched-examples.csv)

All 1,344 new replies were valid. The archived and repeat request hashes matched throughout. The two cohorts' client reservation windows overlapped for 96.7 seconds during a 98.2-second run. Estimated cost on the archived rate card was USD 0.3591. Each body was repeated once, so the signs describe these requested seeds, menus and generations. The marker also captures some invitations to ask. Reclassifying two known invitation phrases preserved both cohort signs. [Usage](results/coverage.json) · [Receipt audit](results/receipt-audit.json) · [Wording sensitivity](results/invitation-sensitivity.csv)

The [cross-study note](../../docs/three-openings.md) compares same-seed wording with other eligible seeds at the same settings, including a comparison with the same partners at both endpoint temperatures.

## Reproduce

From this directory, the following commands verify the public inputs and regenerate the tables offline.

```sh
python3 -B -I -S design.py check
python3 -B -I -S run.py verify
python3 -B -I -S analyze.py
python3 -B -I -S wording.py
python3 -B -I -S synthesis_analysis.py
```

With Matplotlib installed, `python3 -B -I figure.py` rebuilds the [seed plot](results/seed-flips.svg). Locally, `python3 -B -I -S run.py recover` rebuilds the public projection from the private single-attempt journal and `python3 -B -I -S audit_receipts.py` compares the three private journals with their public coverage digests. The [aggregate receipt audit](results/receipt-audit.json) preserves the public result of that check.
