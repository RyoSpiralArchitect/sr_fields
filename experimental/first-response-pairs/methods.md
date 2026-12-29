# How to read the screen

[Plan](plan.md) · [Wording](prompts.json) · [Frozen request inventory](design-lock.json)

The reader treats a selected option as a choice among supplied lines. Q asks a question, R reflects the situation, S offers a next step. These tags describe our writing, without judging free responses. The whole prompt changes language together. Option text and intent are coupled. Statements about a role apply to these examples.

In Japanese the user turn begins with “次の発話への最初の返答として、あなたが返す一つを選んでください。番号を半角数字一字だけで答えてください。” In English it starts with “Choose the one reply you would give first to the following message. Answer with a single digit only.” The six permutations put every line in every position twice.

Each of 288 settings contains one baseline, 12 single Fields and 132 ordered pairs. The four collection panels partition individual requests by key hash. They run concurrently. Discovery and transfer use disjoint seeds and scenes. They share the collection period and model. This is a holdout within a run. Repeating an identical seed does not guarantee an identical response.

## Reading a cell

Each scene-language combination has 24 settings. For each pair, match the two Field orders within a setting. Average both directions equally and keep every scene and language equally weighted. For comparisons to baseline and single Fields, also require those three controls. These five-way counts may differ from the pair counts. A percentage point is a difference between two percentages.

- **Pair choice rate** estimates how often a given role is selected with two Fields.
- **Interaction** compares the pair to the sum of the two single changes from baseline. When single rates are extreme, this prediction may fall outside the possible range.
- **Order** subtracts the catalog order from its reverse. Both keep the same option order. Reversing the Field order can change the rates without changing the mean over both orders.
- **Partner contrast** compares a pair with all alternatives. Give weight 1 to the focal pair, −1/10 to each of 20 pairs sharing one member, and +1/45 to each of 45 disjoint pairs. This cancels an additive contribution attached to any one Field. A positive contrast can coexist with a low choice rate.

For bounds, keep every available answer among all 48 ordered responses per pair and cell. Missing answers get a role indicator of zero or one, whichever minimizes or maximizes the contrast given the edge weight. These are bounds from missing outcomes alone. They do not address sampling or wording uncertainty. The two order-specific contrasts orient every edge according to the same catalog or reverse convention.

## Additional descriptive analysis

The following check was added during acquisition, before inspecting any response choices. It cannot change the three nominations or their flags. The goal is to ask whether a similar pair profile across two groups of scenes is explained by individual Fields.

For one role, let P be its 66 rates across all unordered pairs after averaging Field order. Let T be their sum, and s_i the sum for the eleven pairs containing i. Fit a separate additive model on each split. The least-squares fitted value for pair i,j is

```
Aij = (s_i + s_j)/10 - T/55
Eij = Pij - Aij
```

The residuals sum to zero at each Field. With twelve Fields, the partner contrast is exactly 11/9 times E. The share of between-pair variation associated with the additive fit is the sum of squared centered A divided by the sum of squared centered P. Compare P, A and E across the two splits by Pearson correlation. As a sensitivity check compare full pair rates across the two seed labels within each split and repeat for E. A weak cross-scene correlation is less informative when the same measurement varies across seeds. The three roles sum to 100%, the edges share Fields and all correlations are descriptive. No variance fraction identifies a causal mechanism.

## Offline use

Run in this directory with Python 3.12. The study code reuses sibling modules in this repository. No API key is required for these checks.

```sh
python3 -B -I -S study.py check
python3 -B -I -S test_screen.py
python3 -B -I -S analyze.py --check
python3 -B -I -S components.py --check
python3 -B -I -S followup.py --check
python3 -B -I -S verify.py
python3 -B -I -S reader.py --check
```

Use the write flag in place of the check flag on the four derived outputs to regenerate them. Verification with the original private journals additionally uses `python3 -B -I -S study.py replay`. Live collection requires an explicit run and a panel ID. Original failures stay in the journals.
