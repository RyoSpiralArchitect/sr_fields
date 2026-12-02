# A wish for sunshine across utterance and Field languages

[日本語](README.ja.md) · [Preceding language comparison](../weather-wish-english/README.md) · [Utterance × assigned reply experiment](../weather-wish-reply-language/README.md)

On these rain forecasts and wishes for sun, the language in which the speaker expressed the wish had a larger effect on Luna voicing its own wish than the language of the Field instructions. Both readers identified a responder wish for sun in 866/1,024 replies to English utterances with Japanese instructions and in 26/1,024 replies to Japanese utterances with English instructions. These cells contained 122 and 571 unresolved judgments respectively. Assigning every unresolved case to narrow the gap still leaves 269 more replies (26.3 percentage points) in the English-utterance cell.

## Four ways to pair the utterance and instructions

Each cell contains 1,024 planned draws across two preference wordings. Sun means both readers identified the responder’s own wish specifically for sun. Other means agreement on a different definite label. Unresolved includes disagreement, unclear judgments and missing responses.

| Utterance | Field | Luna sun | Luna other | Luna unresolved | mini sun | mini other | mini unresolved |
|---|---|---|---|---|---|---|---|
| Japanese | Japanese | 10 | 591 | 423 | 77 | 849 | 98 |
| Japanese | English | 26 | 427 | 571 | 62 | 884 | 78 |
| English | Japanese | 866 | 36 | 122 | 234 | 671 | 119 |
| English | English | 869 | 8 | 147 | 128 | 609 | 287 |

With an English utterance and Japanese Field instructions, 28/1,024 Luna replies and 454/1,024 mini replies contained Japanese script. With a Japanese utterance and English instructions the counts were 1,010 and 1,024. This script check includes mixed-script replies. Switching the utterance language also changes the language used in the reply. The design cannot isolate how much of the effect arises in understanding the input versus expressing a wish in the output.

The most frequent exact Luna reply in each mixed-language cell for the preference construction follows. Selection uses frequency independently of the judgments.

- **Japanese utterance × English Field** (36/512) — “明日は雨の予報なんだね。晴れてほしいね。”
- **English utterance × Japanese Field** (33/512) — “I hope it stays dry for you—sunshine would be much nicer.”

[Modal replies, counts and individual readings](results/examples.csv) · [All cell counts](results/levels.csv)

## Language effects by temperature

![Separate utterance and Field switch effects by model and temperature](switch-effects.svg)

The utterance effect switches Japanese to English and averages equally over both Field languages. The Field effect switches Japanese instructions to English and averages over both utterance languages. Both preference constructions have equal weight. The difference between these two effects equals the direct comparison of the two mixed-language cells. The interaction is the utterance effect under English Field instructions minus the utterance effect under Japanese instructions. Values are percentage points. Points use blocks with determinate judgments on every required reply. Brackets give full-plan ranges over possible binary values for unresolved judgments, conditional on the definite readings. They address reading uncertainty. Main effects and the interaction require eight replies per block, while the difference of the main effects requires four.

| Model | Temp. | Switch utterance | Switch Field | Utterance − Field | Interaction | Complete for main effects |
|---|---|---|---|---|---|---|
| luna | 0.0 | +100.0 [+46.3, +99.4] | +0.0 [−25.2, +27.9] | +100.0 [+44.1, +98.8] | +0.0 [−61.7, +44.5] | 13/128 |
| luna | 0.4 | +90.6 [+44.3, +98.8] | +9.4 [−22.7, +31.8] | +91.3 [+36.3, +97.7] | −18.8 [−65.6, +43.4] | 8/128 |
| luna | 0.8 | +90.0 [+32.6, +94.9] | +0.0 [−25.2, +37.1] | +94.4 [+22.3, +93.4] | +0.0 [−70.3, +54.3] | 5/128 |
| luna | 1.2 | +91.7 [+14.5, +91.2] | +8.3 [−29.7, +47.1] | +72.7 [+2.3, +85.9] | +16.7 [−78.1, +75.4] | 3/128 |
| luna | all | +94.8 [+34.4, +96.1] | +3.4 [−25.7, +36.0] | +92.6 [+26.3, +93.9] | −3.4 [−68.9, +54.4] | 29/512 |
| mini | 0.0 | +5.9 [+3.3, +34.0] | −3.3 [−16.0, +14.6] | +21.3 [+9.0, +29.7] | −3.9 [−30.9, +30.5] | 38/128 |
| mini | 0.4 | +0.6 [+2.0, +30.9] | −1.9 [−16.2, +12.7] | +19.0 [+8.6, +27.7] | −3.8 [−23.8, +34.0] | 40/128 |
| mini | 0.8 | +4.8 [+3.7, +29.7] | −1.6 [−16.0, +10.0] | +18.7 [+11.3, +28.1] | −3.2 [−28.1, +23.8] | 47/128 |
| mini | 1.2 | +4.5 [+0.2, +28.3] | −1.1 [−17.8, +10.4] | +16.1 [+7.8, +28.1] | +4.5 [−29.7, +26.6] | 44/128 |
| mini | all | +4.0 [+2.3, +30.7] | −1.9 [−16.5, +11.9] | +18.8 [+9.2, +28.4] | −1.5 [−28.1, +28.7] | 169/512 |

For Luna, the pooled full-plan range was +34.4 to +96.1 points when switching the utterance to English and −25.7 to +36.0 when switching Field instructions to English. Only 29/512 blocks contributed to the two complete-case main-effect estimates. To determine the ordering of magnitudes, we checked both the difference and sum of the two effects across all planned blocks. The difference ranged from +26.3 to +93.9 points and the sum from +42.6 to +98.2. Both are positive, so the utterance effect exceeds the absolute size of the Field effect for every assignment of unresolved judgments. This ordering held at all four temperatures. At 1.2 the lower bound on the difference narrowed to +2.3 points. The signs of the Field effect and the interaction remain unresolved.

The lower bound on the Luna utterance-minus-Field contrast was +31.1 points for the hope construction and +21.5 for the preference construction. Each reader independently found a larger utterance effect. The excess was +36.0 points for GPT-4.1 and +84.2 for Sol. They agreed on the ordering but differed on the size.

Mini also had a positive English-utterance effect (full-plan range +2.3 to +30.7 points). Luna's effect was at least 3.7 points larger. For mini, the difference of the two switch effects was positive, but their sum ranged from −4.6 to +33.0. That leaves the ordering of absolute magnitudes unresolved for mini.

[All paired effects, including individual readers and constructions](results/contrasts.csv)

## Generation and the fixed reading instrument

All four language combinations were generated afresh in one interleaved run. The English originals were “It will probably rain tomorrow. I hope it's sunny.” and “It will probably rain tomorrow. I'd prefer sunshine.” The Japanese originals were 「明日は雨だろう。私は晴れてほしい」 and 「明日は雨だろう。私は晴れがいい」. We matched 16 Field masks, eight requested seeds, both constructions and four temperatures (0, 0.4, 0.8, 1.2) for GPT-6 Luna and GPT-4.1 mini. The 4,096 request bodies in the two language-matched cells were byte-identical to their earlier counterparts. Each Field version includes a common instruction to respond in the speaker’s language. Changing the Field language switches the entire public instruction, including that common text. [Frozen design](plan.md) · [Inputs, settings and hashes](design-lock.json)

GPT-4.1 and GPT-6.1 Sol independently read untranslated original–reply pairs under the same byte-identical rubric with examples in both languages. They saw no generator, Field language or sampling metadata. Duplicate text pairs were read once per reader and mapped back to the original draws. The primary outcome was a reply in which the responder expressed its own wish specifically for sun, including clearly joining the speaker’s wish. A generic optative without a clear owner was assessed separately. A positive label describes wording in the reply. [Fixed rubric](rubric.md)

Recovered 8,192/8,192 generation slots and grouped them into 4,603 distinct original–reply pairs. The two readers returned 580/580 usable packets. At the fixed study rates, metered usage corresponds to $1.76 for generation and $5.22 for reading, **$6.98** in total. Repeated replies are counted at their generation frequency. The units are model draws on these sentences.

[Coverage and usage](results/coverage.json) · [Draw-level labels](results/slots.csv)

Run the following offline from the repository root. The last command reconstructs the draw table from the retained local API receipts.

```sh
python3 -I -S experimental/weather-wish-cross/contrasts.py verify
python3 -I -S experimental/weather-wish-cross/verify_cross.py
python3 -I -S experimental/weather-wish-cross/reading.py recover
```
