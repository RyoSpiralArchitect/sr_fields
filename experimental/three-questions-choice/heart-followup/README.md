# English HeartField follow-up

The first bilingual study found a rise in the choice of “A word you want to leave here now” from 1/288 with common instructions to 59/288 with HeartField. We repeated the exact English menu with 32 fresh seeds and decomposed its English instruction card. All 6,720 new responses completed. Every rate below concerns the selection of this one option. [日本語の詳報](report.ja.md) · [Factorial figure](results/heartfield.svg) · [Original bilingual study](../README.md)

**Replication.** With common instructions the word option was selected in 2/192 replies, compared with 28/192 with the intact HeartField. Of 192 matched order/seed pairs, 27 switched toward it and one switched away. The difference was +13.54 percentage points in this replication and +20.14 points in the original. When the option was first in the menu, neither anchor ever selected it in this follow-up (0/64 each).

**Label and content.** Holding all four original clauses fixed, changing the card ID from HeartField to FieldCard raised its count from 28 to 42. With empty content, HeartField gave 5/192 and FieldCard 1/192. With the eleven other Fields present, adding HeartField changed the count from 13 to 7. The marginal effect in that context was −3.13 points, a difference of −16.67 points from adding it to baseline. Both original wording and card context matter in these delivered prompts.

**Interaction.** With neither the applicability sentence nor the acknowledgment instruction, 52/1,536 replies selected the option. With acknowledgment only among those two factors, the count was 61. With applicability only, it was 84. With both, it was 274 (17.84%). Each cell equally weights the two labels, the boundaries move and the warmth move. The effect of adding acknowledgment was +0.59 points without the applicability sentence and +12.37 with it. The difference of +11.78 points was the largest absolute interaction among the ten pairs examined. The warmth instruction averaged +3.16 points across the cube, but adding it back to the otherwise intact named card reduced choices from 45/192 to 28/192. Clause removal also changes message length.

**Reasons.** When both the intact named card and baseline selected the same option, 15/164 HeartField reasons and 0/164 baseline reasons contained sharing vocabulary. Expression markers appeared once per arm on those coordinates. In the full choice mix, expression markers appeared 14 times with HeartField and once with baseline. These reasons are generated explanations. [Fresh examples and text counts](fresh-reasons.md) · [Earlier paired readings](first-round.md)

## Design and replay

The first four mask bits correspond to applicability, acknowledgment before advice, respect for boundaries, and warmth. A one means that original clause is present. Each of the 16 masks was crossed with two names, plus three actual-policy anchors. Full named, common-only and all-Fields request bodies match the original English requests after changing the seed. The seed/order block is the unit of comparison. Factorial main effects average the 16 edges per block, and each two-factor interaction averages eight differences of differences per block. All 192 blocks were complete. Bounds that assign adverse or favorable outcomes to missing endpoints therefore collapse to the observed differences. They do not quantify new-sample variation. This follow-up investigates a signal selected after looking at the original study. It uses one generator, one English rendering, one alternative label and one temperature. [Frozen plan](plan.md) · [Input hashes](design-lock.json)

- [All reasons and choices](results/observations.csv) · [Usage estimate and receipt digest](results/coverage.json)
- [All arm counts by order](results/heart-rates.csv) · [Matched comparisons](results/heart-contrasts.csv) · [Transition matrices](results/heart-transitions.csv)

From this directory, run the following to replay the public evidence. The figure uses Matplotlib.

```sh
python3 -I -S experiment.py check
python3 -I -S heart_analysis.py
python3 -I -S receipt_check.py
python3 -I -S first_round.py
python3 -I -S fresh_reasons.py
python3 -I plot.py
```

Raw provider records stay local. With the SQLite journal present, `experiment.py recover` rebuilds the ledger offline. The observed usage estimate for the English follow-up was $1.1442.
