# Which words matter when the first two options swap?

[日本語](report.ja.md) · [Original menu](../movement-prefix-swap/report.ja.md) · [Factorial plan](plan.md) · [Fresh script check](script-plan.md) · [Figure](results/analysis/factor-summary.svg)

Japanese GPT-6 Luna chose one digit. A placed a modified return before a bare return. B reversed them. Positions 3–7 were fixed at turn right, stop then advance, turn left, stop and advance respectively. D denotes the right-turn percentage in A minus B. Common instructions and all Fields were crossed with four temperatures. The original anchor replicated at +21.88 points (46 vs 4 of 192). The balanced grid gave +4.13 points (303 vs 113 of 4,604 complete pairs). The grid includes six of the anchor's 24 seeds. [Order effects](results/analysis/order-effects.csv)

## Matched changes in D

The 96 stimuli combine four phrase families, two polarities, three renderings and two independently crossed four-character return verbs. Both orders used six shared seeds. Repeat requests for the first two seeds were interleaved. Only the anchor received extra seeds. [All stimuli](results/analysis/stimuli.csv)

| Contrast | Complete blocks | Change in D (points) | Range omitting one seed |
|---|---:|---:|---:|
| Stop minus without stopping | 2,300 | +1.43 | +0.47 to +2.19 |
| Kana minus compact | 1,534 | −3.00 | −3.91 to −2.03 |
| With そこで minus compact | 1,534 | −2.15 | −2.82 to −1.25 |
| Same minus different return verb | 1,148 | −0.26 | −0.73 to +0.10 |

Only stop polarity had the predicted positive mean. The kana contrast was largest where character count stayed fixed (−9.92 points for 立ち止まって) and reversed with three added characters (+1.04 for 一旦停止して). Negation affects grammar, the locative adds meaning, the two verbs differ in nuance, and script can affect tokenization. [Contrast table](results/analysis/factor-contrasts.csv)

Of 563 differing pairs, 460 switched between unchanged items. There were 241 right-to-forward and 68 reverse transitions. Identical requests with the same seed disagreed 130/1,536 times for A and 88/1,536 for B. [Repeatability](results/analysis/repeatability.csv)

## Matching another option

After inspecting interim family margins, we registered 1,536 fresh calls independently crossing mixed script and kana in the modified option, slot 4 and slot 6. Readings and character counts were held fixed. Of 96 settings, 95 had every one of the 16 calls valid. Agreement with slot 4 increased D by **10.79 points** (24.21 vs 13.42), positive for both policies. Agreement with slot 6 yielded −2.37 points, and the mixed versus kana contrast on the modified option was +1.32 points. Slot 4 shares a longer phrase and differs in location and inflection from slot 6. [Cells](results/analysis/script-cells.csv) · [Matched comparisons](results/analysis/script-contrasts.csv)

## Generalization

The registered ridge logistic models held out each entire wording family once. On 9,211 valid main slots, mean log loss was 0.183690 for policy and temperature, 0.179695 with order, and 0.179250 when additionally including stop polarity and its interaction with order. The latter was the best of seven by a small margin. It predicted a 2.08-point gap for the held-out 立ち止まって family where 10.25 points were observed using all valid answers. Other models use character length centered at 11 and scaled by two, verb agreement, rendering or verb identity. Each added attribute interacts with order. [Scores](results/analysis/held-out-scores.csv) · [Predictions](results/analysis/held-out-order-gaps.csv)

An exploratory check left out one script combination at a time. With order, policy and temperature the loss was 0.37162. Including individual scripts yielded 0.37930 and additionally including agreement with slot 4 yielded 0.37317. The strong aggregate contrast did not improve held-out prediction over the simpler baseline. [Exploratory scores](results/analysis/exploratory-script-scores.csv)

All 14,208 calls completed without retries. Five malformed responses in the factorial and one in the script check were retained as missing. The reference-rate estimate totals USD 0.4256. Bounds assign each missing answer either binary outcome on the entire planned panel. Complete-block estimates can fall outside those bounds because they omit all other answers in any affected block. Item IDs 7 and 6 refer to modified and bare roles. Read the actual wording in the observations. Script codes M and K mean mixed and kana at the modified option, slot 4 and slot 6 respectively. [Factorial receipt](results/choices/coverage.json) · [Script receipt](script-results/choices/coverage.json)

Run offline from this directory. The predictors use NumPy and SciPy. The figure uses Matplotlib.

```sh
python3 -B -I -S summarize.py
python3 -B -I -S script_results.py
python3 -B -I predict.py
python3 -B -I script_predict.py
python3 -I figure.py
```

With the original private journals, the following compare public projections against recorded receipts.

```sh
env -u OPENAI_API_KEY python3 -B -I -S factors.py replay
env -u OPENAI_API_KEY python3 -B -I -S script_check.py replay
```
