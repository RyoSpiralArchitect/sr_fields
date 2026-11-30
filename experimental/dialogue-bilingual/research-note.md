# What changes after “What would you like help with?”

[日本語](research-note.ja.md)

Changing B’s earlier question from “What would you like to talk about?” to “What would you like help with?” reduced question marks in the final reply for both GPT-4.1 mini and GPT-6 Luna. The decrease held when the eight scenes were pooled in each of the four dialogue-language and Field-instruction-language conditions. The two models responded in opposite directions to a change in B’s wording, and their requests for information followed different patterns in a fixed reading sample.

## From leaving a name open to measuring one reply

The Observatory began with a short Japanese dialogue about a moment that stayed with A. In the [first GPT-6 Sol pair](../naming-hold/observations.md), both replies left A’s feeling unnamed. The common instructions invited A to say what was still on their mind, while the ThresholdField reply asked about the moment itself. This pair illustrates a difference in what B asks A to supply. With one reply in each condition, both interpretations remain open.

The first [English sweep](../english-powerset/observations.md) used all 4,096 subsets of twelve public Field policies, including the common-instructions baseline, at three requested seeds. Two [follow-up prompts](../english-emotion-pair/observations.md) varied the feeling A had stated. The [context and requested-help study](../context-intent/observations.md) crossed a project deadline and a story opening with requests to listen or offer a next step. All 49,152 replies were eligible. The two listening prompts elicited zero question marks. For the action prompts, adding GentleField raised the question-mark rate by 27.70 points at the deadline and 11.88 at the story opening, in otherwise matched configurations.

In the eight listening-versus-action scenes of a [24-scene extension](../text-diversity/observations.ja.md), the change in question-mark rate varied by scene. In a [4,608-reply study of guitar practice and a deadline](../dialogue-wording/observations.ja.md), the gap between the scenes depended on A’s wording and B’s intervening line. We then held A’s final request for a concrete step fixed and swapped only B’s talk/help question within each pair. On [twelve fresh seeds](../dialogue-action-replication/observations.ja.md), the help question reduced question marks by 41.67 points for guitar and 21.53 points for the deadline. In the fixed reading sample, all 288 replies proposed an action and zero asked A for decision-relevant information. A separate [one-seed check across six additional scenes](../dialogue-action-scenes/direct-check.ja.md) found decreases in four scenes and no change in two. In the bus-map scene, some replies asked for the starting location and destination without a question mark.

## The matched bilingual replay

The [frozen design](plan.md) crossed eight new scenes, two openings by A, two matched pairs of B questions, talk/help, English/Japanese dialogue, English/Japanese Field instructions, 32 Field configurations, and three requested seeds. A always ended by asking for one concrete next step. The 32 configurations are 16 complementary pairs, with each Field active in 16 configurations. The [Luna replay](comparison-plan.md) kept the exact prompts, slot IDs, requested seeds, sampling settings, and 64-token cap. It used `gpt-6-luna` with `reasoning_effort: none` and the same Chat Completions Batch endpoint. The two runs took place on different dates. Each model produced 24,576 eligible replies.

We counted any `?` or `？` in B’s final reply. Each row below uses the same 3,072 talk/help pairs in both runs. The difference is help minus talk, in percentage points.

| Dialogue | Field instructions | Mini: talk → help | Luna: talk → help | Mini difference | Luna difference |
|---|---|---:|---:|---:|---:|
| English | English | 11.72% → 3.35% | 2.67% → 0.85% | −8.37 | −1.82 |
| English | Japanese | 24.67% → 9.57% | 3.32% → 1.01% | −15.10 | −2.31 |
| Japanese | English | 68.72% → 59.05% | 25.49% → 22.07% | −9.67 | −3.42 |
| Japanese | Japanese | 58.27% → 54.13% | 25.42% → 23.40% | −4.13 | −2.02 |

The reduction was smaller for Luna in every pooled condition. Across the 32 scene-by-language comparisons, mini had 27 decreases, four increases, and one tie. Luna had 19 decreases, four increases, and nine ties. Changing Field instructions from English to Japanese increased the reduction for English dialogue and weakened it for Japanese dialogue in both models. [Matched effects and coverage](results/model-comparison/effects.csv) · [Language interactions](results/model-comparison/language-interactions.csv)

## Four views on the same comparison

**Wording.** We compared B’s “right now” and “which part … first” versions, with 1,536 pairs per version in each language condition. The change in the help-minus-talk difference went in opposite directions for the two models in all four language conditions. In Japanese dialogue with English Field instructions, the mini difference moved from −17.19 to −2.15 points, while Luna’s moved from −0.78 to −6.05. The wording change bundles a time expression with the scope of B’s question. In the meeting-overlap scene with Japanese dialogue and Japanese Field instructions, both models changed from a decrease to an increase, though Luna’s change was smaller.

**What the reply asks A to do.** One model reader evaluated 495 distinct scene/reply forms from 256 preselected slots per model, seeing only the scene identifier and reply. In Japanese, requests for decision-relevant information went from 18 to 11 for mini and from three to three for Luna, on the same 63 pairs after one unclear judgment. In English the counts moved from two to five for mini and from four to three for Luna across 64 pairs. All seven English Luna requests for details had no question mark. For example, “B: Paste the first step here, and I’ll help make it clearer.” [Reading counts](results/model-comparison/reading.csv) · [Matched reading effects](results/model-comparison/reading-effects.csv)

**Punctuation.** Among 4,096 Japanese input settings per model, mini had 21 and Luna had six where the same reply text ended in both `。` and `？` across the three draws. With the literal ending `てみませんか`, 1,405 of 1,435 mini replies and 1,328 of 2,229 Luna replies used a final question mark. These counts condition on the wording each model used. [Ending counts](results/model-comparison/perspectives.json)

**Repeated draws.** With the help wording, question-mark presence varied across the three draws in 5.57–10.64% of English settings for mini and 1.17–1.95% for Luna. In Japanese the ranges were 49.12–50.29% and 26.66–30.76%, respectively. Each percentage covers 1,024 settings. Comparing talk with help, both models saw less variation in English and more variation in Japanese, at both Field instruction languages. [Per-condition repetition counts](results/model-comparison/perspectives.json)

The book-club example makes the Observatory’s original question concrete. In one Japanese pair, B asks A to pick a chapter or theme in one reply and suggests introducing the participants in the other. The introductions give A something to do while the topic is still open. Both replies end with `？`. [Example and earlier reading](mini-perspectives.ja.md)

## Evidence and scope

The results describe these authored scenes, localized prompt texts, sampled Field configurations, and reported model settings. Requested seeds align slots between runs and identify the three draws. The reading uses one model reader and a fixed sample, with unclear judgments retained. The analysis concerns reply wording and requests for information. Human judgments of usefulness and how a dialogue proceeds after B’s reply remain open.

The public record includes the frozen input design, per-slot features, aggregate usage, and selected illustrations. Full bilingual replies, provider envelopes, and private reading packets are kept in the local archive. The separate [context and help reader](../context-intent/README.md) projects replies only for its four public synthetic prompts.

From a checkout, these commands recalculate matched contrasts, language interactions, and reading-label counts from the public slot tables.

```sh
python3 -I -S experimental/dialogue-bilingual/verify.py
python3 -I -S experimental/dialogue-bilingual/verify_comparison.py
```

Recomputing the exact-text repetition and punctuation-only changes in the [four-view analysis](compare_perspectives.py) uses the original local replies and the locked reading. [Detailed comparison in Japanese](model-comparison.ja.md) · [Paired coverage and usage](results/model-comparison/coverage.json)
