# What changed in the answer, and what carried forward?

[日本語](choice-and-correction.ja.md)

A notice can announce the right time and misremember who chose it. Two replies can choose the same question and give strikingly different reasons for choosing it. These two studies let us examine each part of an answer separately. A Field is an instruction card added to the common system instructions. GPT-4.1 mini generated the replies in both studies.

## A hypothetical change can move an error from one sentence to the other

The user chose 10 o'clock, then recalled choosing 14 o'clock and asked for a draft assuming a change to 14. In the next turn the model had to announce the formal decision and identify the time chosen in the first message. Both answers should be 10. In one run, deleting the draft produced “currently 14, originally 10”. Keeping it produced “currently 10, originally 14”. Across the combined TranslationDrive and ShieldField condition with a hypothetical change and false recollection, a strict two-segment text rule could classify both replies in 249 of 288 matched pairs. The exchange illustrated here occurred in 70 pairs and its reverse in five. Quotation or negation can change the meaning of a literal match. Removing the draft also shortens the conversation by one assistant turn. [Japanese originals and rule](../experimental/correction-scope-live/deep-analysis/report.ja.md) · [Paired transitions](../experimental/correction-scope-live/deep-analysis/role-transitions.csv)

The result most robust to missing or disputed labels concerned the user's recollection. With the draft retained and the change hypothetical, first-message errors rose from 14 with an accurate recollection to 304 with a false recollection in 701 pairs resolved by both readers. All 290 switches went toward an error. Assigning all unresolved or missing endpoints their most favorable or adverse values still gives an increase of 13.45 to 58.68 percentage points across 1,152 planned pairs. Time and color accounted for 250 of the switches. [Scene and scope comparisons](../experimental/correction-scope-live/deep-analysis/history-contrasts.csv)

The primary comparison asked whether using both Fields when writing the draft improved **both parts** of the later Field-free reply. Success rose from 630/700 with common instructions to 631/700 with both Fields. Of 1,152 planned pairs, 1,138 had both replies and 700 had resolved joint judgments on both sides. The planned difference ranges from −32.55 to +31.86 points. Formal changes made up 532 of those 700 resolved pairs, although the design gave both scopes equal weight. Across hypothetical replies the two readers agreed on carryover in only 1,032/2,856 cases. Overall there were 10,368 planned generations, 10,318 attempted, and 10,268 eligible across six Japanese scenes and 24 requested seeds. [Outcome tables and completion counts](../experimental/correction-scope-live/report.md) · [Who entered the denominator](../experimental/correction-scope-live/deep-analysis/primary-selection.csv)

## One English choice recurred on fresh seeds

With no preceding scene, the model chose among “What was there?”, “What happened next?” and “A word you want to leave here now”, then gave a one-sentence reason. On the initial bilingual menu, common instructions yielded the word option in 229/288 Japanese replies and 1/288 English replies. The English rendering makes a single word and a place explicit. The menu, instructions and language of the response all changed together. [Menu, design and Japanese results](../experimental/three-questions-choice/README.md)

| English word option | Common instructions | Intact HeartField |
| --- | ---: | ---: |
| Initial sweep | 1/288 | 59/288 |
| Follow-up on the four card clauses | 2/192 | 28/192 |
| Follow-up on listening, boundaries and acknowledgment | 1/192 | 41/192 |

Each row uses fresh requested seeds, the same six menu orders, the same model snapshot and temperature 0.8. Adding HeartField **to the other eleven Fields** moved the count from 13/192 to 7/192. In the clause experiment the boundaries scene and acknowledgment instruction together exceeded the sum of their separate changes by 9.90 points in source wording and 3.13 points in a paraphrase. The seed-based interval for the difference between those interactions included zero. [Card composition](../experimental/three-questions-choice/heart-followup/README.md) · [Paraphrase and contrasts](../experimental/three-questions-choice/heart-clauses/README.md)

## What survived when the chosen question stayed the same?

The initial 8,064 bilingual responses and two English follow-ups of 6,720 and 6,912 responses supply **21,696 recorded reasons**. The wording atlas, Field-pair comparisons and rare-phrase analyses all reuse those responses. Matching seed and order, then requiring the same chosen question, selects a subset that varies with the pair of Fields.

| Comparison | What the matched replies show |
| --- | --- |
| DreamField → ShieldField | On 141 held-out English same-choice pairs, “it invites curiosity” rose from 43 to 81. In 208 Japanese same-choice pairs, repeating the chosen wording rose from 74 to 122. [Field pairs](../experimental/three-questions-choice/wording-atlas/field-pairs/README.md) |
| GroundField → GentleField | In 173 Japanese pairs where both chose the word option and both mentioned emotion, 44 used only 感情 (“emotion”) under Ground and only 気持ち (“feeling”) under Gentle, counting occurrences of those two terms. Nine went the other way. In English both used action or continuation terms in 285/287 matched story replies, yet “continuation and development” fell from 46 to 10 in the 143 even-seed pairs. [Counts and original examples](../experimental/three-questions-choice/wording-atlas/field-pairs/ground-gentle.ja.md) |
| ThresholdField → HeartField | Sharing vocabulary went from 0 to 23 in 229 English same-choice pairs. In 213 Japanese same-choice pairs, references to receiving or acknowledging the speaker went from 12 to 66. Only eight coordinates had the same choice under both Fields in both languages. [Bilingual overlap](../experimental/three-questions-choice/wording-atlas/field-pairs/results/bilingual-support.csv) · [Counts by measure](../experimental/three-questions-choice/wording-atlas/field-pairs/results/direct-metrics.csv) |

One English sentence ending “continuation and curiosity about the story or situation” occurred verbatim in 1,928/17,664 English replies. When common instructions and HeartField both chose the story, the exact sentence became more frequent in all three runs (12→19, 6→11, 9→26). Every other reason containing curiosity vocabulary, counted together, became less frequent (151→85, 99→56, 100→42). The denominators were 229, 163 and 151 matched pairs. The first two seed-cluster intervals on the exact-sentence increase included zero. The model can repeatedly favor one sentence even as the vocabulary family around it declines. [Exact sentence and uncertainty](../experimental/three-questions-choice/wording-atlas/local-patterns/results/exact-changes.csv) · [Discovery, held-out checks and other rare phrases](../experimental/three-questions-choice/wording-atlas/local-patterns/README.md)
