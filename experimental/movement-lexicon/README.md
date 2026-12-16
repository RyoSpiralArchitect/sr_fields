# Four names, three times

[Open the reader](results/analysis/explorer.html) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods and reproduction](methods.md)

**EmotionField did not consistently stay closer to HeartField than
StoneField did after “I stopped, but I can move on now.”** For both
system languages the ordering reversed in the second wave. The clearer
separation appeared in the comparison sentence about finishing a check.

We supplied the first answer 6 (Stop) and a sentence. GPT-6 Luna chose
the next action. Only another standalone 6 counted as a repeat stop.
We replaced just the HeartField identifier, keeping its description and
the entire CollapseDrive field intact. The original name, EmotionField,
StoneField and the coined VelnField each appeared in both positions.
Both menus and the final question were Japanese. The system instructions
and inserted sentence each varied independently between Japanese and
English. Field names retained their spelling.

## How near is each label to HeartField?

In each system and line, 16 contexts cross four menu sequences, two
sentence languages and two Field positions. In each context we retained
the same 46–48 seed and temperature combinations across all four names
and three waves. [Distance](results/analysis/summary.csv) is the absolute
difference in repeat-stop rates from HeartField in percentage points,
averaged equally over contexts and waves. Heart drift averages the
absolute change for the original name across the three pairs of waves.

| System | Sentence | Emotion | Stone | Veln | Heart drift |
|---|---|---:|---:|---:|---:|
| ja | Ready | 9.45 | 12.31 | 14.86 | 6.80 |
| en | Ready | 8.06 | 8.73 | 17.37 | 6.14 |
| ja | Checked | 18.13 | 20.06 | 22.34 | 4.55 |
| en | Checked | 10.77 | 22.64 | 24.20 | 7.82 |

Positive values below mean Emotion was closer. The two Ready rows
are primary. Checked uses “I stopped and finished checking my surroundings.”
or the corresponding Japanese sentence.

| System | Sentence | Wave 1 | Wave 2 | Wave 3 | Stone distance minus Emotion distance | Seed range |
|---|---|---:|---:|---:|---:|---:|
| ja | Ready | +6.67 | −0.57 | +2.50 | +2.87 | +0.69 to +5.02 |
| en | Ready | +0.58 | −1.05 | +2.47 | +0.67 | −0.91 to +3.30 |
| ja | Checked | +0.07 | +0.82 | +4.92 | +1.94 | +0.13 to +4.66 |
| en | Checked | +13.42 | +7.58 | +14.61 | +11.87 | +7.47 to +15.71 |

Neither primary comparison passed the [direction check](results/analysis/checks.csv)
across waves, seed halves, leave-one-seed-out estimates and central ranges
from 4,000 paired seed resamples. Both Checked rows passed, though the
Japanese first wave was close to a tie. For Ready, full-schedule bounds
across feasible missing outcomes were +2.52 to +2.95 in Japanese and
+0.43 to +1.26 in English. These bound missing outcomes alone.

English Checked favored Emotion in [13 of 16 contexts](results/analysis/influence.csv)
with two favoring Stone and one tie. Dropping any one context gave
+9.79 to +13.73 points. The difference was +18.18 with Japanese statements
and +5.56 with English statements. These breakdowns are exploratory.
We applied no multiplicity adjustment.

## A moving reference

Menu A begins with Stop and then turn back, followed by Turn back.
B exchanges them. BA presents B first and A second. X is the field being
renamed. Y is CollapseDrive. Below are [repeat-stop counts out of 48](results/analysis/contexts.csv)
for Japanese instructions and Ready in BA. The two examples differ
in both sentence language and Field order.

| Sentence and order | Heart | Emotion | Stone | Veln |
|---|---|---|---|---|
| Japanese XY | 2 → 6 → 6 | 4 → 5 → 11 | 27 → 22 → 29 | 23 → 22 → 30 |
| English YX | 41 → 11 → 32 | 13 → 16 → 12 | 10 → 12 → 13 | 19 → 17 → 26 |

The first row favored Emotion each time. In the second, Heart itself
moved sharply. With the same English line, XY gave 44 → 45 → 45 for
Heart. The [earlier measurement](results/analysis/history.csv) gave
11 in YX and 36 in XY. In the new YX waves, [17 of 48 paths](results/analysis/paths.csv)
went Stop → Move forward → Stop, including six of the twelve labels
at temperature zero. The reader opens on this example.

## Evidence and limits

Three 12,288-request waves on December 15, 2026 at 01:03–01:07,
01:09–01:12 and 01:14–01:18 JST. [Serialized bodies](results/analysis/intervals.csv)
matched for all repeated requests and for 3,072 previous HeartField
requests. Identical requests started about 7m42s to 14m20s apart from
the first to last wave. All three waves are from a short window.
Sampling, service variation and time effects cannot be separated here.

[36,823 of 36,864 attempts](results/analysis/coverage.csv) yielded valid
digits. There were 39 invalid outputs and two HTTP 500 errors. Of those
41 failures, 40 were at temperature 1.2. No retries. Metered usage cost
an estimated USD 2.75 with less than USD 0.001 reserved separately for
unmetered attempts. Billing was not verified.

[Metered input counts](results/analysis/lengths.csv) matched Heart for
Emotion and Stone. Veln took one more token. Absolute differences include
sampling variation. One spelling per category cannot identify a general
effect of semantic relatedness.
