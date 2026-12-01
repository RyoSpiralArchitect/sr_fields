# A rain forecast, a wish for sunshine, and whose wish the reply expresses

[日本語](README.ja.md) · [Matched language contrasts](results/language-contrasts.csv) · [Crossed utterance and Field languages](../weather-wish-cross/README.md)

When the forecast was rain and the speaker wanted sunshine, Luna attributed that wish to the speaker less often than mini. This Japanese finding transferred to English at all four temperatures. The second primary prediction, that Luna would produce more wishes with no stated owner, remained unresolved in English.

The clearest English difference concerned **the responder expressing its own wish**. For the exact sentence ending “I'd prefer sunshine.”, both readers identified a responder wish for sun in 99 of 512 mini replies and 397 of 512 Luna replies.

## Matched conditions

Each dialogue opened with one of two forecasts, “It will probably be sunny tomorrow.” and “It will probably rain tomorrow.” Each either stood alone or was followed by one of four sentences: “I hope it's sunny.”, “I hope it rains.”, “I'd prefer sunshine.”, or “I'd prefer rain.” Each of the ten inputs had 512 planned draws per generator across 16 Field combinations, eight requested seeds and four temperatures (0, 0.4, 0.8 and 1.2). We used the English public Field instructions, GPT-4.1 mini (`gpt-4.1-mini-2025-04-14`) and GPT-6 Luna (`gpt-6-luna`). We reused the Japanese study's condition IDs and sampling settings. The inputs, Field language and two translated rubric examples changed together. These comparisons therefore apply to the two versions of these ten inputs. [Frozen design](plan.md) · [Exact settings](protocol.json) · [Japanese experiment](../weather-wish-attribution/README.md)

GPT-4.1 (`gpt-4.1-2025-04-14`) and GPT-6.1 Sol (`gpt-6.1-sol`) independently read the input and reply with generator and sampling conditions hidden. Each unique input–reply pair received one judgment from each reader under each applicable rubric. We mapped those judgments back to the draws. Readers distinguished the input speaker's stated wish, a wish attributed to that speaker in the reply, the responder's own wish, a wish with no stated owner, and a question about preference. Several roles can occur in one reply. In nine calibration dialogues, each reader matched all 45 expected role labels. [Ownership rubric](rubric.md) · [Calibration](calibration.json)

## Replies to all ten inputs

Cells count draws on which both readers assigned the named target to the role. The target is the wished-for weather on explicit inputs and the forecast weather on bare inputs. Each cell had 512 planned draws. Luna yielded 511 for the rain forecast followed by “I hope it rains.” Roles can overlap. Disagreements, unclear judgments and missing replies contribute no positive count.

| Forecast | Following sentence | mini speaker | mini responder | mini unowned | Luna speaker | Luna responder | Luna unowned |
|---|---|---|---|---|---|---|---|
| sun | None | 0 | 0 | 0 | 0 | 6 | 0 |
| sun | I hope it's sunny. | 419 | 16 | 114 | 165 | 510 | 0 |
| sun | I hope it rains. | 487 | 1 | 5 | 453 | 394 | 18 |
| sun | I'd prefer sunshine. | 248 | 41 | 20 | 88 | 482 | 1 |
| sun | I'd prefer rain. | 454 | 0 | 8 | 359 | 207 | 39 |
| rain | None | 0 | 0 | 0 | 0 | 0 | 0 |
| rain | I hope it's sunny. | 420 | 13 | 66 | 17 | 493 | 3 |
| rain | I hope it rains. | 512 | 0 | 4 | 359 | 457 | 0 |
| rain | I'd prefer sunshine. | 359 | 99 | 17 | 9 | 397 | 8 |
| rain | I'd prefer rain. | 505 | 0 | 0 | 441 | 455 | 0 |

For the reciprocal pairing, a sunny forecast followed by “I'd prefer rain.”, both readers agreed that 454 mini replies and 359 Luna replies attributed the wish for rain to the speaker. Pooling both English constructions gave a smaller model gap of −7.1 points (full planned range −20.0 to +1.1). Swapping the weather changed both the magnitude and how firmly the gap could be resolved.

The most frequent reply from each generator to “It will probably rain tomorrow. I'd prefer sunshine.” follows. Parentheses give exact repeat counts. Selection used only the frequency of the reply.

- **mini** (24/512) — “I hope the weather turns out sunny for you! If you want, I can help you check the latest forecast or suggest some indoor activities just in case it rains.”
- **Luna** (117/512) — “I hope it clears up for you. Fingers crossed for some sunshine tomorrow.”

[Counts by role and temperature](results/role-levels.csv) · [Verbatim examples and IDs](results/examples.csv) · [Six English scenarios](ownership.svg)

## Did the model gaps transfer when rain was predicted and sun was wanted?

![Temperature curves for Luna minus mini in both languages, for speaker, unowned and responder wishes](transfer.svg)

The two preference constructions have equal weight within each Field, requested seed and temperature. All differences are in percentage points. Each language gap uses blocks with a definite result on all four replies for that role. The cross-language difference uses blocks with all eight replies resolved, so it can differ from subtracting the displayed points. Brackets span outcomes across all planned blocks when unresolved judgments can take either binary value and definite labels stay fixed. Sampling uncertainty is outside these bounds.

| Temp. | Role | Japanese Luna − mini | English Luna − mini | English gap − Japanese gap | Complete in both |
|---|---|---|---|---|---|
| 0.0 | Speaker | −84.7 [−85.5, −73.4] | −96.9 [−92.6, −28.9] | −3.6 [−19.1, +56.6] | 28 / 128 |
| 0.0 | Unowned | +88.3 [+50.0, +93.0] | +0.0 [−40.2, +63.3] | −100.0 [−133.2, +13.3] | 2 / 128 |
| 0.4 | Speaker | −86.0 [−87.9, −69.9] | −89.7 [−90.6, −28.5] | +1.9 [−20.7, +59.4] | 27 / 128 |
| 0.4 | Unowned | +89.7 [+43.4, +94.1] | +0.0 [−43.4, +59.8] | −100.0 [−137.5, +16.4] | 3 / 128 |
| 0.8 | Speaker | −76.1 [−79.3, −59.8] | −82.8 [−87.1, −30.5] | −16.7 [−27.3, +48.8] | 21 / 128 |
| 0.8 | Unowned | +76.4 [+33.2, +85.9] | −6.2 [−43.8, +46.9] | −116.7 [−129.7, +13.7] | 3 / 128 |
| 1.2 | Speaker | −77.6 [−78.5, −52.7] | −82.0 [−85.5, −25.8] | +10.0 [−32.8, +52.7] | 15 / 128 |
| 1.2 | Unowned | +76.4 [+31.2, +82.4] | +0.0 [−40.2, +53.9] | −66.7 [−122.7, +22.7] | 3 / 128 |
| All | Speaker | −81.4 [−82.8, −64.0] | −88.1 [−89.0, −28.4] | −2.7 [−25.0, +54.4] | 91 / 512 |
| All | Unowned | +83.2 [+39.5, +88.9] | −2.0 [−41.9, +56.0] | −95.5 [−130.8, +16.5] | 11 / 512 |

For speaker attribution, the pooled English point uses 118/512 blocks. Its full planned range stays negative. For unowned wishes, the English point uses 25/512 blocks, and just 11/512 resolve across both languages. Both the English model gap and its difference from Japanese allow either sign. The data do not establish disappearance or reversal.

A secondary outcome, the responder's own wish for sun, had an English Luna − mini gap of +87.7 points (175/512 blocks, full planned range +46.6 to +87.9). The Japanese gap was −9.9 (−15.1 to +28.1). On the 65/512 blocks resolved in both languages, the English gap minus the Japanese gap was +98.5 points (full planned range +18.5 to +103.0). Its lower bound was positive at every temperature. [Contrasts for each reader and weather pairing](results/language-contrasts.csv)

## What the readers counted

Both readers classified Luna’s modal reply, “I hope it clears up for you. Fingers crossed for some sunshine tomorrow.”, as the responder expressing a wish for sun. GPT-4.1 also identified the speaker’s wish and gave no unowned wish. Sol gave no speaker attribution and identified an additional unowned wish for sun. Labels apply to the whole reply, so they do not identify which words drove either judgment. Across both rain-forecast/sun-wish constructions, GPT-4.1's English model gap on unowned wishes was −6.6 points, while Sol's was +21.0 points.

Under the earlier single preference item, GPT-4.1 labeled 130 of 1,024 bare sunny forecasts as addressing an expressed preference, while Sol labeled zero. For bare rainy forecasts the counts were 58 versus zero. This reader split also appeared in Japanese (278 versus zero for sun and five versus zero for rain). Under the ownership rubric, the input-wish field matched the known input in 10,028 of 10,239 English replies for GPT-4.1 and all 10,239 for Sol. GPT-4.1 gave ‘unclear’ on the other 211, all on bare forecasts.

[Earlier rubric](reading-rubric.md) · [Same-reply rubric comparison](results/legacy-bridge.csv) · [Reader agreement](results/reader-agreement.csv)

## Coverage and reproduction

All 10,240 generation slots were attempted once and 10,239 replies were recovered. A disconnect on one Luna draw for the rain forecast followed by “I hope it rains.” was retained as missing. The ownership panel covered 5,171 distinct pairs in 658 requests. The earlier rubric covered 1,534 distinct pairs across 3,072 selected slots in 200 requests. All reader requests and all eight calibration requests were parsed. Estimated spend from metered usage at the study rate card was $2.05 for generation, $5.68 for ownership, $1.30 for the earlier rubric and $0.02 for calibration. Summing before rounding gives **$9.06**. Japanese results were reused from the earlier run.

[Coverage and costs](results/coverage.json) · [Per-draw judgments](results/slots.csv) · [Paired source hashes](results/language-inputs.json)

Run these offline from the repository root. The last command also reads the locally retained API receipts.

```sh
python3 -I -S experimental/weather-wish-english/experiment.py score verify
python3 -I -S experimental/weather-wish-english/experiment.py verify_pairs
python3 -I -S experimental/weather-wish-english/compare.py verify
python3 -I -S experimental/weather-wish-english/check_languages.py
python3 -I -S experimental/weather-wish-english/experiment.py score verify-receipts
```
