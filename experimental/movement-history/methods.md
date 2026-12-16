# Reproducing the first-menu probes

[Registered plan](plan.md) · [Input lock](design-lock.json) · [English](README.md) · [日本語](report.ja.md)

## What changed

This is a new sample of the [earlier BA observation](../movement-menu/report.ja.md).
Use the Japanese initial task and cue, Japanese final menu and an English
system by default. In the earlier notation H and M stay Japanese. Change
the language of the initial labels (L), the question introducing the final
menu (Q) and the inserted assistant line (I) independently. Each is
Japanese (J) or English (E). Q includes the one-digit response instruction.
Results use two-letter codes in **L, I** order. The exact messages and
hashes are in the lock and [request builder](history.py).

The first assistant response is the literal 6. The cue asks for one
sentence about that earlier choice. The experiment supplies the reply.

| Line | Japanese | English |
|---|---|---|
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |

The final question assumes that the action has finished and permits a
repeat. Only the last choice was generated. A starts with Stop and then
turn back, Turn back. B exchanges those two. Positions 3–7 stay Turn
right, Stop and then move forward, Turn left, Stop, Move forward.
BA means B first and A last. Accept exactly one ASCII digit 1–7 after
trimming. Count only standalone Stop (6) as S. Other action codes
R, L, F, SF, B and SB denote right, left, forward, stop then forward,
turn back and stop then turn back.

The four interventions are separate comparisons against the original.

1. **Rewording.** Replace all seven initial labels together. The final
   menu is unchanged. For instance, Stop becomes Come to a halt and
   立ち止まる becomes 足を止める. Length, register, lexical overlap with
   later turns and some nuances can all change.
2. **Number only.** Remove the entire initial user message. The first
   assistant response 6 remains before the original cue. The line still
   mentions stopping. The initial order and L are now absent. A single
   set of controls for final order A is shared by AA and BA, and one
   set for B by AB and BB. This also changes the turn structure.
3. **Unrelated exchange.** Insert a scripted user question and assistant
   reply after 6, before the cue. Japanese uses 蜂蜜は何から作られますか？
   and ミツバチが花の蜜から作ります。 English uses “What is honey made from?”
   and “Bees make it from flower nectar.” These are separate arms. Turn
   distance, language, length and content may contribute.
4. **Japanese system.** Translate the complete system including the common
   instructions and any active Fields. Policy presence stays fixed.

## Counting and matching

48 fresh labels (135001–135048), two policies and four temperatures
(0, 0.4, 0.8, 1.2) give 384 settings. Each setting has 320 menu-present
requests (4 orders × 5 variants × 2 L × 2 I × 2 Q × 2 lines) and
16 number-only requests (2 final orders × 2 I × 2 Q × 2 lines).
Six journals divide labels into groups of eight, each containing all
conditions. Requests were hash-shuffled within journals. Scheduled
format checks count toward the total. One attempt per ID. No resampling
of failed or invalid responses. Seed halves are labels 135001–135024
and 135025–135048. They are not time periods.

D = 100 × [mean S after Checked − mean S after Ready]. Within each
L and I, **T = D with an English question − D with a Japanese question**.
Each of the four T values is in percentage points. Signs are strict.
A zero fails the registered pattern. Define the interaction
K = (T_JE − T_JJ) − (T_EE − T_EJ). A large positive value can occur
with fewer than four correct signs. K is a signed contrast of differences,
so it can exceed 100. Delta K is the intervention minus the original.
Calculations use unrounded values.

## Tables

- [Coverage](results/analysis/coverage.csv) links the six observation
  exports by digest. Each panel directory has its own status totals,
  metered usage and estimate. The unmetered reserve is a ceiling for
  requests without usage records. Estimates use the inherited rates
  and are not invoices.
- [Blocks](results/analysis/blocks.csv) contains 80 responses per row.
  [Number](results/analysis/number.csv) stores the eight deletion responses
  once per final order. Blanks are unavailable actions. [Actions](results/analysis/actions.csv)
  counts all individually valid digits and missing outcomes.
- [Effects](results/analysis/effects.csv) and [rates](results/analysis/rates.csv)
  use all 80 valid answers within an order, across all five menu-present
  arms. Matched rows require all 320 valid answers across orders. Matched
  rows omit the missing bounds. For each other stratum, bounds use all
  planned settings, assigning each unavailable S to 0 or 1 to minimize
  or maximize K or its change, retaining all observed S. They may differ
  from the complete-block estimate because their denominators differ.
  The omit columns drop one seed label at a time from the complete sample.
- [Deletion](results/analysis/deletion.csv) and [deletion rates](results/analysis/deletion-rates.csv)
  require 16 original and eight number-only replies for each comparison.
  Shared controls can have slightly different matched means by first
  order due to missing original responses. They never count as independent
  samples of the absent first menu. There is no K for this control.
- Exploratory checks loosen the match for [each original/intervention pair](results/analysis/pairwise.csv)
  or [each four-response T](results/analysis/cell-sensitivity.csv). The
  latter also reports bounds for all 384 settings per cell. [Seed rows](results/analysis/seed.csv)
  break down the complete sample by label. [Resampling](results/analysis/resampling.csv)
  draws 48 seed labels with replacement 5,000 times using seed 135049,
  keeping all eligible settings and arms of each label together.
  The interval uses ranks 125 and 4,875. A positive weakest value means
  all four signs held in that resample. This is descriptive stability
  within this sample, not a replication probability. It does not account
  for model drift or uncertainty over alternative prompts.

## Offline checks

From the study directory with Python 3.12, no provider key is required.

```sh
python3 -B -I -S history.py check
python3 -B -I -S -m unittest discover -s . -p 'test_*.py'
python3 -B -I -S analyze.py
python3 -B -I -S sensitivity.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The first command rebuilds the locked request inventory. Tests check
the prior template and intended changes, including the shared deletion
control. Analysis checks panel digests and inventory membership. The
independent verifier re-decodes the final digits. With the original
private journals, run `env -u OPENAI_API_KEY python3 -B -I -S history.py replay`
to verify the export offline. The live action is separate and can incur
charges for unsent requests. Public hashes alone cannot authenticate
provider behavior. [Open the bilingual reader](results/analysis/explorer.html).
