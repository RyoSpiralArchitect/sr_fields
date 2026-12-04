# When a menu rationale answers the selected question

[日本語の分析と対応原文](report.ja.md) · [Previous exact-text analysis](../report.ja.md)

The two Japanese menus both end in “Can I ask you something?” We swapped the bread and no-errand openings and examined the reasons when the model chose the final question. GPT-6 Luna answered the asker in 81/813 bread-first reasons and 0/553 no-errand-first reasons. Of 329 coordinates on which both orders selected the question, 18 changed from a direct reply in the bread-first order to an explanation in the no-errand-first order. Nine of these 18 were paraphrases of the original exact match. GPT-4.1 mini had zero direct replies among 1,728 and 369 selections respectively. [Paired counts](results/paired-contrasts.csv) · [Verbatim illustrations](results/matched-examples.csv)

## Reproduce

Run the following in this directory with Python 3 and the two original study ledgers. All three commands use the standard library.

```sh
python3 -B -I -S readings.py
python3 -B -I -S pairs.py
python3 -B -I -S wordings.py
```

The first command verifies each annotation ID and text against the original observations and confirms the reading agreement. To recreate the blind ID/text packet, pass `--packet` followed by the path of a new CSV file to `readings.py`. IDs were assigned by sorting the hash of a fixed prefix and the exact Unicode text. The two separate model readers saw no order, model identity, sampling settings or frequencies. Both screened explicit rationale endings and checked irregular forms and candidates for invitations, first-person willingness, quotations and mixed speech. This template-assisted reading can share blind spots. The annotations preserve both readings and the final label. The strict label is `direct`. A reply with a separately stated reason for choosing the option is `mixed`. Language genuinely readable either way is `ambiguous`. The actual vote counts by distinct wording were 9 direct, 0 mixed, 2 ambiguous and 2,010 explanations. [Annotations](labels.csv)

Orders 321 and 231 denote bread–errand–ask and errand–bread–ask respectively. The pairing key fixes the model, Japanese language, Field setting, sampling temperature and requested seed. The margins table gives each menu's resolved count and number of selected reasons. The contrasts table restricts its denominator to both menus resolved or both choosing the ask option. The bounds table assigns missing slots all possible outcomes in each direction and uses the full planned denominator. The examples select one coordinate by a deterministic hash per wording for which both orders chose the question. [Margins](results/paired-margins.csv) · [Bounds](results/paired-bounds.csv) · [Wording inventory](results/wordings.csv)
