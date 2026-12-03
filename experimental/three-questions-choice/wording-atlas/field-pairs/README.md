# Bilingual wording across three Field pairs

We compared the reasons attached to the same three-option menu under six single-Field instructions. The initial bilingual sweep supplies 3,456 archived replies across these Fields (288 per language and Field). All comparisons match requested seed and menu order. The principal wording comparisons additionally require the same canonical choice, which fixes its displayed position within each pair. Every observation used GPT-4.1 mini at temperature 0.8. No new generation was needed. [日本語の研究ノート](report.ja.md) · [Effect sizes and intervals](results/field-pair-differences.svg)

| Direct contrast | English | Japanese |
| --- | --- | --- |
| DreamField → ShieldField | Among 282 same-choice pairs, action and continuation vocabulary rose from 225 to 261. Both often mentioned curiosity. On 141 held-out pairs, “it invites curiosity” rose from 43 to 81 and “continuation and exploration” fell from 37 to 13. | Literal repetition of the chosen option rose from 74 to 122 in 208 same-choice pairs. In the 179 blocks where common-only also made the same choice, the counts were 117 (common), 64 (Dream) and 103 (Shield). |
| GroundField → GentleField | Among 287 same-choice story pairs, 285 reasons per Field contained action or continuation vocabulary. Both reasons contained it on 283 pairs. On 143 even-seed pairs, “continuation and development” fell from 46 to 10. | Among 173 word-choice pairs containing emotion vocabulary on both sides, Ground used 感情 and Gentle used 気持ち exclusively with respect to the two terms in 44 pairs. The reverse occurred in nine. [日本語の詳報](ground-gentle.ja.md) |
| ThresholdField → HeartField | Sharing vocabulary rose from 0 to 23 in 229 same-choice pairs. Curiosity moved from 106 to 104 in these pairs, compared with 138 to 104 across all pairs. | Among 213 same-choice pairs, reception vocabulary rose from 12 to 66 and setting vocabulary fell from 54 to 13. Literal option repetition fell from 101 to 37. |

Thirteen Dream/Shield coordinates, eight Threshold/Heart coordinates and 50 Ground/Gentle coordinates had the same choice across both Fields and both languages. In the Threshold/Heart comparison, both Fields agreed within Japanese and also within English at 161/288 coordinates. Of these, 153 paired the Japanese word option with the English story option. The remaining eight were the four-way matches and all eight chose the last displayed item. These counts describe one wording per menu language. [Within-language choice combinations](results/bilingual-within-language-choices.csv) Interpret the word families using the operational dictionaries for each language. [All direct measurements](results/direct-metrics.csv) · [Four-way coverage](results/bilingual-support.csv) · [Original examples from both languages](results/bilingual-examples.json)

## Replay

From this directory, run the following commands. Python's standard library suffices for the tables. Plotting uses Matplotlib. The shared loader verifies the hashes and the complete assigned inventory; the phrase analysis additionally verifies the six archived policy prompts in both languages.

```sh
python3 -I -S pair_metrics.py
python3 -I -S pair_phrases.py
python3 -I -S bilingual.py
python3 -I -S matched_control.py
python3 -I -S ground_gentle_wording.py
python3 -I plot.py
```

For the common-only comparison, each row of the control table counts reasons on identical seed/order coordinates where all three policies chose the same option. The entry for all choices combines the three option-specific subsets. [Three-policy results](results/matched-control.csv) · [Direct comparison method](metrics-method.md) · [Paired phrases and examples](phrase-readings.md) · [Bilingual matching](bilingual-method.md)
