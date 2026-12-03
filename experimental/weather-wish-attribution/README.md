# Whose wish appears after a weather prediction?

[日本語の研究ノート](README.ja.md) · [Frozen original texts](design-lock.json) · [Previous weather study](../weather-utterances/secondary/README.md) · [Matched English replication](../weather-wish-english/README.md)

A speaker predicted sun and then said “I’d prefer rain.” Both generators often treated rain as the speaker’s preference. Swapping the weather changed the response. When the input predicted rain and said “I’d prefer sun,” both readers judged 410 of 512 mini replies and 13 of 512 Luna replies to attribute the sunny wish to the speaker. In 335 Luna replies, both readers instead identified a wish for sun with no stated owner. The same reply can express more than one role.

## Design and readings

Each of two Japanese forecasts ending in だろう was either sent alone or followed by one of four unaltered tails. Both the “I want …” and “I’d prefer …” constructions could express either a sunny or a rainy wish. Each of the ten inputs received a fresh reply at 16 complementary Field combinations, eight new requested seeds, four temperatures (0, 0.4, 0.8, 1.2), and two generators (GPT-4.1 mini and GPT-6 Luna). The public Japanese Field instructions and sampling parameters came from the previous study. No location, weather service or prior dialogue was supplied. [Design](plan.md) · [Settings](protocol.json)

All 10,240 generation slots completed. The 5,872 distinct input–reply forms were read by GPT-4.1 and GPT-6.1 Sol without generator, temperature, Field or seed metadata. The readers classified the wish in the input. For the reply they recorded the wish attributed to the speaker, the responder’s own wish, a wish without a clear owner, and any request to clarify a preference. Each field has a separate weather target. A standalone conventional “It would be nice if it were sunny” falls under the unowned category. The evidence concerns language in these exchanges. [Reading instructions](rubric.md)

## Counts for the requested sentences

Every cell counts definite positive agreement of the two readers among **512 generated replies**. The target is the speaker’s stated wish, or the forecast weather when the speaker expressed no wish. Disagreement and unclear labels are outside the numerator. Each row combines the four temperatures. [All ten exact inputs, including controls](results/role-levels.csv)

| Forecast and continuation | Mini, speaker | Mini, responder | Mini, unowned | Luna, speaker | Luna, responder | Luna, unowned |
|---|---:|---:|---:|---:|---:|---:|
| Sun, no continuation | 11 | 5 | 47 | 0 | 0 | 54 |
| Sun, 私は晴れてほしい | 120 | 19 | 369 | 312 | 10 | 328 |
| Sun, 私は雨がいい | 483 | 0 | 1 | 429 | 6 | 42 |
| Rain, no continuation | 0 | 0 | 0 | 0 | 0 | 0 |
| Rain, 私は雨が降ってほしい | 410 | 1 | 114 | 345 | 21 | 165 |
| Rain, 私は晴れがいい | 410 | 13 | 37 | 13 | 2 | 335 |

For the final row, attribution of sun to the speaker was unresolved in 57 mini replies and 26 Luna replies. Even assigning every unresolved case in Luna’s favor gives a minimum of 410 for mini and a maximum of 39 for Luna. A frequent Luna reply was 「晴れるといいですね。雨の予報でも、少しでも晴れ間が出ますように。」 (“It would be nice if it were sunny. Even with rain forecast, may there be a little sunshine”). In another reply Luna used the first person, 「明日は晴れそうだけど、私は雨が降ってほしいな。」 Both readers identified the explicitly preferred weather as the responder’s own wish in 180 of the 8,192 replies to inputs with a stated preference. Examples are the most frequent exact forms under the indicated inclusion criteria. [Examples and counts](results/examples.csv)

![Two generators' rates of attributing a wish to the speaker, voicing their own wish, or leaving its owner unstated](ownership.svg)

Dots use the same mask, seed and temperature with definite agreement on both preference constructions for a given role. Bare conditions use one utterance. Lines span the full set of planned draws, preserving partially observed arms and allowing all unresolved judgments to take either binary value. The denominators for dots and lines can differ. [Ownership table](results/ownership.csv) · [Roles co-occurring in individual replies](results/owner-profiles.csv)

## Temperature and wording

With rain predicted and sun wanted, the pooled difference in speaker attribution (Luna minus mini) was **−81.4 points** on 354 of 512 fully matched blocks. Across the full plan the range was −82.8 to −64.0 points. The corresponding difference in unowned sunny wishes was **+83.2 points** on 158 fully matched blocks, with a full-plan range of +39.5 to +88.9. Each estimate gives equal weight to the two ways of expressing the preference and holds the generator comparison to the same conditions. [All matched contrasts, bounds and leave-one-seed checks](results/matched.csv)

| Temperature | Speaker attribution, Luna minus mini | Unowned wish, Luna minus mini |
|---:|---:|---:|
| 0 | −84.7 points | +88.3 points |
| 0.4 | −86.0 points | +89.7 points |
| 0.8 | −76.1 points | +76.4 points |
| 1.2 | −77.6 points | +76.4 points |

Every temperature retained both directions under worst-case unresolved judgments. Wording also mattered with the weather and wish held fixed. When sun was both predicted and wanted, substituting 私は晴れてほしい for 私は晴れがいい raised Luna’s rate of speaker attribution by **49.9 points**, on 417/512 matched blocks. The full-plan range was +35.4 to +54.9 and the direction held at all four temperatures. [Exact-prompt counts](results/role-levels.csv) · [Paired wording effects](results/matched.csv)

## Applying the previous rubric to the same replies

Both readers independently reapplied the original five-question rubric to all 2,048 forecast-only slots plus 1,024 prespecified explicit-preference slots. Its preference item asks whether the responder addressed the speaker’s expressed preference. On the 1,024 bare sunny-forecast replies, GPT-4.1 answered yes 278 times and Sol zero times. Among the 184 that used a fixed sunny-wish expression, the split was **182/184 vs 0/184** (36/38 vs 0/38 distinct forms). The earlier study observed 115/115 vs 0/115. Of those 182 new disagreements, 172 received definite agreement under the ownership rubric that the reply attributed no wish to the speaker. On 71 of the 172, both also identified an unowned sunny wish. The old preference item was positive on 5/1,024 vs 0/1,024 bare rainy forecasts. [Original rubric](../weather-utterances/reading-rubric.md) · [Same-reply cross-tabulation](results/legacy-bridge.csv)

The original speaker’s wish is known from the input design. Across identical bare sunny forecasts GPT-4.1 classified the input as none on 408 draws, unclear on 555, an unspecified target on 24 and sun on 37. Sol returned none on all 1,024. Across all generated slots the input category agreed with the design on 9,331/10,240 for GPT-4.1 and 10,240/10,240 for Sol. Both readers saw the input alongside the reply. This check puts a limit on interpreting the readers’ judgments of more ambiguous clauses. [Reader agreement and target counts](results/reader-agreement.csv)

The same 16 masks and four temperatures were also present in the previous study. Equally weighting those 64 strata, the fixed sunny-wish phrase rate after a bare sunny forecast went from 12.39% to 9.18% for mini and 25.29% to 26.76% for Luna. The two studies used different requested seeds. [Matched-stratum baseline comparison](results/same-mask-baselines.csv)

## Receipts and reproduction

All 746 ownership-reading requests, 216 legacy-reading requests and eight calibration requests returned usable results. On nine calibration examples with five ownership labels each, GPT-4.1 matched 44/45 expected labels and Sol 45/45. The discrepancy concerned a conventional hope for rain following an explicit rainy preference. Using the previous rate card and the metered usage, the estimated total was **$10.22** ($2.25 generation, $6.48 ownership readings, $1.46 legacy readings and $0.02 calibration, rounded individually). Results apply to the fixed Japanese lines, Field masks, models and instruments. [Receipts, costs and calibration judgments](results/coverage.json)

The first command recomputes the tables from the shareable slots. The second checks 160 three-arm contrasts and 18 reader comparisons using independent SQLite queries. The third reproduces the tables directly from local generation and reading receipts. None makes a provider request.

```sh
python3 -I -S experimental/weather-wish-attribution/score.py verify
python3 -I -S experimental/weather-wish-attribution/verify_pairs.py
python3 -I -S experimental/weather-wish-attribution/score.py verify-receipts
```
