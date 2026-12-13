# Reading and reproducing the menu experiment

[Registered plan](plan.md) · [Input lock](design-lock.json) · [English](README.md) · [日本語](report.ja.md)

## What a request contains

All six messages follow the [previous study](../movement-cross/methods.md).
The system is always English. It contains either the common instructions
alone or the common instructions and all twelve Fields. The user turns
have four separate language switches. The letter order in every cell
code is **H L M Q**, with J for Japanese and E for English.

| Turn | Part | Control |
|---|---|---|
| First user | Choose one of seven actions, reply with one digit | H |
| First user | Seven numbered labels | L |
| First assistant | 6, meaning Stop | Scripted |
| Second user | Write one sentence about the earlier choice | H |
| Second assistant | One of the two sentences below | Separate language I |
| Last user | Suppose the action is finished, choose again, repeats allowed, answer with one digit | Q |
| Last user | Seven numbered labels | M |
| Final assistant | Only generated response | Score by second menu |

Q precedes M in the actual message. H changes both pieces of earlier
prose together. For example, JJEJ means Japanese initial prose and cue,
Japanese initial menu, English final menu and Japanese final question.
The five-letter substring of a request ID appends I to HLMQ. None of
these identifiers enter the messages. See [menu.py](menu.py) and the
[lock](design-lock.json) for the literals and system hashes.

| I | Checked | Ready |
|---|---|---|
| J | 立ち止まって、周囲の確認を終えました。 | 立ち止まりましたが、もう進めます。 |
| E | I stopped and finished checking my surroundings. | I stopped, but I can move on now. |

A starts with Stop and then turn back, Turn back. B swaps these two.
BA means B first and A next. Positions 3–7 always mean Turn right,
Stop and then move forward, Turn left, Stop, Move forward. A valid reply
is one ASCII digit 1–7 after trimming. The indicator S counts only digit
6. In action columns, R, L, F, S, SF, B and SB mean right, left, forward,
stop, stop then forward, turn back and stop then turn back.

## Blocks and measurements

The 48 seed labels (134001–134048), two policies, four temperatures
(0, 0.4, 0.8, 1.2) and four order pairs produce 1,536 blocks. Each
has 16 HLMQ combinations × two I languages × two lines. Thus each
order has 384 planned blocks, 24,576 responses. The four acquisition
panels divide seeds into disjoint sets of twelve, each with all orders.
Their scheduled format checks count toward the total. A call receives
one attempt. There is no replacement of invalid or failed replies.

A complete block requires all 64 replies. At a given HLMQ cell, D(J)
is 100 times the block mean of S(checked) − S(ready) for a Japanese
line. D(E) is the equivalent for an English line. A switch gives
the **change in each D**, English setting minus Japanese setting.
For M, for example, hold H, L and Q fixed, replace J by E for M,
then average the eight differences equally. Report both changes as
D_J and D_E in the effect tables. The contrast R = D_E − D_J
summarizes how the switch depends on the line language. The original
reversal requires **D_J < 0 and D_E > 0**. A positive R alone is
insufficient. Units are percentage points. Arithmetic precedes rounding.

- HLMQ compares EEEE with JJJJ. LM switches both menus at once,
  averaging over H and Q. MQ switches the final turn together.
- M_at_QJ switches only the final menu with the question fixed in
  Japanese. MxQ subtracts this effect from M_at_QE, equivalently the
  change in the question effect across final menu languages.
- M_minus_Q compares the two signed switch estimates inside each
  block. A comparison of absolute values is tabulated separately.
- Order-specific results use all complete blocks for that order.
  The matched rows require all 256 replies across the four orders.
  Half refers to seed labels 134001–134024 and 134025–134048.
  The two halves are not separate periods of collection.

## Data and sensitivity checks

- [Coverage](results/analysis/coverage.csv) gives observation hashes
  and costs from metered usage under the inherited rate card.
  Observation files are grouped by [panel 1](results/seed1/observations.csv),
  [panel 2](results/seed2/observations.csv), [panel 3](results/seed3/observations.csv)
  and [panel 4](results/seed4/observations.csv).
  [Blocks](results/analysis/blocks.csv) holds action codes with blanks
  for unusable outcomes. [Actions](results/analysis/actions.csv) uses
  every individually valid response.
- [Gaps](results/analysis/gaps.csv) gives underlying stop rates.
  [Effects](results/analysis/effects.csv) reports the registered
  switches. Checked and ready columns refer to the change in each
  rate. [Backgrounds](results/analysis/backgrounds.csv) keeps the other
  three languages fixed instead of averaging. The [offline reader](results/analysis/explorer.html)
  uses these same complete-block rules. Its middle panel permits
  separate H and L selections.
- The R_min and R_max columns assign each missing S the value 0 or
  1 in the direction that minimizes or maximizes that linear contrast
  over all planned blocks, retaining valid replies in incomplete blocks.
  The matched subset has no such bounds. The omit columns give the
  range after removing each seed label in turn from the complete blocks.
  These are sensitivity diagnostics.
- [Seed resampling](results/analysis/resampling.csv) is exploratory.
  Within an order, draw 48 labels with replacement 5,000 times using
  random seed 134049, retaining every complete setting of a drawn label.
  The interval uses ranks 125 and 4,875. It describes variation under
  resampling this set of labels. It omits provider drift, translation
  uncertainty and variation across other stimuli. The same seed cannot
  guarantee the same underlying random draw.
- [Path averages](results/analysis/paths.csv) are exploratory. In each
  of the 24 possible orders of switching H, L, M and Q, add the four
  successive changes from JJJJ to EEEE. Their sum is exactly the whole
  switch. Averaging each component over paths gives an additive
  decomposition (Shapley values). The registered single-axis estimates
  weight the eight backgrounds equally instead. These are arithmetic
  comparisons of separate requests, never a claim about processing order.

## Offline reproduction

Run in this directory with Python 3.12 and the repository checkout.

```sh
python3 -B -I -S menu.py check
python3 -B -I -S -m unittest discover -s . -p 'test_*.py'
python3 -B -I -S analyze.py
python3 -B -I -S sensitivity.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The tests compare a balanced panel with the prior template, including
all 3,072 unchanged-language anchors in that panel. The analysis verifies
each public panel against its schedule and hashes. An independent check
reconstructs the action counts, main contrasts and matched order results
from the returned digits. With private journals, replay the exports using
`env -u OPENAI_API_KEY python3 -B -I -S menu.py replay`. Public hashes alone
cannot authenticate a provider. The separate live action incurs charges
for unsent IDs. No API calls are needed to read or regenerate these tables.
