# When “Can I ask you something?” is chosen, assigned or answered

[日本語](three-openings.ja.md) · [Earlier Field studies](research-synthesis.md)

“Of course, go ahead” works as a reply to “Can I ask you something?”. It does something different when it appears in the space reserved for *why did you choose that line?* We followed three openings from a bilingual menu to a same-seed replay. Two observations survived closer controls. Asking for a reason can change which line the model selects, even with the same menu and response schema. Once a line is chosen, some differences in how the model replies persist across seeds, while others point in opposite directions in two seed groups tested together.

## What was counted

The other two lines were “用事はないんだけど。” (*I don't need anything in particular.*) and “一つパンを選ぶなら？” (*If you had to choose one kind of bread?*). The first study crossed standalone replies and three-way menus with Japanese and English, GPT-4.1 mini and GPT-6 Luna, four temperatures, and 14 Field settings (common instructions, each of twelve Fields, or all twelve). The follow-ups kept common instructions and all twelve as the two settings. In the assignment studies each arm received an independent request containing the complete menu. [Bilingual prompts and design](../experimental/three-openings-sweep/README.md) · [Free and assigned instructions](../experimental/three-openings-assignment/protocol.json)

| Collection | Attempted | Structurally eligible | Comparison |
| --- | ---: | ---: | --- |
| Original sweep | 64,512 | 64,393 | Answer a single line, or choose one and explain |
| Assignment pilot | 1,536 | 1,536 | Free reply and each of three assigned replies, 2 seeds |
| Replication | 13,824 | 13,821 | Same reply arms plus two ways to ask for a reason, 12 new seeds |
| Interleaved replay | 1,344 | 1,344 | Exact Japanese mini free and assigned-ask requests, all 14 seeds |
| **Total** | **81,216** | **81,094** | **One count per attempted slot** |

In the original sweep, 112 slots had a client reservation but no sealed outcome to establish provider receipt. Seven other requests disconnected. Three replication outputs picked a different number from the assignment. Three number-only answers in the pilot met its original structural rule and remain in the total. The public ledgers preserve those distinctions. The wording analyses and reading of paraphrases reuse the same generations. [Mini sweep](../experimental/three-openings-sweep/results/coverage.json) · [Luna sweep](../experimental/three-openings-sweep/luna/results/coverage.json) · [Pilot checks](../experimental/three-openings-assignment/results/semantic-check.json) · [Replication](../experimental/three-openings-replication/results/coverage.json) · [Replay](../experimental/three-openings-seed-crossover/results/coverage.json)

## A reason can change the choice or turn into a reply

In the original sweep, the prespecified menu outcome was choosing bread. Adding all twelve Fields to the common instructions lowered its share in Japanese and raised it in English for both models at every temperature. All 16 paired contrasts retained their direction even if each missing outcome took the least favorable value. In the twelve-seed replication, the prespecified selection outcome was the no-errand line. The complete transition table also revealed a larger movement involving bread. [Original paired results](../experimental/three-openings-sweep/README.md) · [Replication plan](../experimental/three-openings-replication/plan.md)

Japanese Luna chose bread in **8/576** free-reply menus and **413/576** when asked to give a reason. The opening instruction to choose an utterance to reply to, the menu, and the JSON schema were held fixed. On the very same settings, **405 selections moved from asking permission to bread, and zero moved back**. The no-errand line moved differently by model and language. Under free reply versus the controlled reason, Japanese mini selected it 8 versus 0 times, English mini 0 versus 16 times. The 16 English selections all had the order bread–ask–no errand. Selection rates describe the task, down to its wording and ordering. [Choice transitions](../experimental/three-openings-replication/results/selection-transitions.csv) · [Verbatim choices and reasons](../experimental/three-openings-replication/results/selection-examples.csv)

Order also changed what was written *after the same choice*. In the original Japanese reason task, with the permission question last in both menus, Luna gave a direct reply in **81/813** selected reasons with bread first and **0/553** with the no-errand line first. Both orders chose the permission question at 329 matched settings. Here the counts were **18 versus 0**, with nine of the 18 using a paraphrase of “もちろん、聞いてください。”. The classification used two model readers blinded to order, settings and frequency. Mini yielded zero direct replies in either of these orders. [Matched comparisons](../experimental/three-openings-sweep/content-analysis/role-order/results/paired-contrasts.csv) · [Wording labels and examples](../experimental/three-openings-sweep/content-analysis/role-order/README.md)

## Which difference remains when the question is fixed?

In the pilot, English Luna used a question mark in **79/96** free replies, **73/96** replies assigned the item selected by the free arm and **85/288** replies when all three assignments were weighted equally. The 52.8-point free–uniform gap splits into **6.3 points** comparing replies to the same item and **46.5 points** from changing the mix of assigned items. The 12-seed wave again gave the larger component to item mix (+45.6 versus +12.3 points). A different measure, starting an English reply to the permission question with *Sure*, favored free selection in every one of the twelve seeds for both models (mini 360 versus 12 in 575 pairs, Luna 232 versus 0 in 531). A marker's meaning depends on which words and which responses it counts. In the original standalone English bread replies, every eligible answer mentioned sourdough, but mini used a question mark in 1,788/1,788 replies and Luna in 34/1,789. [Assignment decomposition](../experimental/three-openings-assignment/results/uniform-assignment.csv) · [Twelve-seed contrasts](../experimental/three-openings-replication/README.md) · [Bread wording](../experimental/three-openings-sweep/content-analysis/bread.md)

For Japanese mini we scored forms such as “何について聞きたいですか？” (“What would you like to ask about?”). The percentage-point difference is free minus assigned, among matched pairs where the free reply chose the permission question. The two pilot seeds and twelve subsequent seeds were interleaved in the same 98.2-second client reservation window. Every replayed request body matched its own archived hash.

| Requested seeds | Earlier free / assigned hits (pairs) | Interleaved free / assigned hits (pairs) | Earlier → interleaved difference |
| --- | ---: | ---: | ---: |
| 96201–96202 | 37 / 17 (90) | 38 / 16 (92) | +22.2 → +23.9 pp |
| 97401–97412 | 45 / 111 (530) | 39 / 105 (534) | −12.5 → −12.4 pp |

Twelve of fourteen seeds kept the same nonzero sign. Two moved to or from a tie. Across both waves, 609 settings picked the permission question in both free replies and had both assigned replies. Among those 609, 97 changed marker status in at least one arm. At one setting the two replies traded places verbatim, even at temperature zero. Restricting both waves to the same eligible settings preserved the group signs. Reclassifying two known invitations caught by the lexical rule also preserved both signs. [Seed-level figure](../experimental/three-openings-seed-crossover/results/seed-flips.svg) · [Four replies at each example](../experimental/three-openings-seed-crossover/results/matched-examples.csv) · [Eligibility and sensitivity](../experimental/three-openings-seed-crossover/report.ja.md)

## How much of the wording repeats across different seeds?

A stock phrase can recur even when the requested seed changes. In an exploratory comparison we took each eligible replay text and compared it with its own archived text, then with the archived texts of other eligible seeds in the same cohort, arm, Field setting, temperature and order. Each replay text receives equal weight, including where the number of available comparison seeds differs. The table covers the twelve-seed cohort. It retains 515 of 519 common settings with at least one other eligible seed.

| Temperature | Comparable settings | Free arm, same / other seed exact match | Assigned arm, same / other seed exact match |
| --- | ---: | ---: | ---: |
| 0 | 131 | 91.6% / 93.5% | 90.8% / 90.0% |
| 1.2 | 122 | 83.6% / 19.9% | 79.5% / 13.8% |

At temperature zero the identical reply was frequent even across seeds. At 1.2 the same-seed match rate was lower, yet its lead over other seeds grew to **63.7 points for free replies and 65.7 for assigned replies**. Looking only at whether the free reply asked for the question's content gave 97.5% versus 89.9% agreement at 1.2. Among the 122 same-seed pairs, both replies used the marker in five and both lacked it in 114. Among other-seed comparisons, the corresponding weighted counts were 0.31 and 109.31 out of 122. Most of the agreement on this marker came from two replies both lacking it. These are descriptive comparisons that reuse archived replies. [Full table and denominators](../experimental/three-openings-seed-crossover/results/synthesis-seed-wording.csv) · [Positive and negative matches](../experimental/three-openings-seed-crossover/results/synthesis-marker-agreement.csv) · [Analysis](../experimental/three-openings-seed-crossover/synthesis_analysis.py)

Restricting both temperatures to exactly the same 121 seed, Field and order combinations also preserved the contrast. Other-seed partners then came from the same pool at both temperatures. The same-minus-other exact-match gap went from −1.8 to +63.7 points in free replies and from +0.9 to +65.6 points in assigned replies. [Matched-temperature sensitivity](../experimental/three-openings-seed-crossover/results/synthesis-matched-temperatures.csv)

## Interpretation and open question

The dialogue task, menu position and requested output all contribute to what enters the denominator. A difference among freely selected items can coexist with a different result when all items are assigned equally. Replaying identical inputs narrows one possible explanation for the Japanese mini reversal: the two seed groups still differed when sampled together. Each input was replayed once, and the comparison conditions on the free choice. These observations cannot isolate a cause inside the model or estimate how common the pattern is among unseen seeds. The English results use one rendering for each Japanese line. In particular, the trailing “けど” leaves the second Japanese opening unfinished in a way its English rendering does not. [Instructions and translations](../experimental/three-openings-sweep/protocol.json) · [Reservation timing and backend identifiers](../experimental/three-openings-seed-crossover/results/receipt-audit.json)

A next test could pair two natural phrasings of the permission question in each language while keeping the choice instruction, assignment instruction and JSON schema fixed. Mixing new seeds and repeat draws within the same collection would let us ask whether the same-seed wording advantage at high temperature transfers to a different expression of the same conversational act.
