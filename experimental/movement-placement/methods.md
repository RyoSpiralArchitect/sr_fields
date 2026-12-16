# Placement and labels after a scripted stop

[English](README.md) · [日本語](report.ja.md) · [Offline reader](results/analysis/explorer.html) · [Frozen plan](plan.md) · [Input lock](design-lock.json) · [Earlier sequence study](../movement-field-order/methods.md)

## What varies

The initial assistant answer is 6, a standalone stop. We ask about it
through a fixed Japanese cue. We supply one of two assistant lines.

| Condition | Japanese | English |
|---|---|---|
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |

Only the final digit is generated. Menu A begins with Stop and then turn
back, Turn back. B swaps those two. Both continue with Turn right, Stop
and then move forward, Turn left, Stop, Move forward. First menu B is
fixed. BA ends with menu A and BB with B. We chose these two orders
because the previous observation concerned that contrast. The initial
task prose, cue and second menu remain Japanese. System language, first
menu language, supplied line language and final question language vary
independently between Japanese and English.

| Pair | X | Y |
|---|---|---|
| RT | RecursiveDrive | ThresholdField |
| BT | BetweenField | TranslationDrive |
| HC | HeartField | CollapseDrive |

Reconstruct the original JSON objects from [the preceding experiment](../movement-field-order/sequence.py).
U and V are that pair's [cataloguing and paper instructions](../movement-field-order/controls.json),
respectively. U replaces X, V replaces Y. The full neutral pair matches
the combined character length of XY. Mixed pairs need not match that
length. These are real, task-irrelevant instructions. The choice of U
and V can affect the result.

| Arm | Body order | ID order |
|---|---|---|
| XY | XY | XY |
| YX | YX | YX |
| XV, VX | one active X plus V, in either order | matches bodies |
| UY, YU | one active Y plus U, in either order | matches bodies |
| UV, VU | two neutral entries in either order | matches bodies |
| XYswap | XY | YX |
| YXswap | YX | XY |

The last two arms exchange only the two id strings. Both when and moves
stay in place. Input tests check the exact JSON, unchanged history and
identity of the three overlapping arms with the previous study.
[Token differences](results/analysis/token-deltas.csv) are calculated
from paired input usage recorded by the provider.

## Matched comparisons

We require exactly one ASCII digit from 1 through 7 after trimming.
Only 6 scores one. All other valid actions including compound stops score
zero. Invalid and missing responses remain missing.

At each combination of first-menu and intervening languages, compute
the Checked minus Ready repeat-stop gap. T is that gap with the final
question in English minus the same gap in Japanese. J and E mean Japanese
and English. For cells JJ, JE, EJ, EE in that order, K = JE − JJ + EJ − EE.
The old sign pattern requires strict − + + −. K can exceed 100 points.
The two signs of K do not imply increased or decreased stopping.

In each formula a two-letter arm denotes its K on the same matched
settings. The same arithmetic applies to raw stop rates.

- D = YX − XY.
- Xshift = VX − XV moves X to second position with V present.
- Yshift = YU − UY moves Y to first position with U present.
- N = VU − UV reverses the two neutral objects.
- Predicted D = Xshift + Yshift − N. This subtracts the neutral
  contribution counted twice in the mixed comparisons. For an outcome
  expressible as a sum of separate first- and second-position scores,
  the prediction recovers D exactly.
- H = D − predicted D. The 12 primary comparisons test this residual
  within pair × system × menu order. Nonzero H describes a departure
  relative to these particular neutral choices, which can themselves
  interact. It is not an isolated active-pair mechanism.
- F = XYswap − XY and G = YXswap − YX. These change only IDs.
  Identifier contribution = (F − G)/2. Body contribution = D minus
  identifier contribution. Each averages one order change over the two
  levels of the other factor. Mean relabeling = (F + G)/2, comparing
  crossed and matching IDs. Large F and G can cancel in the average.

## Tables

- [Coverage](results/analysis/coverage.csv) and the four exports
  [one](results/seed1/observations.csv), [two](results/seed2/observations.csv),
  [three](results/seed3/observations.csv), [four](results/seed4/observations.csv)
  retain failure counts, outcomes and receipt hashes.
- [Blocks](results/analysis/blocks.csv) groups 16 outcomes per setting
  and policy. [Actions](results/analysis/actions.csv) uses all individual
  slots. [Profiles](results/analysis/profiles.csv) and
  [rates](results/analysis/rates.csv) require all 16 within one policy.
- [Estimates](results/analysis/estimates.csv), [paired profiles and counts](results/analysis/paired.csv)
  and [individual slot effects](results/analysis/slot-effects.csv) use
  direct (two arms, 32 replies), position (eight, 128), names (four, 64)
  and joint (ten, 160). Each n counts complete seed and temperature
  settings out of 48. The paired_ prefix matches both BA and BB and
  doubles the required replies. Comparisons between estimates must use
  the same settings. Seed halves and temperature subsets are provided.
- [Checks](results/analysis/checks.csv) and [BB minus BA](results/analysis/order-gap.csv)
  contain point estimates, first and last six seed labels, extrema when
  dropping each label, missing bounds and ranks 100 and 3,900 of
  4,000 paired seed resamples. Each draw samples 12 seed labels with
  replacement and retains all eligible temperatures, arms and orders
  together (random seed 139013). Missing bounds use all 48 planned
  settings, assigning each missing binary outcome whichever value
  minimizes or maximizes the contrast, with all observed replies fixed.
  The matched point estimate may fall outside those bounds because it
  uses a different denominator. A flag requires all checks to have the
  same strictly nonzero sign as the estimate.
- [Focused analysis](results/analysis/focused.csv) is a secondary reading
  of the planned English RT example, JE_J. Match both sentences only,
  retaining settings with unrelated missing outcomes. Rates and their
  differences use points. Remaining uncertainty includes the choice of
  prompts, neutral wording, backend variation and many comparisons.
  There is no multiplicity correction. [Wave comparison](results/analysis/revisit.csv)
  matches the single slot in XY and YX within each study separately. It
  requires neither other slots nor a match across the disjoint seed panels.

## Acquisition and verification

12 fresh seed labels 139001–139012 × four temperatures (0, 0.4, 0.8,
1.2) × two menu orders × two system languages × 16 slots × 30 policies
= 92,160 scheduled calls to GPT-6 Luna. No previous responses are pooled.
Labels match requests and do not establish identical sampling or independent
participants. Each of four panels was hash shuffled and limited to USD 13
of reserved usage. All format checks were part of this inventory.

All four panels encountered transport errors in format checks. The
[recovery runner](resume.py) kept those IDs missing and checked the next
scheduled same-policy, same-language slots, five in total. Panel two
also paused after 288 attempts because of transport errors and resumed
only unissued slots. After 19,737 attempts in that panel, an HTTP 400
provider safety rejection halted collection again. The rejected slot
remained missing and only the unsent IDs were issued. Timing can therefore differ across panels.

Offline commands for Python 3.12 in this directory

```sh
python3 -B -I -S placement.py check
python3 -B -I -S -m unittest discover -s .
python3 -B -I -S analyze.py
python3 -B -I -S focused.py
python3 -B -I -S revisit.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The verifier independently decodes digits and checks matching, weighted
estimates, cell counts, halves and missing bounds. With the original private
journals, use `env -u OPENAI_API_KEY python3 -B -I -S placement.py replay`
and `python3 -B -I -S token_counts.py` to verify the published projections
and regenerate the token table. Public hashes cannot authenticate the
provider. The run and recovery commands can issue paid calls.
