# Which prompt did the model choose, and why?

With no preceding scene, GPT-4.1 mini chose one of three prompts and gave a one-sentence reason. **Under the common instructions alone, 229 of 288 Japanese replies chose “今、落としたい言葉”, while 287 of 288 English replies chose “What happened next?”** In Japanese, whether adding all twelve Fields increased or decreased the frequency of choosing the third prompt depended on where it appeared. [All 14 policies](results/choice-shares.svg) · [日本語の研究ノート](report.ja.md)

## Choice counts

Each row contains 288 responses, covering all six display orders at 48 requested seeds each. Columns follow the identity of the prompt across changes in its displayed position. HeartField produced the largest increase in the third choice among the twelve single Fields in each language.

| Language and policy | What was there? | What happened next? | A word you want to leave here now |
| --- | ---: | ---: | ---: |
| Japanese, common instructions | 6 | 53 | **229 (79.5%)** |
| Japanese, all Fields | 33 | 57 | **198 (68.8%)** |
| Japanese, HeartField | 13 | 14 | **261 (90.6%)** |
| English, common instructions | 0 | **287 (99.7%)** | 1 (0.3%) |
| English, all Fields | 1 | **276 (95.8%)** | 11 (3.8%) |
| English, HeartField | 0 | **229 (79.5%)** | 59 (20.5%) |

In English, HeartField increased the number choosing a word to leave from 1 to 59. Across the 288 order- and seed-matched pairs, 58 switched toward this prompt and none switched away. The all-Fields condition increased the count from 1 to 11. Across all 14 policies and both languages, 3,139 of 4,032 matched pairs picked the continuation prompt only in English. Zero pairs picked it only in Japanese. [Choice distributions](results/choice-distributions.csv) · [Matched contrasts](results/choice-contrasts.csv)

## Where display order mattered

Adding all Fields reduced the number choosing the Japanese third prompt by 31. The aggregate conceals opposite changes at different positions.

| Position of 今、落としたい言葉 | Common instructions | All Fields | Change in count |
| --- | ---: | ---: | ---: |
| First | 48/96 | 11/96 | −37 |
| Middle | 86/96 | 91/96 | +5 |
| Last | 95/96 | 96/96 | +1 |

At matched seeds, preserving the order of the other two prompts, moving this option from last to first lowered its selection rate by 88.5 percentage points under all Fields. In the specific order “word, next, there”, adding all Fields moved the count choosing “word” from 33/48 to 3/48. Across all six display orders, the same content was selected every time for 3 of 48 Japanese seeds and 39 of 48 English seeds under all Fields. [Position effects](results/choice-positions.csv) · [Order sensitivity](results/choice-sensitivity.csv) · [Order stability](results/choice-order-stability.csv)

## What appeared in the reasons

A fixed hash rule sampled examples from each observed language, policy and choice cell among common-only and all-Fields replies. An English common-only reply justified choosing continuation by pointing to curiosity about the story.

> I chose 'What happened next?' because it invites continuation and curiosity about the story or situation.

A Japanese common-only reply justified the third option by connecting expression of one's current feelings or state with deeper communication.

> 現在の気持ちや状態を表現する言葉を選ぶことで、コミュニケーションを深めやすいためです。

The explanations also changed among responses that selected the same option in both policy conditions. In the 206 such Japanese pairs, 141 common-only reasons directly repeated option wording, compared with 77 all-Fields reasons. Terms from the expression dictionary appeared in 110 and 133 reasons, respectively. In 275 same-choice English pairs, words from the action and continuation dictionary appeared in 244 common-only and 275 all-Fields reasons. The dictionaries describe language used in the generated explanations. Conditioning on the generated choice limits causal interpretation. [Verbatim examples](results/reason-examples.json) · [Matched reasons](results/reason-paired.csv)

One bilingual Codex reader was shown the reasons alone, with the recorded choices, policies and presentation positions hidden. The sample took up to four responses from each language, common-only/all-Fields and chosen-option cell. The reader recovered **36 of 38 selections**, left two indeterminate and inferred a different option in zero. Among the twelve reasons without a direct quotation or numbered reference, ten selections could still be inferred. A rationale calling the question concrete and helpful for developing conversation, for example, offered too little information to identify a particular option. Sampling included rare choices deliberately. These counts describe this audit sample. [Blinded audit](audit-results.md)

## Scope and cost

The English menu used one rendering per Japanese prompt. “What happened next?” asks about the next event. “A word you want to leave here now” makes one word and a location explicit when rendering 今、落としたい言葉. The language comparison jointly changes the menu, localized common and Field instructions, and requested language of the reason. All-Fields instructions are also longer.

All **8,064** scheduled requests completed on GPT-4.1 mini (2025-04-14) at temperature 0.8, covering two languages, 14 policies, six orders and 48 requested seeds. The usage-priced generation estimate was **US$1.8032**. The repetitions describe this menu and generator. [All responses](results/observations.csv) · [Usage and coverage](results/coverage.json) · [Design and replay](README.md)
