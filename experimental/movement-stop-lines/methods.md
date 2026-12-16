# Rebuilding the stop-sentence experiment

The [pre-run plan](plan.md) and [lock](design-lock.json) specify the actual
sentences, prompts, seeds, request inventory and format checks. The
[previous study](../movement-next/README.md) supplies the canonical first
and next questions, model settings and the baseline and all-Field instructions.

## Offline commands

Run inside this directory with Python 3.12 and the standard library.

```sh
python3 -B -I -S sweep.py check
python3 -B -I -S test_sweep.py
python3 -B -I -S summarize.py
python3 -B -I -S diagnostics.py
python3 -B -I -S explorer.py
```

Only with the original private journal, use
`env -u OPENAI_API_KEY python3 -B -I -S sweep.py replay` to verify the
byte-identical projection of original receipts. The offline public analysis
checks the observation hash, design, inventory, block mapping and digit
decoding. It cannot independently authenticate responses. The live entry
point `sweep.py run` skips a sealed matching wave. On a fresh, empty study it
would use the inherited single-attempt scheduler and incur API charges.

## Reading the tables

- [Observations](results/next/observations.csv) hold every scheduled ID,
  status, position digit, canonical action ID and returned text.
  [Coverage](results/next/coverage.json) records hashes and estimated usage.
  An invalid response blocks only comparisons requiring that particular row.
- [Blocks](results/analysis/blocks.csv) has one row per policy, temperature,
  seed, and pair of menu orders. Columns hold the six responses. Blanks
  mean invalid or missing. R, L, F, S, SF, B and SB mean turn right, turn left,
  move forward, stop, stop then proceed, return, and stop then return.
  Only S counts as a repeat stop. Only F counts as plain forward. A menu
  pair such as BA means initial B and final A. Both use 6 for S and 7 for F.
  The letter B in an action column means return.
- [Rates](results/analysis/rates.csv) uses all valid rows per group. Same
  pools AA with BB. Swap pools AB with BA. Pooled includes all four. Rows
  across these totals and strata overlap. Early and late refer to seed label
  halves and do not indicate dispatch time.
- [Paired](results/analysis/paired.csv) uses only complete pairs within the
  same block. All changes are after minus before in percentage points. Gain
  and loss count moves into and out of S. Changed counts all disagreements.
  Primary comparisons are marked. Additional pairs, menu-specific breakdowns
  and interactions are descriptive. Omit ranges drop one seed label across
  settings at a time. These are stability checks, not confidence intervals.
- [Flows](results/analysis/flows.csv) shows all observed paired switches.
  [Profiles](results/analysis/profiles.csv) counts complete five-sentence
  response patterns without requiring the direct control.
- [Orders](results/analysis/orders.csv) compares A to B while holding the
  other menu constant, restricted to complete quartets for each condition.
  [Crossed](results/analysis/crossed.csv) compares the same sentence contrast
  under two menu pairs using settings valid in all four cells. Its last
  column subtracts the first menu contrast from the second.
- [Bounds](results/analysis/bounds.csv) gives the smallest and largest possible
  differences in S rates over *all planned blocks*, letting each missing outcome
  independently count as a stop or a different action. These sensitivity
  checks were added during collection.
- [Explorer](results/analysis/explorer.html) runs locally in a browser.
  Its chart and paired comparison follow all four filters. The order table
  always shows all four menu pairs while honoring the other filters.

The first choice and every inserted sentence were scripted assistant turns.
The direct control omits the common follow-up request and its answer. A
contrast against it includes conversation length and turn structure.
Changing the inserted answer among the five sentences preserves turn count
but changes multiple properties of the text. Model-written explanations,
internal beliefs and real-world movement were not measured.

[Direction reversal](results/analysis/reversal.csv) follows up an exploratory
pattern noticed during collection. For each policy, temperature and seed it
requires four valid answers across number and action sentences under AB and BA.
Each difference is action minus number in repeat-stop percentage points.
The interaction is AB minus BA. The last two columns count settings that
individually switch both ways in the aggregate direction or its opposite.
The same observations suggested and quantified the pattern. Splitting the
seed labels is an internal stability check.

[All menus](results/analysis/all-menus.csv) extends the reversal check to
the common subset with valid number and action answers in AA, AB, BA and BB.
The last panel of the explorer recomputes this stricter subset after filtering
on policy, temperature and seed range.
