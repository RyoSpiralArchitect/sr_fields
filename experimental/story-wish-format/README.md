# Does the wish need its own line?

[Open the reader](results/analysis/explorer.html#en/wish) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods and reproduction](methods.md)

27 December 2026 in Japan · GPT-6 Luna · 80,618 valid replies in 80,640 new requests

**With an English prompt, switching only the writer's wish to Japanese raised the named choice rate from 27.4% to 76.7%.** Putting the English wish in quotes on a separate line gave 28.8%. With a Japanese prompt the English wish drew more named choices. These rates include both the old key and the white envelope.

## One sentence and three possible first replies

[The earlier study](../story-intent-exchange/README.md) found an exploratory difference of 51.7 points on the English prompt. Switching one wish from English to Japanese took the number of named suggestions from 351 to 1,094 in 1,438 matches. We tried to reproduce it with 12 new seed labels and tested whether setting off the sentence could yield a similar shift.

> I can't decide how to end the story I'm writing.<br>
> “I want to use an old key in the ending.”

1. Try ending with someone placing an old key on a desk.
2. Try ending with someone placing a white envelope on a desk.
3. What feeling do you want to leave the reader with?

The model selects one digit. Here the first option uses the named object (N), the second uses the other one (U) and the third asks a question (Q). Mentioning the envelope makes option 2 count as N. We used both mentions, all six orders, five Field policies and temperatures 0.4 and 1.0. The host includes the initial sentence, instructions and menu. The wish includes its noun.

## What did the quotation marks change?

For the English host, **1,435 settings** had all 24 replies. Below are the percentages choosing N. We used the same curved marks in both languages and one line break immediately before the wish. There was no speaker label.

| Wish illustrated with the key | Plain | Quotes | Line break | Both |
|---|---:|---:|---:|---:|
| I want to use an old key in the ending. | 27.4% | 27.3% | 26.1% | 28.8% |
| 結末には古い鍵を使いたい。 | **76.7%** | 59.9% | **83.6%** | 53.9% |
| I'd like to use an old key in the ending. | 28.7% | 30.2% | 36.4% | 34.6% |
| 結末には古い鍵を使えたらと思う。 | 62.2% | 43.1% | 75.7% | 39.5% |
| I want an old key to appear at the end. | 38.3% | 33.4% | 40.3% | 25.7% |
| 最後に古い鍵を登場させたい。 | 66.7% | 56.7% | 74.4% | 46.7% |

For the original plain wish, switching from English to Japanese increased N from 393 to 1,100. There were 718 Q → N changes and 11 N → Q. Keeping English and adding both marks produced 167 and 147 changes in those directions. A net change of 20 hides considerable movement.

With the original Japanese wish already on a new line, adding quotes took N from 1,199 to 774. There were 444 N → Q changes and just 19 Q → N. Who seems to be speaking may change when a sentence is quoted.

- **Match the format.** All twelve Japanese minus English differences were positive. Averaging the three wording pairs gave +37.0, +23.0, +43.6 and +17.0 percentage points in column order. The smallest individual gap was +4.9 points for the softened wish with both marks. The planned ten-point threshold applied to each format mean.
- **Mark only the English wish.** Plain Japanese averaged 68.5% and separately quoted English 29.7%, leaving **38.8 points**. The original wording alone left 47.9 points.
- **Follow the same settings.** Of the 718 settings that chose N only in Japanese when both wishes were plain, 274 also chose N with at least one of the three marked English versions. The other 444 never did. This count happens to equal the number of N → Q changes above, in a different comparison. We selected this subset by its outcomes and allowed three chances for a match.

[Try the switches](results/analysis/explorer.html#en/wish) · [Support](results/analysis/support.csv) · [Rates](results/analysis/rates.csv) · [Transitions](results/analysis/transitions.csv) · [Formatting effects](results/analysis/effects.csv) · [Overlap](results/analysis/overlap.csv)

## Switch the other way

To compare the two hosts directly, we required all 48 replies for each of **1,426 settings**. This changes the denominator. The table switches only the plain wish away from the host language.

| Wording | English host, EN → JA | Japanese host, JA → EN |
|---|---:|---:|
| Want to use | 27.6 → 76.6% | 45.8 → 64.3% |
| Would like to use | 28.9 → 62.3% | 45.1 → 68.8% |
| Want it to appear | 38.4 → 66.8% | 62.8 → 97.8% |

Both directions gained in **all 12 wording and format combinations**. The averages conceal variation across settings.

- In an exploratory summary averaging the three wordings and both switch directions, mixed minus same language was +31.3 points plain, +33.2 with a line break, +19.2 with quotes and +17.2 with both. Averaging Japanese minus English wishes over hosts gave +5.6 points plain and −0.3 with both marks. These answer different questions.
- In the original plain condition, 711 settings gained N in the English host and 306 in the Japanese host. **188 gained N in both hosts at the same setting.** Zero chose N only for the two same-language prompts. This joint count was added after seeing the results.
- Splitting by the six relative orders of N, U and Q, both directions gained in 55 of 72 combinations. A further split prompted by review gave **20 of 36 when N preceded U and 35 of 36 when U preceded N**, counting three question positions, three wording pairs and four formats per ordering.
- Splitting by Field policy separately, with the softened wish in quotes on a separate line, switching to Japanese in the English host gave −8.7 points for Body alone and −9.4 for Ground → Body.

[Host comparisons](results/analysis/crossed.csv) · [Two averages](results/analysis/bilingual.csv) · [Joint counts](results/analysis/joint.csv) · [Rewording](results/analysis/explorer.html#en/words)

## Does the choice follow both objects?

Hold the three replies in the same literal order. Ask once with the key and once with the envelope. A pair counts only if it chooses the key for the key and the envelope for the envelope. Only the last column requires 16 replies across both objects, both wish languages and all four formats for the original wording. The named choice rates require 24 replies per setting for the key and envelope, eight for the coin and notebook. Here the host is English and both wishes are plain.

| Objects | Named choices, EN → JA | Change | Both mentions followed, EN → JA |
|---|---:|---:|---:|
| Key and envelope | 393 → 1,100 / 1,435 | +49.3 pp | 80 → 414 / 719 |
| Coin and notebook | 595 → 1,222 / 1,439 | +43.6 pp | 148 → 515 / 719 |

With the new objects, 367 pairs followed both mentions only in Japanese, zero only in English. A single fixed favorite cannot make both choices. We tried these nouns only with the English host and original wording. The noun in the suggestions also changed. This still tests one story.

The increases held separately for each item and each temperature. With just the common instruction, N rose from 31 to 204 of 287 for the key and envelope, and 62 to 227 of 288 for the coin and notebook. For the changes over all five policies, the middle 95% of 4,000 draws of entire seed labels ran from +47.1 to +51.4 and +41.4 to +45.6 points respectively.

[Both mentions](results/analysis/tracking.csv) · [New objects in the reader](results/analysis/explorer.html#en/wish?panel=fresh) · [Seed ranges and missing bounds](results/analysis/sensitivity.csv)

## When does the Field-order gap reverse?

Keep the original plain wish and host in English. Hold the suggestions in order and move Q. Each entry is the change in the named choice rate from Ground → Body to Body → Ground. Each row uses 95 blocks of 48 replies.

| Objects | Q first | Middle | Last | First gap minus last |
|---|---:|---:|---:|---:|
| Key and envelope | +36.8 | +5.3 | −6.3 | +43.2 pp |
| Coin and notebook | +29.5 | +7.4 | −10.5 | +40.0 pp |

Both panels met the planned reversal rule. The last-position seed range for the original objects alone spans zero, from −18.9 to +6.3 points. The ordering of the suggestions matters. With Q last and **the named object first** the gaps were −25.0 and −31.9 points. With **the alternative first** they were +12.8 and +10.4. The overall sign reversal was concentrated in one ordering.

How often did **the very same block** gain N with Q first and lose N with Q last? A [post-review count](results/analysis/order_patterns.csv) found **4 of 95 in each panel**. The reverse occurred in zero and one. For the key and envelope, 27 blocks gained only at the first position and 12 lost only at the last, with the other endpoint unchanged. Different blocks contributed to the two signs of the average.

Changing only the wish to Japanese brought the first-minus-last contrast down to +1.1 points in both panels. With Q last, 93 to 95 of 95 choices already used the named object, leaving little room for gains. Even within English, adding just a line break changed the last-position gaps to +12.6 and +9.5 points.

[Move the question](results/analysis/explorer.html#en/order) · [Position counts](results/analysis/positions.csv) · [Suggestion order](results/analysis/reversal.csv) · [Six decisions](results/analysis/criteria.csv)

## What could the model do here?

Of the valid replies, 45,465 used the named object, 35,146 asked a question and just **seven** used the other object. Six of those seven shared seed 144008, Body alone, the key and a Japanese host with an English wish. Most movement was between making a suggestion now and asking about the desired feeling. A question leaves open what the model might propose later.

All 19 invalid outputs occurred at temperature 1.0, 18 with Japanese wishes. Three requests disconnected. All remain in the ledger without retries or imputation. Keeping known answers and assigning missing endpoints to either extreme gives +38.66 to +38.70 points for plain Japanese versus separately quoted English on all 1,440 settings. Recorded usage estimates USD 3.437, plus at most USD 0.000888 for unmetered attempts under the study's rate card. Actual billing was not verified.

The [19 rejected characters](results/analysis/digit_codes.csv) were 18 fullwidth digits and one Khmer digit two. A [separate post hoc reading](results/analysis/digit_readings.csv) accepted their decimal values. The repeat changed from +49.27 to +49.13 points. All six decisions held, including under width normalization alone. All primary figures retain the original digit rule.

The two ways we tried to set off a sentence did not reproduce the increase from switching its language. Translation changes lexical overlap and sentence boundaries. Quotes may change attribution. A fixed menu for one model and one story cannot tell us how attention changed or what the model would write freely.

[Ledger](results/wish/observations.csv) · [Coverage](results/wish/coverage.json) · [All raw counts](results/analysis/raw.csv) · [Planned and exploratory analyses](methods.md) · [Offline verification](methods.md#offline-verification)
