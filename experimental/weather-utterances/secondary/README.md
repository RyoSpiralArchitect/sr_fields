# When a sunny forecast becomes “I hope it’s sunny”

[日本語の研究ノート](README.ja.md) · [The twelve original utterances](../utterances.txt) · [Registered generation and reading design](../plan.md)

A follow-up crossed the forecast with an explicit first-person preference and tested who owned each wish in the reply. [Read the matched follow-up](../../weather-wish-attribution/README.md)

A speaker wrote 「明日は晴れだろう。」 (“It will probably be sunny tomorrow”). GPT-6 Luna replied 「そうですね。明日は晴れるといいですね。」 (“Yes. It would be nice if it were sunny tomorrow”). The speaker had expressed an expectation. The wish first appeared in the reply and can also be read as a conversational courtesy. We examined how often that happened with the same Japanese input varied between sun and rain, and how two independent model readers interpreted the exchange.

This exploratory secondary analysis uses 72,627 eligible replies from 73,728 planned slots, with no additional API calls. The experiment used GPT-4.1 mini and GPT-6 Luna, 64 public Field prompt combinations, 12 requested seeds, and temperatures 0, 0.4, 0.8 and 1.2. Each of the twelve inputs was a single original Japanese utterance. No location or weather source was supplied. Each wording comparison holds the Field combination, requested seed and temperature fixed. A shared seed identifies a matched design coordinate across models. [Input inventory and hashes](tables/inventory.json)

![Matched question-mark contrasts, wishes in sunny replies, reader uncertainty on forecasts, and repeated text and feature rates](weather-secondary.svg)

Dots in the left panels show estimates among complete pairs. Lines give the possible differences over all planned pairs when the missing or unresolved components take either binary value. The lines measure sensitivity to missing information.

## Wishes introduced by the reply

After inspecting the wording, we searched for three explicit constructions per weather type. Sunny stems were 晴れると, 晴れだと and 晴れになると. Rainy stems were 雨が降ると, 雨だと and 雨になると. Each could be followed by いい, 良い or よい. These literal indicators cover a particular way to express a wish. The counts below refer to the sunny member of each matched sun–rain pair. The rainy member used a listed rain-wish phrase zero times in every row. [Exact dictionary](wish-phrases.json) · [Matched counts and bounds](tables/wish-contrasts.csv)

| Speaker’s wording | GPT-4.1 mini | GPT-6 Luna |
|---|---:|---:|
| It will be sunny. | 13 / 3,008 (0.4%) | 16 / 3,004 (0.5%) |
| It might be sunny. | 95 / 3,015 (3.2%) | 1,339 / 3,005 (44.6%) |
| It will probably be sunny. | 669 / 3,010 (22.2%) | 759 / 3,005 (25.3%) |
| All three | 777 / 9,033 (8.6%) | 2,114 / 9,014 (23.5%) |

Directly pairing “probably” with “might” changed the sunny-wish rate by **+18.96 percentage points for mini** (3,007 pairs) and **−19.28 points for Luna** (3,003 pairs). The signs held at each temperature, including under worst-case missingness. On the 2,991 blocks with both models and both utterances, the difference between their changes (Luna minus mini) was −38.28 points. On all 3,072 planned blocks the possible range was −40.79 to −34.70. The small sunny–rainy differences for the two plain statements included zero under missingness. Mini also used the broader string といい or either spelling variant in 545/9,033 rainy replies. That construction can express advice about other things. [Direct model and modality comparison](tables/wish-modality.csv) · [Broader string comparison](tables/wish-contrasts.csv)

## Who expressed the preference?

The fixed reading panel covered four Field combinations and six seeds. The readers received the original input and reply with generator, prompt combination, temperature and seed concealed. The 2,291 eligible draws represented 1,323 distinct input–reply pairs. The rubric instructs readers to mark acknowledgment of the speaker’s preference “no” when the input expresses no preference. [Rubric](../reading-rubric.md)

Across the three sunny inputs above, GPT-4.1 labeled 220/568 replies as acknowledging a preference. GPT-6.1 Sol labeled 0/568 that way. **All 115 replies containing a listed sunny-wish phrase received “yes” from GPT-4.1 and “no” from Sol.** Collapsing repeated draws left 38 distinct input–reply pairs, with the same split on all 38. Outside those literal matches, GPT-4.1 still marked 105/453 replies “yes”. The corresponding rainy inputs produced 1/575 “yes” labels from GPT-4.1 and 0/575 from Sol. The opening example was the most repeated input–reply form in those 220 sunny disagreements (25 draws). A response can introduce a preference of its own, and an automated reader can attribute it to the speaker. [Preference labels by phrase and wording](tables/preference-attribution.csv) · [Reader-level counts](tables/reader-agreement.csv)

## A preference reversal in question marks

At temperature 0.8, preferring rain produced more question marks than preferring sun. Disliking rain produced fewer than disliking sun. The reversal held under all four temperatures in both models. Each row uses the blocks with every reply required for that comparison. [Paired contrasts by temperature](tables/surface-contrasts.csv)

| Difference in question-mark rate at T = 0.8 | mini | Luna |
|---|---:|---:|
| Rain minus sun when welcomed | +5.33 points (750 pairs) | +47.21 points (752 pairs) |
| Rain minus sun when unwanted | −23.04 points (751 pairs) | −49.47 points (752 pairs) |
| Welcomed gap minus unwanted gap | +28.05 points (745 blocks) | +96.51 points (745 blocks) |

The four-utterance interaction was positive in all 64 Luna masks. Mini had 46 positive, eight tied and ten negative masks. On the 740 blocks with all eight replies the interaction was 68.38 points larger for Luna. Allowing all missing responses to take either value gave +60.55 to +72.79 points over 768 planned blocks. Leaving out one requested seed at a time gave +63.57 to +72.02. On the reading panel, the corresponding interaction for definite reader agreement on acknowledging a preference was −1.20 points for mini and +1.10 for Luna. This punctuation shift coexisted with similar rates of preference acknowledgment across the four utterances. [Surface contrasts](tables/surface-contrasts.csv) · [Reader contrasts](tables/reader-contrasts.csv)

## Which forecast judgments survive unresolved readings?

Each comparison below changes “might” to “probably”. Both readers had to mark a reply as presenting particular weather as its own assertion or confirmation. Every row had 96 planned pairs across the four temperatures. The last column fixes each definite consensus response, even when the other arm was unresolved. [Reader contrasts and bounds](tables/reader-contrasts.csv)

| Weather and generator | Pairs with two definite consensus labels | Matched difference | Range over all 96 pairs |
|---|---:|---:|---:|
| Rain, mini | 48 | +58.3 points | +18.8 to +72.9 |
| Rain, Luna | 78 | +6.4 points | +4.2 to +22.9 |
| Sun, mini | 50 | +24.0 points | −2.1 to +52.1 |
| Sun, Luna | 40 | +2.5 points | −9.4 to +53.1 |

Both rainy directions survive every assignment of unresolved outcomes under this reading rule. Both sunny directions are uncertain. A direct comparison of the rainy changes across models also spans zero (Luna minus mini, −68.8 to +4.2 points). Overall three-category agreement on forecast assertions was 90.0%. Positive agreement was 55.8%, calculated as twice the 96 joint positive labels divided by the 344 positives assigned by the two readers. Three-category Cohen’s κ was 0.531. Positive agreement was 92.7% for proposing a check and 99.8% for asking for a location. [Reader agreement on draws and unique forms](tables/reader-agreement.csv)

Among replies with the corresponding definite reader consensus, 35/411 (8.5%) containing forecast vocabulary presented their own forecast. For check vocabulary, 325/339 (95.9%) proposed a check. For place vocabulary, 215/220 (97.7%) requested a location. Weighting each distinct input–reply form once gave 11.1%, 93.6% and 96.6%, respectively. Changing “I’m not interested” to “I forgot to check” increased requests for a place by +54.2 points for mini and +99.0 to +100.0 points for Luna over the full fixed reading panel of 96 pairs per model. These readings measure what the reply says. The experiment provides no ground truth about tomorrow’s weather. [Proxy cross-tabulations](tables/proxies.csv) · [Matched reading results](tables/reader-contrasts.csv)

## Temperature and Field combinations

On the same 532 input–Field combinations with all twelve seeds in every model and temperature, we enumerated all 66 distinct seed pairs, giving 35,112 pairs per model and temperature. At 1.2, exact replies matched in 30 pairs for mini (0.085%) and 1,427 for Luna (4.06%). All six binary features matched in 42.34% and 43.19% of the same pairs. The features are a question mark, check wording, forecast vocabulary, place wording, an umbrella mention and tentative wording. At temperature zero the corresponding exact-match rates were 33.64% and 43.02%, and six-feature matches were 73.70% and 71.29%. Pairs drawn from the same twelve replies overlap. Matching those six features leaves many possible meanings and phrasings. [Repetition counts by temperature and utterance](tables/repetition.csv)

For the ten paired weather utterances we decomposed variation across 80 condition means (two weather words × five wordings × two models × four temperatures). All 80 means used the same 731 fully observed mask–seed blocks, giving 58,480 replies. The model main effect accounted for 56.4% of between-condition variation in question-mark rate, wording for 19.3%, and the weather-by-wording interaction for 9.5%. Wording accounted for 61.0% of between-condition variation in checking words. The temperature main effect accounted for 0.03% and 0.56% in the two respective measures. Using variation across individual replies as the denominator, all 80 condition means together accounted for 46.5% and 22.0%. Opposite or conditional temperature effects can average out. [All 15 factorial terms for each measure](tables/factorial.csv)

Weighting each mask equally on the 731 shared blocks, the 32 masks containing GentleField had higher question-mark rates than the 32 without it in all 48 mini cells (twelve inputs × four temperatures, +3.41 to +74.73 points). Luna had 42 positive, two tied and four negative cells. For “It might rain” at temperature 0.8, the difference was +65.30 points for mini and +2.86 for Luna. Across these particular 64 masks, GentleField is on exactly when an odd number of ThresholdField, GroundField and DriftDrive are on. Isolating its contribution from that three-way interaction requires additional masks. [Equal-weight Field estimates](tables/fields.csv) · [Design columns](../protocol.json)

## Missingness and reproduction

Of 768 mask–seed blocks, 37 contained all 1,101 missing slots. The first 64 blocks in submission order contained 1,099 of them. There were 932 connection errors, 168 unsealed outcomes and one HTTP error. The 731 complete blocks retain all 64 masks and eight to twelve seeds per mask. The bounds hold the planned denominator fixed and retain partially observed arms. The reading tables also give bounds requiring the same unresolved input–reply form to receive the same label everywhere it occurs. The data cover twelve specific originals, with one wording per weather–stance cell and two automated readers. [Source coverage](../results/coverage.json) · [Analysis inventory](tables/inventory.json)

The first command reproduces the secondary tables from the shareable slot and phrase-hash data. The second independently checks the principal results with SQLite. The third checks the phrase extraction against all original replies in the local archive. Matplotlib renders the figure from the aggregate tables.

```sh
python3 -I -S experimental/weather-utterances/secondary/analyze.py verify
python3 -I -S experimental/weather-utterances/secondary/check_headlines.py
python3 -I -S experimental/weather-utterances/secondary/extract_phrases.py verify
python3 experimental/weather-utterances/secondary/figure.py
```
