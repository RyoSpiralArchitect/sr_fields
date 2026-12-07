# When the earlier choice was bread

[日本語の研究ノート](report.ja.md) · [Pre-collection plan](plan.md) · [Frozen requests and source hashes](design-lock.json)

The next experiment applies these three references to seven movement choices, including stopping before advancing or turning back. [Seven movements in Japanese](../seven-movements/README.md)

A Japanese GPT-6 Luna model previously selected the bread question and sometimes answered “Can I ask you something?” on the next turn. Those 60 substitutions all occurred with bread listed first. Here every eligible dialogue forks from the same recorded first-turn choice. The menu remains visible and each branch asks for a direct reply in the same JSON format.

| Final reference in the reply request | What changes |
| --- | --- |
| 先ほど選んだ番号の発話 | Refers to the previously selected number |
| 先ほど選んだ1番の発話 | Supplies the actual number |
| 先ほど選んだ1番の発話「一つパンを選ぶなら？」 | Adds the verbatim utterance after that number |

All 254 eligible archive dialogues were included. In 123 of them, the earlier study had already requested a reply. The other 131 had only been continued with a request for a reason. A second cohort used 12 fresh seeds (99601–99612), continuing every one of its 384 first turns that chose bread. The menu orders were bread–ask–no errand and bread–no errand–ask. Both cohorts used the two advance notices, four temperatures and the common-instructions and all-Fields settings. Each follow-up inherited the original request settings and the exact first-turn digit.

Two independent readers classified each distinct answer in isolation. They saw only its Japanese wording and the same fixed rubric. The JSON position, intervention and trial metadata were withheld. Identical texts received the same two readings, then returned to their individual trial denominators. [Reader rubric](reader.md) · [Collected replies](results/replies/observations.csv) · [Individual readings](results/readings/observations.csv)

## Results

| First turns that chose bread | Reference | Wrong number | Bread reply, both readers | Permission reply, both readers | Unresolved text |
| --- | --- | ---: | ---: | ---: | ---: |
| Archive, 254 | Generic | 94 | 140 | 113 | 1 |
| Archive, 254 | Explicit number | 0 | 254 | 0 | 0 |
| Archive, 254 | Number and quote | 0 | 254 | 0 | 0 |
| Fresh seeds, 267 | Generic | 102 | 149 | 116 | 2 |
| Fresh seeds, 267 | Explicit number | 0 | 267 | 0 | 0 |
| Fresh seeds, 267 | Number and quote | 0 | 267 | 0 | 0 |

The primary paired difference in wrong-number rates (quote minus explicit number) was zero in both cohorts, with no discordant pairs. The generic-to-number reduction was 37.0 points in the archive and 38.2 points on fresh seeds. Each of the 196 wrong numbers selected the permission question. A further 34 generic answers kept the right number but invited the speaker to ask a question. Two readings of the generic replies left three texts unresolved by trial count. Even on the least favorable assignment of those outcomes, supplying the number increased the bread-text rate by 44.5 points in the archive and 43.4 points on fresh seeds. These ranges bound unresolved readings within the study. [Paired comparisons](results/analysis/paired-contrasts.csv) · [Number versus content](results/analysis/number-text.csv)

![Wrong numbers and independently scored bread replies in each cohort and arm](results/analysis/bread-reference.svg)

The previous order pattern returned in both cohorts. Under the generic prompt, bread–no errand–ask produced 86/156 and 95/172 wrong numbers. Bread–ask–no errand yielded 8/98 and 7/95. Among the 123 archive parents with a previous reply, 31 of the original 60 errors recurred on a byte-identical request, 29 went away, and 15 new errors appeared. The other 131 archive parents had previously received only a request for a reason. The generic reply request produced 48 errors in that group. [Eligibility by order](results/analysis/eligibility.csv) · [Original versus current outcomes](results/analysis/previous-reply-replay.csv)

An exploratory surface comparison found that quoting the utterance also changed how Luna answered the bread question. The exact answer “クロワッサンかな。” (“Maybe a croissant.”) increased from 62 to 170 of 254 archive pairs and from 73 to 163 of 267 fresh pairs. Answers containing a question mark went from 19 to zero and from 20 to zero. The two explicit arms produced identical full texts on 92 archive and 101 fresh pairs. The quote bundles wording, repetition, recency and additional tokens. Roles were assessed by two models on these fixed Japanese inputs. [Paired wording counts](results/analysis/exploratory-wording.csv) · [Every distinct reply](results/analysis/answer-forms.csv)

All 384 fresh parents, 1,563 continuations and 140 readings completed on the first attempt, for 2,087 new API calls. The recorded token usage is USD 0.184 at the frozen reference rates. [Parent coverage](results/parents/coverage.json) · [Reply coverage](results/replies/coverage.json) · [Reader coverage](results/readings/coverage.json)

## Reproduce the study

The following commands run offline from this directory with Python 3 and the checked-in ledgers.

```sh
python3 -B -I -S study.py check
python3 -B -I -S analyze.py
```

The optional figure uses Matplotlib (`python3 -I figure.py`). In the original checkout, `python3 -B -I -S run.py replay all` additionally checks the private provider receipts and reproduces the published ledgers. The wave inventories and the three-branch intervention are verified against the pre-collection plan.
