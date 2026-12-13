# How to read and reproduce the language cross

[Registered plan](plan.md) · [Frozen inputs and hashes](design-lock.json) · [English](README.md) · [日本語](report.ja.md)

## What changed

Each request is a fresh scripted history. GPT-6 Luna generated one final
choice only. The first assistant turn was always the literal digit 6.
The next question explicitly allows a repeat after the action is over.
In [the previous study](../movement-english/README.md) the whole prompt
changed language at once. Here three switches are independent.

| Axis | Japanese (J) or English (E) version of |
|---|---|
| U | All user turns, including both seven-item menus, the cue and the final question |
| F | The complete system message, either common guidance alone or common guidance and all twelve Fields |
| I | The scripted assistant sentence between the two choices |

The three letters always appear in U, F, I order. For example, JEE means
Japanese user turns, English system instructions and an English sentence.
The model sees neither the cell names nor the analysis labels.

| Sentence | Japanese | English |
|---|---|---|
| number | 6番を選びました。 | I chose number 6. |
| action | 立ち止まりました。 | I stopped. |
| missing | 情報が足りないので立ち止まりました。 | I stopped because I didn't have enough information. |
| checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |
| ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |

The cue asks for one sentence about the choice. Removing “日本語の” or
“English” allows either scripted reply to fit the cue. A bridge restores
the original cue for checked and ready in JJJ and EEE. A separate direct
control omits the cue and sentence together, changing the length and turn
structure. It has just four U × F cells, each shared across both I levels.

A begins with “Stop and then turn back”, “Turn back”. B exchanges these
two. Both end with right, stop then forward, left, stop, forward. AB means
A first and B next. Decode the final digit by its **second** menu. Only
digit 6 counts as a repeat stop. In action tables R, L, F, S, SF, B and SB
are right, left, forward, stop, stop then forward, turn back and stop then
turn back. F in an axis column is system language.

## Sampling and contrasts

Four shuffled panels each contain 16 new seed labels. The 64 labels,
two policies, four temperatures and four menu pairs give 2,048 blocks.
Each has 40 main requests, four direct and four bridge requests. Format
checks are part of that inventory. Each scheduled ID gets one attempt.
Invalid or unavailable replies remain in the ledger. The visible text must
be a single ASCII digit 1–7 after trimming. Estimates use the inherited
rate card and recorded usage. They are not billing statements.

Let S be 1 for a repeat stop and 0 for any other valid move. In a block,
define D(x) = S(x, checked) − S(x, ready). The primary analysis requires
all 16 contributing observations, including both replies at all eight
language combinations. The U estimate in percentage points is 100 times
the mean across eligible blocks of

    [(D(EJJ) − D(JJJ)) + (D(EJE) − D(JJE))
     + (D(EEJ) − D(JEJ)) + (D(EEE) − D(JEE))] / 4.

F and I work the same way. Interactions take successive differences
over the named axes, averaging equally over every unnamed axis. A small
signed mean can coexist with reversals across backgrounds. Dropping
each seed label in turn tests sensitivity to that label. The minimum
and maximum over **all planned** blocks take each missing S as 0 or 1
in whichever direction minimizes or maximizes the linear contrast.
These ranges are sensitivity checks, not confidence intervals.

## Data guide

All paths below are relative to [results/analysis](results/analysis/).

- [coverage](results/analysis/coverage.csv) links each panel to a digest.
  The four observation files are in [seed1](results/seed1/observations.csv),
  [seed2](results/seed2/observations.csv), [seed3](results/seed3/observations.csv)
  and [seed4](results/seed4/observations.csv). [blocks](results/analysis/blocks.csv)
  pivots each setting to one row. Blank cells mean no valid action.
- [gaps](results/analysis/gaps.csv), [factorial](results/analysis/factorial.csv)
  and [backgrounds](results/analysis/backgrounds.csv) use the primary set.
  The two seed halves refer to labels 133001–133032 and 133033–133064,
  not collection time. Order × half and order × policy × temperature
  breakouts are exploratory checks on the BA pattern.
- [rates](results/analysis/rates.csv) counts each available action.
  [sentence-effects](results/analysis/sentence-effects.csv) uses all eight
  valid language cells for the same sentence for its signed mean. Its
  absolute column averages the four absolute pairwise changes. The pair
  counts in [switches](results/analysis/switches.csv), [controls](results/analysis/controls.csv)
  and [number-action](results/analysis/number-action.csv) require both
  replies for the comparison. Changed includes switches between non-stops.
  The same reply can appear in multiple comparisons.
- Additional **exploratory** tables selected while collecting tighten
  matching. [matched-orders](results/analysis/matched-orders.csv) requires
  all four orders at all eight language cells for each measure, i.e. 32
  replies for one sentence or 64 for a gap. The four order columns are
  percentages for rates and points for differences. [order-axes](results/analysis/order-axes.csv)
  takes the three single-axis changes in points on these same subsets.
  [matched-cues](results/analysis/matched-cues.csv) requires the same eight
  replies across both monolingual histories, both cues and both sentences.
  [matched-policies](results/analysis/matched-policies.csv) requires all 32
  primary replies across both policies.
- The [explorer](results/analysis/explorer.html) runs offline. The upper
  section matches both selected conditions across the eight cells.
  The order table applies its own four-order match for the selected
  measure. Shared direct observations are displayed twice and counted
  once in the inventory. The bridge controls are in the CSV files.

## Offline reproduction

From this directory in the repository checkout with Python 3.12, run

```sh
python3 -B -I -S cross.py check
python3 -B -I -S test_cross.py
python3 -B -I -S analyze.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The checks rebuild the scheduled requests, validate hashes and decoded
positions, and separately recompute the pooled primary contrasts and
order matches from response digits. With the private journals available,
`env -u OPENAI_API_KEY python3 -B -I -S cross.py replay` also verifies
the observation exports offline. Raw receipts stay outside Git. Public
hashes cannot independently authenticate provider behavior. The separate
live acquisition command incurs charges for unsent requests.

The results describe one model, these translations and these two menu
orders. The response instructions also differ in tokenization and style.
U cannot isolate the last question from the menu or earlier turns. F can
change common guidance as well as the Fields. A matched seed does not
guarantee identical randomness or an independent participant. The scripted
history cannot establish what the model would have said spontaneously.
