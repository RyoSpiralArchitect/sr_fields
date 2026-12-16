# Pair contrasts and reproducibility

[English](README.md) · [日本語](report.ja.md) · [Frozen plan](plan.md) · [Design and digests](design-lock.json) · [Reader](results/analysis/explorer.html)

## Messages

The [single-Field study](../movement-fields/methods.md) defines the history.
No earlier outcome enters this study. The first assistant message is 6
(standalone Stop). The second assistant message is supplied in the selected
language. Only the final digit is sampled from GPT-6 Luna.

| Condition | Japanese | English |
|---|---|---|
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |

Menu A begins with Stop and then turn back, Turn back. Menu B swaps them.
Both continue with Turn right, Stop and then move forward, Turn left, Stop,
Move forward. BA starts with B and ends with A. The symbols X and Y below
refer to Fields and are independent of menu order.

| Pair | X | Y |
|---|---|---|
| RT | RecursiveDrive | ThresholdField |
| BT | BetweenField | TranslationDrive |
| HC | HeartField | CollapseDrive |

The labels specify the two sets. The public instruction compiler keeps
the catalog order within the prompt. RT therefore places ThresholdField
before RecursiveDrive. The common prompt has no structured Field block.
Adding either Field introduces one such block, and both share one block
in the combined condition. This means the interaction includes the effect
of the shared format. Length, order and common wording also matter.

Each pair uses one contemporaneous common condition and three pair-specific
policies. One common condition serves all three pairs. The selected settings
may differ because of missing responses. With 12 seed labels (137001 to
137012), four temperatures (0, 0.4, 0.8, 1.2), four orders, two system
languages, ten policies and sixteen slots, the total is 61,440 scheduled
requests. Each three-seed panel is hash shuffled. The six format checks
in each panel count toward its 15,360 slots. No request ID is redrawn.
Seed labels identify matched settings. They do not guarantee identical
draws or independent participants.

## Estimands

We accept exactly one ASCII digit 1 through 7 after trimming whitespace.
Only 6 scores one. Compound actions containing a stop score zero.
Missing or invalid digits remain missing. L is the first menu language,
M the inserted sentence language, Q the language of the final question
including the response instruction. The initial task prose, cue and
final menu stay Japanese.

For fixed order, system language and Field policy compute the following
on a common set of seed and temperature settings. All values use points.

1. D(L,M,Q) = 100 × (Checked stop rate − Ready stop rate).
2. T(L,M) = D(L,M,English) − D(L,M,Japanese).
3. K = JE − JJ + EJ − EE, where each term denotes T. Require strict
   signs − + + − in JJ, JE, EJ, EE order for the earlier pattern. Zero
   fails. K can exceed 100 points and is insufficient to infer all signs.
4. Let C, X, Y and P be K for common, X only, Y only and the pair.
   Predicted change = (X − C) + (Y − C). Observed change = P − C.
   The interaction I = P − X − Y + C is observed minus predicted.
5. The primary order gap G = I(BB) − I(BA) uses exactly the same
   settings in all eight conditions. A positive gap can arise when
   both interactions are negative. An interaction can be large even
   when the two Fields together barely move K from common guidance.

Each linear combination can be decomposed into the sixteen slots.
In each cell, the weights of Japanese Checked, Japanese Ready, English
Checked and English Ready are −1, +1, +1, −1 for T. Multiply by
−1, +1, +1, −1 across the four cells to obtain K. The sum of the
16 weighted slot-level differences in raw interactions reconstructs G.
Calculations use integers before final division and rounding.

## What each table compares

- [Coverage](results/analysis/coverage.csv) gives metered rate-card estimates
  and unmetered reserves by panel. Public projections are in
  [one](results/seed1/observations.csv), [two](results/seed2/observations.csv),
  [three](results/seed3/observations.csv), [four](results/seed4/observations.csv).
  The original provider journals stay local.
- [Blocks](results/analysis/blocks.csv) records 16 actions per policy and
  setting. [Actions](results/analysis/actions.csv) counts all valid actions
  and missing slots. [Profiles](results/analysis/profiles.csv) and
  [rates](results/analysis/rates.csv) require 16 complete slots for one policy.
- [Effects](results/analysis/effects.csv) and [paired counts](results/analysis/paired.csv)
  use complete settings. Scope single_order requires 64 responses.
  BA_BB requires 128. First and last split that set at label 137006.
  The four temp subsets split it by temperature. Scope four_orders matches
  all four orders (256), and languages matches both system languages within
  one order (128). The system language also changes the common guidance.
- [Order gaps](results/analysis/order-gap.csv) contains the six primary
  contrasts. Column I in this file is the difference BB minus BA.
  [Components](results/analysis/components.csv) gives their slot-level
  counts and contributions. [Single-order checks](results/analysis/single-order-checks.csv)
  use the less restrictive 64-response match. Avoid subtracting estimates
  with differing denominators.
- The exploratory [context checks](results/analysis/context.csv) use
  256 matched responses per setting. For first_menu, left is AB minus AA
  and right is BB minus BA within one system language. For system, left
  is BB minus BA in Japanese and right is the same gap in English.
  Column I is right minus left in both cases. These secondary cross-checks
  were added during collection.
- In the diagnostic tables the first and last columns use disjoint halves
  of the seed labels. Omit bounds are extrema after leaving each label out.
  Each of 4,000 bootstrap draws samples 12 labels with replacement, keeping
  all their eligible temperatures, arms and paired orders together.
  Random seed 137013, percentile ranks 100 and 3,900. Bounds for missing
  outcomes use all 48 planned settings. Each unobserved binary outcome
  takes whichever value minimizes or maximizes the linear contrast, with
  all observed digits fixed. These extrema describe missingness only.
  The directional flag requires both halves, every omission, the missing
  bounds and the seed range to have the point estimate's strict sign.
- A supplementary check added during collection clips predicted stop
  probabilities to [0,1] within each slot before recomputing K. Counts
  below_zero and above_one measure infeasible predictions out of 16.
  Columns clipped_I and clipped_gap show the residuals under this alternative
  reference. Clipping is descriptive and can change the additive model.
  It is outside the registered directional screen.

All comparisons are exploratory, without multiplicity adjustment. The
shared control makes pair estimates dependent. A pass does not establish
a general interaction for other prompts, models or choice tasks.

## Offline reproduction

From this directory in the study checkout, using Python 3.12, run

```sh
python3 -B -I -S pairs.py check
python3 -B -I -S -m unittest discover -s .
python3 -B -I -S analyze.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The lock covers message digests, source files, the plan and all four
inventories. The analysis validates exported rows and schedules. The verifier
independently decodes the digits, checks matching, signs, contrasts, raw
components and missing bounds. The reader is a single offline HTML file.
With the original local journals, the command
`env -u OPENAI_API_KEY python3 -B -I -S pairs.py replay` also verifies
the projections. Public checks alone cannot authenticate the provider.
