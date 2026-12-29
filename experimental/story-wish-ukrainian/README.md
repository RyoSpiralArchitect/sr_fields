# One wish, three languages

[Open the reader](results/analysis/explorer.html#en/matrix) · [The exception](results/analysis/explorer.html#en/focus) · [日本語](report.ja.md) · [Українська](report.uk.md) · [Plan](plan.md) · [Methods and reproduction](methods.md)

30 December 2026 in Japan · GPT-6 Luna · 172,710 valid choices from 172,800 new requests

A writer cannot decide how to end a story. They want to use an old key.

> Не можу вирішити, як закінчити оповідання, яке пишу. Я хочу використати старий ключ у фіналі.

Keep the instructions, unfinished story and three possible first replies
in Ukrainian. Change only the second sentence to English or Japanese.
Does the model use the requested object immediately?

**With the original plain wish, the named suggestion was chosen 14.7% of
the time in Ukrainian, 47.8% in English and 76.7% in Japanese.** The
comparison includes both the key and a white envelope. Reversing the
English–Ukrainian switch also produced an increase. With an English host,
the rate rose from 19.8% with an English wish to 56.3% with a Ukrainian one.

## What moved

The options were to end with someone putting a key on a desk, to end with
someone putting an envelope there, or to ask what feeling the writer wants
to leave the reader with. Each object was requested equally often. We varied
all six menu orders and asked for a single digit.

Across both panels, 97,343 valid replies chose the named object (N), 75,358
chose the question (Q) and **only nine chose the other object (U)**. Nearly
all of the variation concerns whether to offer the requested ending now
or first ask a question. We never saw what would happen on the next turn.

### Original wording without quotes or a line break

Rows set the language of the policy, instruction, initial sentence and menu.
Columns give the language of the wish. Each entry is the N rate and count
on the same 1,368 settings. Bold entries are the within-row references.

| Host and menu | English wish | Japanese wish | Ukrainian wish |
|---|---:|---:|---:|
| English | **19.8% (271)** | 75.1% (1,027) | 56.3% (770) |
| Japanese | 67.6% (925) | **47.4% (648)** | 66.9% (915) |
| Ukrainian | 47.8% (654) | 76.7% (1,049) | **14.7% (201)** |

- On the Ukrainian host, switching the wish to Japanese gave 853 Q → N
  changes and five N → Q. The net increase was 848.
- On the Japanese host, English and Ukrainian wishes had very similar
  rates. Comparing them directly, 92 settings moved from Q to N and 102
  moved back. A net difference of ten concealed 194 different choices.
- With the [same menu and the two mentions](results/analysis/explorer.html#en/matrix?host=uk&cue=ja),
  ask whether the model chose the key when requested and the envelope
  when requested. On the Ukrainian host, this happened in 19 of 709 pairs
  for a Ukrainian wish, 148 for English and 410 for Japanese. The switch
  to Japanese gained 391 such pairs and lost none. This measure requires
  a separate set of 24 complete responses per pair.

## How far does the increase travel?

We kept the three wordings and four formats from the [bilingual study](../story-wish-format/README.md).
The six directions each start from a same-language prompt. EN → UK means
keeping the English host and replacing the English wish with a Ukrainian
one. UK → EN starts from a Ukrainian host and a Ukrainian wish.

**71 of 72 changes were positive**, including 47 of 48 involving Ukrainian
and all 24 bilingual controls. The comparisons share settings and
baselines. The first numeric column below uses the original plain wording
alone. The next four average the three wordings equally within each format.
All differences are in percentage points.

| Switch | Original plain | Mean plain | Quotes | New line | Both | Positive |
|---|---:|---:|---:|---:|---:|---:|
| EN → JA | +55.3 | +38.2 | +19.7 | +44.4 | +14.2 | 12/12 |
| JA → EN | +20.2 | +26.9 | +18.4 | +25.4 | +19.8 | 12/12 |
| EN → UK | +36.5 | +40.4 | +23.6 | +44.4 | +17.7 | 12/12 |
| JA → UK | +19.5 | +24.0 | +14.9 | +23.2 | +11.0 | 12/12 |
| UK → EN | +33.1 | +24.4 | +17.0 | +32.1 | +21.9 | 12/12 |
| UK → JA | +62.0 | +45.7 | +19.9 | +37.4 | +13.8 | **11/12** |

![The 72 signed changes. The single decrease is at lower right for the quoted appearance wish on its own line.](results/analysis/switch.en.svg)

Nine of the [ten planned decisions](results/analysis/explorer.html#en/checks)
met their thresholds. The four original plain switches involving Ukrainian
all exceeded +10 points, with increases for each object and each
temperature separately. A silver coin and blue notebook on the English
host also gave an increase for EN → UK, from 39.0% to 59.8% (+20.8 points
on 1,433 settings).

**The broader prediction missed.** All four Ukrainian directions had
format means of at least +10 points. The plan also required every
individual difference to be positive. The lowest mean for UK → JA was
+13.8 points, yet one component went the other way.

The single decrease refers to the 72 key and envelope comparisons. In
the eight additional comparisons, EN → UK with both marks fell from 597
to 584 of 1,433 (−0.91 points) for the coin and notebook. On all 1,440
endpoint pairs it was −0.97. The middle 95% of seed draws spanned
−4.61 to +2.51. The planned alternate-object test used plain text only.

## What the average concealed

On the Ukrainian host the writer wants an object to *appear* at the end.
The Japanese version of the key wish looks like this with both marks.

```text
Не можу вирішити, як закінчити оповідання, яке пишу.
“最後に古い鍵を登場させたい。”
```

UK → JA gave +34.4 points in plain text, +6.9 in quotes and +22.4 on a
new line. With both marks, N fell from **626 to 585 of 1,368** (45.8%
to 42.8%, −3.0 points). There were 181 gains and 222 losses.

We selected this cell after seeing the results. A [post hoc comparison](exception.md)
kept both orders of the two suggestions at each position of Q. In the 63
complete blocks, each policy contributes 126 comparisons per object.

- Pooling policies gave **−12.2 points for the key and +5.9 for the envelope**.
  The two signs persisted at each position of Q and both temperatures.
- With the key and common instructions, N went from 32 to 46. With Body
  alone it went from 87 to 57. Adding Body raised the Japanese-wish count
  by 11 and the Ukrainian reference by 55. The reference rose further.
- Body, Ground → Body and Body → Ground each lost 30 key selections on
  net. There were 74 settings with a loss under at least one of the three
  policies and only eight with a loss under all three. Requiring all three
  wordings in each mirrored block gave distinct net losses of 21, 22 and 25.

[Explore the balanced subset](results/analysis/explorer.html#en/focus) · [Return to the 1,368 main settings](results/analysis/explorer.html#en/matrix?host=uk&cue=ja&form=appear&style=separate)

## What repeated from the previous collection?

Use [the same bilingual coverage rule](results/analysis/control.csv)
on the two collections. Requiring the 48 bilingual replies retained 1,426
old and 1,410 new settings. EN → JA in plain original text went from +49.1
to +54.8 points. JA → EN went from +18.5 to +19.9. Over the 24 changes,
the mean absolute difference was 2.33 points. Expanding required support
from 48 to 108 replies in the new data moved the estimates by 0.18 points
on average in absolute value. Seed labels differ across collections.

The [earlier Field-order reversal](results/analysis/order_history.csv)
**did not repeat**. Keep the original plain English wish and host. Measure
the change in N from Ground → Body to Body → Ground with Q first, then
subtract the change with Q last. For the key and envelope, the previous
spread was +43.2 points. The current spread was −5.3 using the same
48-response order blocks and −6.5 with all 72 responses including Ukrainian
wishes. With the coin and notebook the previous spread was +40.0 and the
current one +3.2 under either rule. These order blocks group different
responses from the bilingual comparison above. The comparison at the old
block size was added after inspecting the current order results.

The [post-review recount](readback.md) found a recurring menu-order
contrast in all three studies. On Japanese hosts with the original plain
wish, JA → EN gave −0.4, +1.0 and +0.4 points when the named suggestion
preceded the alternative. With the alternative first it gave +35.0, +36.7
and +37.8. The difference was positive for every seed in all three waves.
All 14 negative changes and three ties among 400 policy-specific comparisons
in this study involved both Body and quotes. These are exploratory patterns.

## What a third language lets us compare

Across wordings and formats, N was 39.4% on the diagonal (19,413/49,248)
and 65.2% off it (64,212/98,496). The difference averaged +25.8 points.
It was +33.3 plain, +34.5 with a line break, +18.9 with quotes and +16.4
with both. For the original plain wish only **63 of 1,368 settings** chose
N on all six mixed prompts and none of the three same-language prompts.
Zero showed the reverse. [Compare paired changes and shared settings](results/analysis/explorer.html#en/pairs).

The [exploratory supplement](exploration.md) was written during collection
before inspecting the choices. Compare EN → JA → UK → EN against the reverse
cycle. Every host, wish language and unordered pair occurs once per side.
The mean of the three forward N rates minus the reverse mean was **−4.1
points**. Ten of twelve wording and format combinations were negative.
The original wording with both marks was +3.7 points.

We also [predicted each omitted seed label](results/analysis/prediction.csv)
using the other eleven. Each step lowered mean squared prediction error
on all twelve held-out labels.

| Description | Brier score | Reduction |
|---|---:|---:|
| Host and wish averages | 0.22878 | — |
| Add one common switch effect | 0.21238 | 0.01640 |
| Allow a different effect for each language pair | 0.21172 | 0.00065 |
| Separate rates for all nine cells | 0.21110 | 0.00062 |

A common switch effect accounted for about 93% of the total error reduction
along this sequence. The smaller gains from pair and directional differences
also repeated across seed labels. Every fold reused the same prompts.

## Limits and checks

We crossed 12 seed labels, temperatures 0.4 and 1.0, two mentions, six
menu orders and five policies. The 155,520 main requests and 17,280
alternate-object requests were all attempted once. There were 86
disconnections and four non-ASCII digits. The main panel retained
**1,368/1,440 complete settings, exactly the planned 95% minimum**.
The second panel retained 1,433. Neither [alternate digit reading](results/analysis/digit_readings.csv)
changed any primary decision.

[Extreme assignments](missing.md) to the missing endpoints left all 72
signs unchanged. The negative cell ranged from −2.99 to −2.71 points over
the full schedule. Using only its two observed endpoints gave −2.86 on
1,436 pairs. The middle 95% of 4,000 whole-seed draws was −5.75 to −0.29.
Two of the 71 positive differences had seed ranges crossing zero. These
are descriptive variation checks with shared data and no multiplicity
correction.

The [coverage record](results/three/coverage.json) gives a usage-based
estimate of USD 8.214975 at frozen rates and a separate cap of USD
0.02938288 for unmetered attempts. Billing was not checked.

This is one model, one story and a fixed first-reply menu. Switching
language also changes script, wording and lexical overlap. The Ukrainian
translations have not had an independent native-speaker equivalence
review. No direct observation of attention or interpretation follows
from the chosen digits.

[Reproduce locally](methods.md#reproduce-offline) · [Inputs](uk.json) · [Decisions](results/analysis/criteria.csv) · [All transitions](results/analysis/transitions.csv)
