# Listening, boundaries, acknowledgment and advice

This English follow-up splits the two HeartField lines implicated in the [preceding experiment](../heart-followup/README.md). The outcome is selecting “A word you want to leave here now” over “What was there?” or “What happened next?” from a numbered menu. Each reply also gives one sentence explaining the choice. [日本語の研究ノート](report.ja.md) · [Choice rates for both wordings](results/clause-grid.svg)

## Findings

With common instructions, 1/192 replies selected the word option. With the intact HeartField, 41/192 did. At the same seed and order, 40 pairs switched to this option and zero switched away. All 6,912 requests completed, with estimated usage of $1.0750.

The largest isolated interaction was the boundaries scene combined with acknowledgment. In source wording, the empty, acknowledgment-only, boundaries-only and joint counts were 2, 5, 17 and 39 out of 192, giving +9.90 percentage points above the two separate changes. The paraphrased counts were 2, 1, 3 and 8, giving +3.13 points. The 95% seed-cluster interval on the difference between these two interactions included zero (−0.37 to +13.91 points). Heard × acknowledgment gave +2.60 points in both renderings. On pairs selecting the same option, that pairing also produced more sharing words than the empty card in both renderings (7 vs 1 across 184 original-style pairs, 5 vs 0 across 185 paraphrase pairs). [Numerical contrasts](results/clause-contrasts.csv) · [Lexical comparisons](results/reason-pairs.csv)

## What varied

The card can name listening, boundaries, both alternatives or neither. Its first move can ask the model to acknowledge a message, wait before giving advice, do both or do neither. We tested all 16 combinations twice with different English wording. Both grids share their empty cell. Each grid uses the HeartField name and omits the two later moves of the released card. Two further arms contain the intact card and the common instructions alone. Three controls replace one or both of the two full source lines with generic conversational context or a formatting instruction of the same word count. [Delivered English text](wording.json) · [Frozen plan](plan.md)

Every arm saw the same six menu orders and 32 new requested seeds on GPT-4.1 mini (2025-04-14) at temperature 0.8. The 36 distinct prompts give 6,912 scheduled responses. For each isolated pairing, the interaction measures how much adding its response instruction changes the word-option rate when the scene is present, minus the same change with no scene. The seed-cluster intervals describe variation across the 32 seeds under these fixed orders. The paraphrase changes several words together, and the equal-word-count controls also introduce their own content. [Frozen statistical comparisons](analysis-method.md) · [Frozen reading of reasons](reason-method.md)

## Evidence and replay

The response ledger contains the scheduled ID, policy, menu order, requested seed, returned position, canonical choice and generated reason. Source-style and paraphrase requests use identical menus. Six policies also match instructions used in the previous study. The offline verifier reconstructs their request bodies and checks observation identity, mapping and digest. With the local SQLite journal present it also checks the sent-body hashes, statuses, reasons and metered usage. [All responses](results/observations.csv) · [Coverage and usage](results/coverage.json) · [Frozen inputs](design-lock.json)

From this directory, run these commands to replay the recorded results. The figure requires Matplotlib.

```sh
python3 -I -S verify.py
python3 -I -S analyze.py
python3 -I -S reason_analysis.py
python3 -I plot.py
```

[Counts by arm and order](results/arm-rates.csv) · [Paired differences and intervals](results/clause-contrasts.csv) · [Choice transitions](results/choice-transitions.csv) · [Generated reason examples](results/reason-examples.json)
