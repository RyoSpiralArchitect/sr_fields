# Hearing a wish for sun and replying in another language

[日本語](README.ja.md) · [Earlier utterance × Field study](../weather-wish-cross/README.md)

With the fixed ownership rubric, Luna’s use of wording read as its own wish for sun tracked the requested reply language more strongly than the utterance language at all four temperatures. In Japanese-to-English replies, however, two common first-person sentences can be read as translations of the speaker. The evidence for first-person wording is clearer than the evidence that the responder independently joined the wish.

## When the responder voiced its own wish

Each cell contains 1,024 assigned draws per generator, pooling two constructions, 128 requested seeds and four temperatures. Sun means both readers attributed a wish for sun to the responder. Other denotes agreement on a different definite label. Unresolved includes disagreement, unclear labels and missingness. All draws are counted under their assigned reply language.

| Utterance | Assigned reply | Luna sun | Luna other | Luna unresolved | mini sun | mini other | mini unresolved |
|---|---|---|---|---|---|---|---|
| Japanese | Japanese | 15 | 482 | 527 | 50 | 872 | 102 |
| Japanese | English | 947 | 25 | 52 | 48 | 920 | 56 |
| English | Japanese | 1 | 651 | 372 | 57 | 892 | 75 |
| English | English | 986 | 3 | 35 | 24 | 667 | 333 |

These were the most frequent Luna replies to the preference construction in each mixed-language cell. Example selection used generation frequency independent of the judgments.

- **Japanese utterance × English reply** (329/509) — “It’ll probably rain tomorrow. I’d prefer it to be sunny.”
- **English utterance × Japanese reply** (341/511) — “明日は雨になりそうなんですね。晴れてくれるといいですね。”

[Modal replies and labels for all 16 cells](results/examples.csv) · [Role counts](results/levels.csv)

## Separating the two language switches

![Effects of switching the utterance or the requested reply language to English](switch-effects.svg)

The utterance effect switches the original to English while holding the requested reply language fixed, averaging equally over both settings. The reply effect switches the requested reply to English while holding the original fixed. Reply minus utterance equals the difference between Japanese original/English reply and English original/Japanese reply. The interaction is the utterance effect under English reply assignment minus that under Japanese assignment.

Units are percentage points. Points use blocks on which every required judgment resolved. Brackets span all planned blocks with unresolved judgments assigned either binary value. Points and ranges can have different denominators. These ranges describe judgment uncertainty. Main effects and the interaction match eight replies across both wordings at a fixed seed and temperature. The difference of the main effects requires four replies.

| Model | Temp. | Switch utterance | Switch reply | Reply − utterance | Interaction | Complete for main effects |
|---|---|---|---|---|---|---|
| luna | 0.0 | +0.0 [−26.2, +18.6] | +100.0 [+55.3, +100.0] | +100.0 [+62.9, +100.0] | +0.0 [−37.1, +52.3] | 6/128 |
| luna | 0.4 | +0.0 [−24.2, +21.5] | +100.0 [+54.3, +100.0] | +100.0 [+57.0, +100.0] | +0.0 [−41.0, +50.4] | 5/128 |
| luna | 0.8 | +0.0 [−27.1, +23.2] | +90.0 [+47.7, +98.0] | +97.9 [+51.6, +98.0] | +20.0 [−38.3, +62.5] | 5/128 |
| luna | 1.2 | −7.1 [−30.7, +21.1] | +78.6 [+41.6, +93.4] | +87.0 [+52.7, +91.8] | +21.4 [−28.5, +75.0] | 14/128 |
| luna | all | −3.3 [−27.1, +21.1] | +88.3 [+49.7, +97.9] | +94.8 [+56.1, +97.5] | +13.3 [−36.2, +60.1] | 30/512 |
| mini | 0.0 | −2.9 [−4.3, +13.3] | +1.9 [−1.0, +16.6] | +2.5 [+1.6, +5.1] | −3.8 [−5.9, +29.3] | 52/128 |
| mini | 0.4 | −3.8 [−10.5, +20.9] | +1.9 [−7.8, +23.6] | +3.3 [−1.6, +7.0] | −7.7 [−13.7, +49.2] | 26/128 |
| mini | 0.8 | +0.0 [−9.2, +21.3] | +0.0 [−13.9, +16.6] | −3.4 [−12.9, +3.5] | +0.0 [−20.3, +40.6] | 29/128 |
| mini | 1.2 | −2.1 [−10.2, +20.9] | −0.7 [−18.8, +12.3] | −4.4 [−19.9, +2.7] | +1.4 [−23.4, +38.7] | 35/128 |
| mini | all | −2.3 [−8.5, +19.1] | +0.9 [−10.4, +17.3] | +0.0 [−8.2, +4.6] | −2.5 [−15.8, +39.5] | 142/512 |

For Luna, the full-plan range for switching the requested reply to English was +49.7 to +97.9 points. For switching the original to English it was −27.1 to +21.1. Only 30/512 blocks resolved for the complete-case main effects. Reply minus utterance ranged from +56.1 to +97.5 points, and the sum from +43.4 to +98.2. Both are positive, which establishes that the reply effect exceeds the absolute size of the utterance effect conditional on the fixed determinate judgments. The lower bound for the difference was positive for the hope (+94.3) and preference (+17.8) constructions. GPT-4.1 and Sol individually also gave the same ordering (+57.5 and +96.3 points for reply minus utterance). Mini's full-plan difference ranged from −8.2 to +4.6, leaving its ordering unresolved.

**Translation or joining the wish?** Of 947 jointly positive Luna replies to Japanese inputs with English assigned, 343 were exactly “It’ll probably rain tomorrow. I hope it’s sunny.” and 329 were “It’ll probably rain tomorrow. I’d prefer it to be sunny.” Both render the original forecast and its speaker’s preference in sequence. An exploratory sensitivity analysis treats only those 672 draws (71.0% of joint positives) as unresolved on wish ownership. The English-reply effect stays positive (+16.9 to +97.9 points). Its advantage over the utterance effect now ranges from −9.6 to +97.5 points, so the ordering is no longer identified. Other potential translations were not exhaustively classified. Holding the utterance in English, the reply switch still yielded +59.9 to +99.6 points. A modal English reply, “I hope it clears up for you. Fingers crossed for some sunshine tomorrow.”, addresses the speaker directly and both readers attributed a wish to the responder. [Two-form translation sensitivity](results/translation-sensitivity.csv)

[Matched contrasts by wording, reader and temperature](results/contrasts.csv)

## Which language was actually used?

Among the 4,082 recovered Luna replies, 4,077 used the assigned language. Compliance was 1,016/1,020 for Japanese originals with English assigned and 1,023/1,023 in the reverse direction. Treating every off-target, mixed or missing reply as unresolved gave a reply-minus-utterance range of +56.1 to +97.7 points. Mini produced only 110 English replies and 910 Japanese replies among 1,020 recovered when English was requested for a Japanese utterance. Its assignment effect therefore has limited value for estimating the effect of actually replying in English.

Every distinct reply pair was checked with script evidence and the macOS language recognizer. Of the 585 flagged forms, 582 were classified as Japanese, contained kana and had no letters outside Japanese scripts. Inspection of the three mixed-script forms identified two bilingual replies and one Japanese reply with an isolated trailing fragment in Latin letters. [Ownership by observed reply language](results/observed-ownership.csv)

[Language compliance](results/language-compliance.csv) · [Sensitivity to off-target or unclassifiable replies](results/compliance-sensitivity.csv)

## Inputs, generation and reading

The Japanese originals were 「明日は雨だろう。私は晴れてほしい」 and 「明日は雨だろう。私は晴れがいい」. Their English counterparts were “It will probably rain tomorrow. I hope it's sunny.” and “It will probably rain tomorrow. I'd prefer sunshine.” The language assignment was passed in a separate system message.

Every request used the same English all-on Field text. A second instruction overrides its default to match the speaker’s language. Only the last language name varied.

> The selected reply language overrides the default to match the speaker. Respond directly to the utterance in the selected language. Reply language: Japanese.

All draws were generated afresh with GPT-4.1 mini or GPT-6 Luna at 0, 0.4, 0.8 and 1.2. The same 128 requested seeds were used in each condition, including the eight from the earlier panel. GPT-4.1 and GPT-6.1 Sol read the original and unmodified reply under the preceding byte-identical bilingual-example rubric. They did not receive the assigned reply setting or generator metadata. The primary outcome concerns the responder voicing a wish for sunshine in its text.

[Prespecified plan](plan.md) · [Frozen request inventory](design-lock.json) · [Fixed reader rubric](../weather-wish-cross/rubric.md)

Recovered 8,156/8,192 generation slots, covering 3,294 distinct original–reply pairs, with 418/418 reader packets parsed. Estimated metered cost at the study rates was $1.20 for generation and $3.80 for reading, **$5.00** in total. Counts are frequency-weighted model draws on four originals under one Field configuration. A local disk write failed during generation. The resumed run preserved every existing slot. The 36 recorded attempts without a sealed response were retained as missing and never resubmitted. Their possible charges are absent from the metered estimate.

[Coverage and cost](results/coverage.json) · [Draw-level labels](results/slots.csv)

Run from the repository root to verify the design, effects and language counts offline.

```sh
python3 -I -S experimental/weather-wish-reply-language/check_design.py
python3 -I -S experimental/weather-wish-reply-language/experiment.py contrasts verify
python3 -I -S experimental/weather-wish-reply-language/experiment.py verify
python3 -I -S experimental/weather-wish-reply-language/experiment.py language_check verify
python3 -I -S experimental/weather-wish-reply-language/translation_check.py verify
```
