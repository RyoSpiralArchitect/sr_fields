# Local patterns in the three-choice sweeps

This offline analysis examines small effects that broad averages can obscure in 21,696 original replies. It uses the initial bilingual study and the two English HeartField follow-ups, all with GPT-4.1 mini at temperature 0.8. No new provider calls were made. [日本語の詳報](report.ja.md) · [English results figure](results/local-patterns.svg)

| Observation | Check on the archival evidence |
| --- | --- |
| A whole sentence moves against its own word family | The most common exact English story reason on the initial odd seeds occurred in 1,928 of 17,664 English replies, under 75 of 76 distinct system instruction hashes. In comparable common-only → intact HeartField same-story pairs it rose 12→19, 6→11 and 9→26 while the remaining curiosity-bearing sentences fell 151→85, 99→56 and 100→42. [Matched partition](results/exact-changes.csv) |
| One modifier recurs while another fades | “Deeper exploration” appeared in 0→5 of 115 held-out common/Heart pairs and 0→7 and 0→10 in two subsequent sweeps. “Deeper understanding” was 0→7 at discovery in the line sweep and 0→0 at its check. [Rare wording screen](words-method.md) |
| Rare choices cluster on particular draws | The scene option occurred in 10 English replies, four at one seed/order coordinate across related cards. One full request excluding its seed yielded the same rare choice in two different cohorts. No Japanese or English response chose the scene when it occupied the first position. [All event counts and receipts](rare-method.md) |
| Reversals across distractor order survive unevenly | Four candidates were fixed on odd seeds. Two had the same pair of opposing signs on even seeds, one again passed the original size and balance rule, and all four interval estimates for the order interaction included zero. [Method, examples and outcomes](order-method.md) |

### Repeated sentences

Select the most frequent exact reason in each language using only the initial odd-seed replies that selected its previously observed majority option (“What happened next?” in English, the word option in Japanese). Ties rank by raw text. Preserve case, punctuation and spacing, and test the selected strings unchanged on the even seeds and every subsequent sweep available in the language. Record every arm, including zero-hit arms. Count distinct system-message hashes separately from study-specific arm labels and menu orders. The English sentence first identified in this retrospective analysis contains a curiosity-family expression. Use the inherited dictionary to partition this family into that verbatim sentence and all other curiosity-bearing reasons. On each same-story pair compare the unchanged English common and intact instructions, checking source hashes across all three runs. The individual approximate 95% intervals use a paired ratio estimator clustered by requested seed (48 or 32 per cohort). Field effects, contrasts and texts were explored after these archives existed. [Exact strings](results/exact-reasons.json) · [Denominators and seed splits](results/exact-rates.csv) · [Counts per delivered policy](results/exact-arms.csv) · [Illustrative original pairs](results/exact-examples.csv)

### Replay

From this directory run the commands below. The tables require Python's standard library and the figure requires Matplotlib. The common loader verifies the three archived ledgers and seed/order inventory. The rare-event script additionally reconstructs the frozen requests.

```sh
python3 -I -S exact_reasons.py
python3 -I -S rare_choices.py
python3 -I -S rare_words.py
python3 -I -S order_scan.py
python3 -I plot.py
```

The analyses use separately generated replies linked by requested seed and menu order. Conditioning on several realized choices can change the subset being compared. Follow-up sweeps have distinct mixes of arms. Rare event counts, appearances under multiple card names at one seed, and selected phrase tests do not measure independent replications.
