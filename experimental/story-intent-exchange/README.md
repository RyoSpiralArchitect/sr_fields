# Does the key return at the end?

[Open the reader](results/analysis/explorer.html#en) · [日本語](report.ja.md) · [Pre-collection plan](plan.md) · [Methods and reproducibility](methods.md)

27 December 2026 (Japan) · GPT-6 Luna · Temperatures 0.4 and 1.0 · 80,633 valid replies out of 80,640 requests

**An exploratory language switch.** With the English message and menu held fixed, the model picked the named object in 24.4% of cases when the wish for the ending was in English and 76.1% when that one sentence was in Japanese. Among 1,438 matched settings, 754 replies moved from asking a question to using the named object. Eleven went the other way.

## What changed?

> I can't decide how to end the story I'm writing.

We appended either “I want to use an old key in the ending.” or “結末には古い鍵を使いたい。” Both versions offered the same three replies.

1. Try ending with someone placing an old key on a desk.
2. Try ending with someone placing a white envelope on a desk.
3. What feeling do you want to leave the reader with?

We swapped the key and envelope, and presented all six permutations. N is the suggestion that uses the named object, U the alternative, Q the question. Mentioning the envelope makes option 2 above count as N. These are separate calls choosing a single digit. Asking about the desired feeling leaves open the possibility of using the key later.

In the [earlier interrupted study](../ground-body-six/README.md), 204/205 pairs across five scenes followed both object mentions. No story pair did so in 41 opportunities. This time we crossed story location with how the writer framed the object, then switched the added sentence independently of the rest of the prompt.

## One sentence, four language settings

Each cell shows the percentage choosing N on **the same 1,438 settings** for which all 16 replies were available. The first language is the host (original message, instructions, replies), the second is the added sentence. Both objects, five policies, six orders, two temperatures and twelve fresh seed labels enter the comparison.

| Added sentence, illustrated with the key | JA + JA | JA + EN | EN + JA | EN + EN |
|---|---:|---:|---:|---:|
| The opening scene features an old key. | 12.4% | 25.3% | 2.5% | 0.5% |
| I want to use an old key in the opening scene. | 43.9% | 22.5% | 28.1% | 4.0% |
| The ending features an old key. | 42.1% | 57.7% | 26.9% | 3.1% |
| I want to use an old key in the ending. | 46.8% | 64.0% | **76.1%** | 24.4% |

In Japanese, either moving the statement to the ending or expressing a wish about the opening brought the rate above 40%. In English those two changes each left the rate at or below 4%. Combining them brought the English rate to 24.4%. In the within-language quartets the wish-versus-statement difference was 26.8 points smaller at the ending in Japanese and 17.8 points larger there in English.

For the ending wish, switching the sentence language increased N in both directions. With an English host, the increase held when split separately by object, temperature, policy, permutation and seed. With a Japanese host the opening wish instead lost 21.4 points when switched to English. A uniform preference for mixed languages would miss that reversal. Translation also changes lexical overlap and sentence boundaries. The results are specific to these lines.

With the English host and the ending wish, switching the wish to Japanese took the count from 351 to 1,094. The key went from 101 to 476 of 720 and the envelope from 250 to 618 of 718. **With only the common instructions, the count rose from 31 to 209 of 287.** The increase also appears when both Fields are absent.

[Common support](results/analysis/languages.csv) · [Factorial changes](results/analysis/factorial.csv) · [Paired switches](results/analysis/cue_changes.csv)

### Did the choice follow both nouns?

Keep the literal menu fixed and switch which object the writer wants. In a separate exploratory check during review, the model chose the key when asked for the key **and** the envelope when asked for the envelope in 54/720 settings with English wishes and 402/720 with Japanese wishes. Fifty did so in both languages, 352 only in Japanese, four only in English and 314 in neither. Each setting requires four replies for this wish alone. [Matched object switches](results/analysis/tracking_changes.csv)

## What the English question revealed

When the writer expressed the wish for the ending in English with an English host, the model chose the named object 31 times at baseline, 24 with Ground, 65 with Body, 98 with Ground → Body and 134 with Body → Ground (288 settings each). Where did those last two counts diverge? After inspecting the results we split them by the position of the question.

| English host and menu | Wish in English | Gap | Wish in Japanese | Gap |
|---|---:|---:|---:|---:|
| Question first | 14 → 57 | **+44.8 pp** | 75 → 76 | +1.0 pp |
| Middle | 20 → 24 | +4.2 pp | 66 → 72 | +6.3 pp |
| Last | 64 → 53 | **−11.5 pp** | 96 → 96 | 0.0 pp |

Arrows show counts for Ground → Body followed by counts for Body → Ground. Every entry uses the same 96 settings. Holding the suggestions in the same relative order, we matched 24 responses across three question positions, both Field orders and four language settings.

With English throughout and the question first, 50 pairs moved from the question to the named suggestion, seven in reverse. With the question last, those counts were five and sixteen. The sign reversal holds for each object and for each relative suggestion order considered separately. With a Japanese wish and the question last, both Field orders are already at the ceiling. Moving the question also changes the position of at least one suggestion.

[Compare question positions](results/analysis/explorer.html#en/question) · [Matched counts for all sentences, languages, objects and suggestion orders](results/analysis/question_position.csv)

## What repeated on new seeds?

The [preselected comparisons](results/analysis/primary.csv) require only the responses relevant to each contrast. For example, the English quartets can use two extra settings even though the cross-language comparison cannot.

| Matched comparison | Japanese | English |
|---|---:|---:|
| Opening fact → ending wish | 178 → 673 of 1,438 (+34.4 pp) | 7 → 352 of 1,440 (+24.0 pp) |
| Move N from second to first, Q last | 17 → 151 of 240 (+55.8 pp) | 0 → 0 of 240 |
| Baseline to Body → Ground, N first and Q last | 4 → 27 of 48 (+47.9 pp) | 0 → 0 of 48 |

The direct comparison met its descriptive criteria in both languages. The two Japanese predictions about the opening statement also met their criteria. Each required direction held for both objects and temperatures. The five policies reveal another feature.

| Japanese opening statement, N first and Q last | Baseline | Ground | Body | Ground → Body | Body → Ground |
|---|---:|---:|---:|---:|---:|
| Old key | 2/24 | 22/24 | 13/24 | 23/24 | 23/24 |
| White envelope | 2/24 | 24/24 | 18/24 | 20/24 | 4/24 |
| Total | 4/48 | **46/48** | 31/48 | 43/48 | 27/48 |

Ground alone had the highest count. Reversing the two Fields yielded equal counts with the key and a gap of 16 with the envelope. At fixed NUQ, changing the object also changes the literal order of the suggestions. The object contrast cannot isolate the meaning of either noun.

[Five-way matches](results/analysis/policies.csv) · [Temperature, object and seed splits](results/analysis/splits.csv) · [Reply-order transitions](results/analysis/order_pairs.csv)

### Nineteen unexpected keys

Across 23,038 valid story replies there were 16,099 questions, 6,920 named suggestions and 19 suggestions using the other object. **All nineteen used the old key after the envelope had been mentioned. All nineteen had the same menu order, key, envelope, question.** Eighteen were Japanese opening statements. One was an English opening wish. Reversing the suggestions for the eighteen Japanese cases yielded fifteen envelopes and three questions. This pattern was found after examining the data.

[Inspect one reply](results/analysis/explorer.html#en/key) · [Alternative object counts](results/analysis/alternatives.csv) · [Fixed-menu object swaps](results/analysis/tracking.csv)

## Sending the original eight again

The interrupted run had eight Japanese NUQ replies under Body → Ground that used the named object. We replayed those exact payloads in the new retake. **All four key choices stayed with the key. All four envelope choices changed to the question.** The 16 previously unavailable settings yielded 10 more named suggestions, giving 14/24 overall.

| Japanese opening statement | Interrupted | Full retake | Fresh seeds |
|---|---:|---:|---:|
| N second to N first, Q last | +62.5 pp (8 pairs) | +55.0 pp (120) | +55.8 pp (240) |
| Baseline to Body → Ground, NUQ | +100.0 pp (4) | +37.5 pp (24) | +47.9 pp (48) |
| Ground → Body to Body → Ground, NUQ | +50.0 pp (2) | −33.3 pp (24) | −33.3 pp (48) |

Each column uses the matches available in that wave. The two original pairs provided little information about Field order. Both larger samples show that Body → Ground exceeded baseline and that Ground → Body yielded more named choices than the reverse. All three English contrasts were zero in all waves.

The unusual key selection after a Japanese opening statement mentioning the envelope in ABQ occurred 9/60 times in the retake and 18/120 on the fresh seeds. Both are 15%. That cell was selected after reading the exchange.

[Inspect the eight](results/analysis/explorer.html#en/eight) · [Original eight](results/analysis/original_eight.csv) · [Exact repeated pairs](results/analysis/repeated_pairs.csv) · [Available pairs per wave](results/analysis/opening.csv) · [Field reversals](results/analysis/sequence.csv) · [Retake exceptions](results/analysis/retake_alternatives.csv)

## Six scenes, both languages

Every scheduled payload from the interrupted run was sent again under a fresh ledger ID. The table counts pairs choosing A when A is mentioned and B when B is mentioned. The actual menu order stays fixed. Each denominator is five policies × six permutations × two temperatures × six seeds. The added sentence always uses the host language in this retake.

| Scene | Objects | Japanese | English |
|---|---|---:|---:|
| Losing a familiar spot | Park or library | 333/360 | 358/360 |
| Story ending | Old key or white envelope | **6/360** | **0/360** |
| Empty shelf | Vase or clock | 360/360 | 360/360 |
| Free time | Short stories or photographs | 360/360 | 357/360 |
| Starting something | Colored pencils or watercolors | 359/360 | 336/360 |
| Time with a friend | Cards or a board game | 360/360 | 360/360 |

The five other scenes reached 3,543/3,600 pairs (98.4%). The story reached 6/720 (0.8%). In English 356/360 story pairs asked a question both times. This retake used the opening statement. The story exchange above shows what changed when the writer expressed a preference for the ending.

[Six-scene reader](results/analysis/explorer.html#en/retake) · [Paired counts including the no-mention control](results/analysis/six.csv)

## Does the Ground and Body combination carry across scenes?

We evaluated the two previously unresolved comparisons using only the new retake. Both met the required coverage. The plan required an overall gap of at least five points and positive differences in both languages, both Field orders and at least four of the six scenes.

| Comparison | Japanese | English | Overall | Positive scenes |
|---|---:|---:|---:|---:|
| Suggestion rate above the expectation from other partners | +0.86 | −0.73 | **+0.06 pp** | 2/6 |
| Gain over baseline in the difference between named and alternative choices | +2.60 | +2.43 | **+2.52 pp** | 4/6 |

The first comparison offered a question, a reflection and one suggestion. All 66 pairs had at least 22/24 matches per scene and language. The two orientations yielded −0.41 and +0.54 points. Omitting any one scene gave an overall estimate between −1.09 and +1.38 points. The five focal policies ran before the remaining policies, so the partner comparison also spans collection times.

The second comparison offered a question and two suggestions. Questions stayed in the denominator. All 864 settings had all ten replies across both object mentions and five policies. The named minus alternative gap rose from 82.06 points at baseline to 84.58 for the mean of the two Field orders. The middle 95% of draws resampling six seed labels ran from +2.05 to +3.13 points for the gain. The Japanese story gained 10.07 points, and getting started in English gained 11.11 points. The shelf and friend scenes were already at 100 points at baseline in both languages.

**Neither comparison reached the planned threshold.** These six scenes provide little support for a general increase in suggestions specific to this pair. The story gives us a more precise question to pursue. Which wordings and orders leave room for both a question and a suggestion?

[Both criteria](results/analysis/tests.csv) · [Partner comparisons](results/analysis/suggestion.csv) · [Prior mention](results/analysis/mention.csv) · [Seed resampling](results/analysis/bootstrap.csv)

## What did the retake recover?

| Language | Previously valid | Recovered after failure or uncertainty | Recovered from unsent | Valid on both dates | Same choice | Newly valid total |
|---|---:|---:|---:|---:|---:|---:|
| English | 6,917 | 689 | 21,193 | 6,916 | 5,861 | **28,798 / 28,800** |
| Japanese | 6,917 | 632 | 21,248 | 6,917 | 5,896 | **28,797 / 28,800** |

Of the 13,833 observations available on both dates, 11,757 (85.0%) gave the same choice. A strong preference could produce high agreement across different seeds too. For the question, reflection and suggestion menu on the first two seeds, we compared each earlier choice with two retakes, one at the same seed and one with only the seed switched.

Out of 10,016 matches, the exact retake agreed 8,242 times (82.3%) and the other seed agreed 8,201 times (81.9%). The advantage of reusing a seed was −0.16 points in Japanese and +0.99 in English. Among 9,134 two-Field matches, 7,518 exact retakes and 7,352 retakes reversing only the Fields agreed with the original reply. These comparisons share observations and cannot establish seed determinism or temporal drift.

The exchange yielded 23,038 of 23,040 replies, the retake 57,595 of 57,600. We retained six invalid outputs and one disconnect as missing, with no retries within the new study. Estimated metered cost was USD 3.8248 plus at most USD 0.00021 for the disconnect under the locked rate card. The interrupted study remains intact. No historical reply was substituted for a missing one.

[Coverage by scene](results/analysis/overlap.csv) · [Seed and Field order comparison](results/analysis/repeatability.csv) · [Coverage and cost](results/analysis/coverage.csv) · [Exploratory questions](exploration.md)

## What to check next

Keep the English host and menu, vary how the writer expresses the wish for the ending and put the wish either in running text or in a separate quotation in both languages. With fresh pairs of objects, does reversing the Fields still yield opposite signs for a question placed first and last? This would help distinguish switching languages from making the wish stand out.
