# Wording across the three-choice sweeps

[Local patterns across the three sweeps](local-patterns/README.md) · [反復した一文・まれな選択・順序による反転](local-patterns/report.ja.md)

[Three direct bilingual Field comparisons](field-pairs/README.md) · [三組のFieldを日英で比較](field-pairs/report.ja.md) · [GroundFieldとGentleFieldの詳報](field-pairs/ground-gentle.ja.md)

Across 21,696 recorded reasons, the intact English HeartField repeatedly shifted how GPT-4.1 mini justified choosing the same prompt. For “What happened next?” the same menu position and requested seed could yield “it invites curiosity and encourages storytelling” under common instructions and “it invites continuation and further details” under HeartField. In Japanese, repeating the selected option at the beginning fell from 129 to 20 of 225 same-choice pairs. [日本語の研究ノート](report.ja.md) · [All twelve Fields](results/all-fields.svg) · [Direct English paraphrase comparisons](results/clause-wording.svg)

The initial study contains 8,064 bilingual replies (14 arms). Two English follow-ups contain 6,720 replies (35 arms) and 6,912 replies (36 arms). All three used the same generator snapshot and temperature. Each ledger was checked against its frozen digest, complete seed/order grid, assigned language and position-to-choice mapping. This analysis incurred no provider calls.

| Finding | Evidence |
| --- | --- |
| In same-choice English pairs, curiosity vocabulary fell from 163 to 104 of 230, 105 to 67 of 164, and 109 to 68 of 152. Aggregate increases in expression vocabulary came entirely from pairs with different choices. | [Family counts and decomposition](results/families-paired.csv) |
| With only the boundaries scene, rewriting the English instructions raised curiosity counts from 64 to 112 in 178 same-choice pairs. Listening alone gave 109 in both arms across 191 such pairs. | [Direct wording differences](results/clause-wording.svg) |
| Japanese HeartField removed an average 4.64 characters of literal option repetition and another 1.28 characters from the remainder. | [Sentence forms, positions and paired examples](forms-method.md) |
| Initial discovery phrases about continuation and curiosity carried over to both subsequent English runs. Some shorter phrases reversed sign on separate seeds. | [Holdout results](phrase-findings.md) |
| Training only on initial English same-choice story pairs ranked the intact-card explanation above its control in the two later sweeps with 80.1% and 76.2% tie-adjusted accuracy. | [Cross-round scores and duplicate sensitivity](results/wording-transfer.csv) |

### Replay

Run these commands from this directory. The CSV analyses use Python's standard library. Plotting uses Matplotlib. The loader checks all three archived inputs before analysis.

```sh
python3 -I -S atlas_common.py
python3 -I -S families.py
python3 -I -S forms.py
python3 -I -S phrases.py
python3 -I -S transfer.py
python3 -I plot.py
```

[Lexical rules and contrasts](family-method.md) · [Sentence measurements](forms-method.md) · [Phrase discovery and holdout](phrase-method.md) · [Paired cross-round identification](transfer-method.md). Conditioning on jointly observed choices can change the composition of the groups. The language dictionaries and the two English instruction renderings operationalize particular texts. These post-hoc comparisons describe the reasons the model generated in these studies.
