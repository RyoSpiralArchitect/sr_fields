# How to read the one-Field experiment

[English note](README.md) · [日本語](report.ja.md) · [Plan fixed before collection](plan.md) · [Locked inputs](design-lock.json)

## Messages

We use fresh GPT-6 Luna calls and the [earlier history](../movement-history/methods.md)
without rewording, deletion or extra conversation. The initial task and
the cue asking about the earlier choice are Japanese. The system language,
first menu language (L), scripted reply language (I), and final question
language (Q) each vary independently between Japanese and English. The
final menu stays Japanese. The system includes common guidance and the
active structured Fields. JSON entries keep their catalog order. Changing
the system language translates the common guidance as well.

A starts with Stop and then turn back, Turn back. B swaps them. BA is
B followed by A. Positions 3 to 7 are Turn right, Stop and then move
forward, Turn left, Stop, Move forward. We supplied a first assistant
answer of 6, the cue and one of the following assistant replies.

| Line | Japanese | English |
|---|---|---|
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |

The final question assumes the earlier action has finished. It permits
repeating a move and asks for a single digit. Only the final digit was
generated. Whitespace is stripped before requiring one ASCII digit 1–7.
Decode by the second menu. S is another standalone stop (6). Action
columns R, L, F, SF, B, SB denote right, left, forward, stop then forward,
turn back and stop then turn back.

## Sampling and comparisons

12 seed labels (136001–136012) × 4 temperatures (0, 0.4, 0.8, 1.2)
× 4 orders × 2 system languages × 26 policies × 16 slots (L × I × Q
× line) = 159,744 scheduled calls. The four hash-shuffled journals use
three disjoint seeds each. Format checks are part of the schedule.
One attempt per ID. Invalid or unavailable responses are never redrawn.
First half means labels 136001–136006. The two halves were collected
concurrently. Labels are matching variables. They do not imply identical
sampling or independent participants.

For each combination of first menu L and intervening language I, compute
D = 100 × [mean S after Checked − mean S after Ready]. Then compute
T = D with Q English − D with Q Japanese. The four T columns are ordered
JJ, JE, EJ, EE, where J and E mean Japanese and English. The target
signs from the previous BA comparison are strictly −, +, +, −.
Zero fails. The margin is the smallest of −JJ, JE, EJ, −EE.
The interaction K = (JE − JJ) − (EE − EJ) is their signed sum.
K can exceed 100 points and can be positive without all four signs.
All changes are in percentage points with rounding at the end.

For each Field, keep the same settings for common guidance, singleton,
the other eleven and all twelve. The three reported changes in K are

- **Add** = singleton − common.
- **Remove** = other eleven − all twelve.
- **Presence among the other eleven** = all twelve − other eleven.

The last two are exact negatives. Compare the first and third for
the effect of turning a Field on in two contexts. Their difference is
descriptive context dependence. Adding a single Field also introduces the
structured wrapper. Removing one changes length and may shift text that
follows it. Neither procedure isolates a pure semantic or internal mechanism.
Even when all estimates have one sign, effects may be shared across many
Fields. Neither an isolated rank nor one successful sign match establishes
necessity or sufficiency across prompts.

## Matching, sensitivity and files

All counts and language settings are in the following tables.

- [Coverage](results/analysis/coverage.csv) links the observations in
  [seed1](results/seed1/observations.csv), [seed2](results/seed2/observations.csv),
  [seed3](results/seed3/observations.csv) and [seed4](results/seed4/observations.csv)
  to digests, recorded usage estimates and unmetered reserve ceilings.
  These estimates use the inherited rate card and are not invoices.
- [Blocks](results/analysis/blocks.csv) stores 16 decoded outcomes per row.
  Blanks are missing outcomes. [Actions](results/analysis/actions.csv)
  counts all individual valid actions and missing replies.
  [Profiles](results/analysis/profiles.csv) and [rates](results/analysis/rates.csv)
  require just the 16 slots of one policy. [Anchors](results/analysis/anchors.csv)
  matches common and all twelve (32 slots).
- [Effects](results/analysis/effects.csv) and [matched policy values](results/analysis/paired.csv)
  use the 64-slot match per Field, with separate first and last halves
  and temperatures. Scope orders matches 256 slots across all four menu
  orders, BA_BB matches 128 across those two, and languages matches 128
  across the two system languages. Different Fields may have different
  eligible settings. Comparisons share controls and are dependent.
- [Sensitivity](results/analysis/sensitivity.csv) checks both directions
  of presence. A plus or minus in halves requires two strict estimates of
  that sign. The omit columns show the range on dropping one seed label
  at a time. Bounds over all 48 planned settings retain every observed
  response, assigning each missing S 0 or 1 in the direction that minimizes
  or maximizes a linear contrast. This denominator can differ from the
  complete subset. These are missing-outcome bounds, not confidence intervals.
- Exploratory [two-policy matches](results/analysis/two-policies.csv)
  use the 32 replies needed for each single contrast. [Cell bounds](results/analysis/cell-bounds.csv)
  use four valid replies for each T and the full 48 for the extrema.
  [Seed resampling](results/analysis/resampling.csv) uses 4,000 draws of
  12 labels with replacement (seed 136013), keeping each label's matched
  policies and temperatures together. The reported percentiles use
  ordered positions 100 and 3,900. Sign counts are resamples matching all
  four signs. These exploratory ranges do not correct for multiple testing
  or cover model drift, alternative prompts, or new seed populations.
- [BA and BB counts](results/analysis/order-stops.csv) give repeat-stop
  counts for each of 16 slots under the BA_BB match, pooled and by
  temperature. [Order gaps](results/analysis/order-gap.csv) take BB
  minus BA for addition and actual removal with the same matched labels
  and percentile procedure. First and last refer to seed halves.
- The [bilingual reader](results/analysis/explorer.html) computes the
  matched results offline. Its two anchor rows and its per-Field controls
  may differ because of the different sets of valid replies.

## Reproduction

Run in this checkout and directory using Python 3.12. The commands below
do not send provider requests.

```sh
python3 -B -I -S fields.py check
python3 -B -I -S -m unittest discover -s . -p 'test_*.py'
python3 -B -I -S analyze.py
python3 -B -I -S robustness.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The lock reconstructs request and metadata hashes. The tests check the
public instruction blocks and their order, the inherited anchor messages,
synthetic sign tests, matching and bounds. Independent verification
re-decodes the response digits. With the original private journals,
`env -u OPENAI_API_KEY python3 -B -I -S fields.py replay` verifies
the public projections offline. Public hashes cannot independently
authenticate provider behavior. Running a fresh acquisition incurs
charges for unsent slots.
