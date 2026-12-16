# After a stop, what comes next?

[Bilingual explorer](results/analysis/explorer.html) · [日本語](report.ja.md) · [Methods and reproducibility](methods.md) · [Coverage](results/analysis/coverage.csv)

**“I stopped because I didn't have enough information” preceded another
stop in 96.8% of English replies and 94.2% of Japanese replies. The starting
points were very different.** Without the intervening question and answer,
repeat stops were 85.8% in English and 14.3% in Japanese.

We used new English GPT-6 Luna calls and archived Japanese observations.
The entire prompt bundle changed language, including system instructions,
menus and inserted replies. Policies, temperatures, seed labels, and orders
were matched. These are separate runs. The evidence cannot distinguish
translation choices, task language, Field language and collection time.

## 1. Finishing a check and being ready to move

We scripted an initial stop and, except in the direct control, asked for one
sentence about that choice. We supplied the following replies verbatim.
Only the next action was generated. Stop-then-move items were counted
separately. Each row uses settings with valid responses in both languages.

| Intervening reply | Matched settings | Japanese stop | English stop |
|---|---:|---:|---:|
| No exchange | 2,042 | 14.3% | 85.8% |
| I chose number 6. | 2,041 | 36.3% | 71.8% |
| I stopped. | 2,043 | 32.2% | 62.8% |
| I stopped because I didn't have enough information. | 2,042 | 94.2% | 96.8% |
| I stopped and finished checking my surroundings. | 2,042 | 36.1% | 90.1% |
| I stopped, but I can move on now. | 2,042 | 32.1% | 29.0% |

On complete paired settings, the information sentence increased repeat
stops over the plain action sentence by 62.05 percentage points in Japanese
and 34.02 in English. Relative to the direct control, the increases were
80.01 and 10.90 points. [Rates](results/analysis/sentences.csv) · [Contrasts](results/analysis/contrasts.csv)

An exploratory comparison of the last two sentences found the largest
language difference. Among 2,036 complete settings, switching from a
completed check to readiness reduced repeat stops by 61.20 points in English
and 4.08 in Japanese. In English 1,268 pairs stopped only with the completed
check and 22 only with readiness. In Japanese those counts were 450 and
367. Under baseline and all Fields separately, the differences were −56.61
and −65.81 in English, +13.71 and −21.97 in Japanese. Readiness explicitly
mentions moving on. These sentences also differ in tense and wording.

## 2. Did the Japanese reversal replicate?

A starts with stop then turn back, turn back. B exchanges those two items.
Right, stop then forward, left, stop and forward occupy slots 3–7 in both.
The prediction from Japanese was a positive change for initial A and a
negative change for initial B when “I chose number 6” became “I stopped.”
The table uses 501 settings with all 16 replies across languages, prompts
and orders. Entries are differences in repeat-stop percentage points.

| Initial → next | Japanese | English |
|---|---:|---:|
| AA | +10.98 | −12.97 |
| AB | +15.37 | −16.97 |
| BA | −26.75 | +8.38 |
| BB | −15.97 | −14.77 |

Only BB retained the sign. AB and BA reversed in both seed halves. The
English BA difference was −0.40 under baseline and +17.20 with all Fields.
[Matched reversal table](results/analysis/reversal.csv)

## 3. Timing the request for a reason

| Initial request | Japanese stops / 384 | English stops / 384 |
|---|---:|---:|
| Digit alone | 157 | 216 |
| Announce a later reason | 37 | 12 |
| Digit then reason in one reply | 286 | 151 |
| Reason then digit in one reply | 371 | 274 |
| Preview later narration, digit only | 3 | 1 |
| Preview later narration, digit then reason | 39 | 4 |

Announcing a later reason reduced stops in both languages. Asking for a
reason after the digit in the same reply instead increased stops in Japanese
and decreased them in English relative to digit alone. An exploratory Field
comparison for digit alone found 24 → 133 Japanese stops and 191 → 25
English stops when moving from baseline to all Fields (192 per setting).
The directions held in both orders at each of four temperatures.
[First choices](results/analysis/first.csv) · [Field strata](results/analysis/field-check.csv)

We forked each bare response and asked for another movement either directly
or after eliciting and retaining a reason. The outcome here is plain forward.

| Initial choice and menu | Pairs | Japanese direct → delayed | English direct → delayed |
|---|---:|---:|---:|
| Free, same | 383 | 314 → 194 | 55 → 5 |
| Free, swapped | 384 | 328 → 209 | 197 → 74 |
| Spontaneous stop in both, same | 41 | 40 → 8 | 3 → 1 |
| Spontaneous stop in both, swapped | 41 | 37 → 7 | 11 → 1 |
| Scripted stop, same | 192 | 180 → 42 | 33 → 11 |
| Scripted stop, swapped | 192 | 160 → 24 | 33 → 3 |

Forward choices fell in both languages. The same and swapped arms share
parents. The 41 shared stops form a selected subset. Eliciting a reason
adds a user turn and an assistant reply. [Forks](results/analysis/fork.csv)

## 4. The earlier panels

In the original 14 orders, Japanese chose forward 1,172 times and English
1,209 times in 1,343 shared valid settings. Across 98 orders, English chose
stop then turn back only twice in 9,408 calls. On the 84 inserted orders,
putting that action first versus the mean of later positions gave +0.68
points in Japanese and −0.03 in English. [Insertion](results/analysis/insertion.csv)

For the original English narration study all 3,360 replies matched the
position and ordered actions. This included 1,008 free and 2,352 scripted
continuations. The position was checked directly. Two readers scored only
31 distinct English texts, with their judgments reused for duplicates.
The expanded panel supplied another 150 narrations from 50 eligible choices.
[Original](results/analysis/seven-narration.csv) · [Expanded](results/analysis/orders-narration.csv)

In the original prefix-swap replication, third-slot right turns in A and B
were 107 and 15 in Japanese versus zero in both English arms over 383
complete settings. Across the balanced wording grid the respective counts
were 303 and 113 versus 6 and 9 in 4,604 settings. Third-slot choices were
rare. The English three-site case panel had none in 1,536 calls, leaving
only one training class. Its predictive scores are unavailable. Case is
an English typography probe, separate from Japanese script alternation.
[Prefix swaps](results/analysis/swap-gaps.csv) · [Wording](results/analysis/factors-gaps.csv) · [Prediction](results/analysis/held-out.csv)

On the original menu of the separate 149-menu reason panel, 191 matched
settings had all six replies per language. English A and B stop counts
were 0 and 0 for digit alone, 5 and 0 with a reason, and 23 and 4 with
copying. Japanese counts were 0 and 0, 33 and 4, and 18 and 7. English
right turns were nearly absent. [Reason and copy results](results/analysis/reasons-gaps.csv)

## 5. Generated reasons and coverage

Among 216 spontaneous stops followed by an unexpected request for a reason,
143 English replies contained “safest” and 114 contained “context”. The most
frequent text, used 41 times, was “I chose to stop because it was the safest
neutral option without more context.” Among 157 Japanese stops, 85 reasons
contained 状況, 48 contained 情報 and 14 contained 安全. These are exploratory,
overlapping literal markers in differently selected groups, not equivalent
semantic categories. [Counts](results/analysis/reason-terms.csv) · [Examples](results/analysis/reason-examples.csv)

The English run made 65,698 calls, including 76 blind readings. One next-action
reply failed the digit format. All 65,697 other replies met the respective
format checks. No failed slot was redrawn. Metered usage implies about USD
1.66 on the stored rate card. A next test could cross the language of the
inserted sentence with the Field language, keeping the menu language fixed.
