# How much of the first menu carries over?

[Bilingual explorer](results/analysis/explorer.html) · [日本語](report.ja.md) · [Registered plan](plan.md) · [Methods](methods.md)

**Three of four BA signs survived the inclusion rules and missingness bounds for the full design. Temperature and policy subsets can differ. The fourth
changed with the inclusion rule.** Rewording the first menu produced four
positive shifts. Inserting a Japanese exchange about honey produced four
negative shifts. A different order, BB, showed the earlier four signs
with Japanese system instructions.

## A fresh test of the BA finding

A starts with Stop and then turn back, Turn back. B swaps those labels.
BA uses B first and A next. We supplied the first reply 6 (Stop), a
request for one sentence and either “I stopped and finished checking my
surroundings” or “I stopped, but I can move on now” in Japanese or
English. GPT-6 Luna generated only the final digit. The question allowed
a repeat. The initial prose, cue and final menu were Japanese throughout.

Take the repeat-stop rate after Checked minus that after Ready. Switch
only the final question from Japanese to English and report how much
this gap changes, in percentage points. Columns give initial menu and
inserted sentence languages, in that order. The registered target was
**−, +, +, −**. The new rows use the same 310 complete BA settings,
each containing 80 valid replies. The earlier sample is shown separately.

| History | JA / JA | JA / EN | EN / JA | EN / EN |
|---|---:|---:|---:|---:|
| [Earlier BA](../movement-menu/README.md), 380 settings | −26.58 | +16.05 | +55.00 | −32.63 |
| New original | **−21.61** | **+1.29** | **+44.84** | **−9.68** |
| Reworded initial menu | +77.10 | +30.32 | +88.06 | +17.74 |
| Japanese exchange | −13.55 | −42.26 | −21.61 | −34.84 |
| English exchange | +1.61 | −3.23 | −5.48 | −6.77 |
| Japanese system | +23.87 | +23.23 | +39.35 | +3.87 |

[All effects](results/analysis/effects.csv) · [Underlying rates](results/analysis/rates.csv)

### The fragile fourth sign

For the Japanese menu and English line, switching the question raised
repeat stops from 120 to 269 after Checked and from 53 to 198 after
Ready. The two increases differed by just **four replies** out of 310.

| Inclusion rule | Settings | JA / EN shift |
|---|---:|---:|
| All five histories, registered | 310 | +1.29 |
| Original only | 365 | −2.74 |
| All four orders | 184 | −0.54 |
| Only the four necessary responses | 375 | −3.20 |

Assigning each missing stop indicator either 0 or 1 across all 384
settings bounds this shift at **−2.86 to −0.52**. Bounds for JA / JA,
EN / JA and EN / EN were −19.01 to −18.23, +44.27 to +44.53 and
−11.72 to −9.90. The weak column was −1.41 in the first seed half and
+3.57 in the second. All four signs held in 2,850 of 5,000 exploratory
resamples of seed labels in the registered subset.

[Cell bounds](results/analysis/cell-sensitivity.csv) · [Pairwise subsets](results/analysis/pairwise.csv) · [Resampling](results/analysis/resampling.csv)

## Four interventions

**1. Reword the initial menu.** All seven labels changed together.
For example, Stop became Come to a halt. All four BA shifts turned
positive. Register, length, lexical overlap and nuances also changed.

**2. Keep the digit alone.** Removing the first user message eliminates
the initial language and order, so the same control serves AA and BA
when the final order is A. The comparison below uses 352 settings with
16 original BA responses and eight shared controls.

| Inserted line | Original JA menu | Original EN menu | Only 6 |
|---|---:|---:|---:|
| Japanese | −18.18 | +43.75 | +12.22 |
| English | −1.99 | −11.93 | −12.78 |

The line still mentions stopping. The gap without the initial user
message moved from 84.66 to 96.88 for Japanese lines and from 86.93
to 74.15 for English lines. Initial-menu effects are undefined within
this control. Turn structure also changed.
[Deletion](results/analysis/deletion.csv) · [Rates](results/analysis/deletion-rates.csv)

**3. Insert an unrelated exchange after 6.** We used “What is honey made
from?” and “Bees make it from flower nectar.” The Japanese version gave
four negative shifts. With English chat the four absolute shifts were
all below seven points. In its EN / EN cell, Checked rose from 28.06%
to 96.77% and Ready rose from 7.74% to 83.23%. The increases largely
canceled. This comparison uses a single topic.

**4. Switch the entire system to Japanese.** This changes common
guidance and any active Fields. All four shifts were positive in the
BA primary subset. The EN / EN value of +3.87 became −1.04 using all
384 settings for that cell. Neither sign pattern matches the earlier BA.

## Compare orders on the same 184 settings

K = (JA / EN − JA / JA) − (EN / EN − EN / JA), using the shifts in
the first table. This interaction can exceed 100 points. Bold marks
strict matches to the four signs, which a positive K alone cannot ensure.

| History | AA | AB | BA | BB |
|---|---:|---:|---:|---:|
| Original | +114.13 | +25.54 | +78.80 | −18.48 |
| Reworded | +14.13 | −71.20 | +20.11 | −4.03 |
| Japanese exchange | +15.22 | +5.43 | −17.39 | −46.20 |
| English exchange | +60.87 | +4.89 | +3.80 | −8.15 |
| Japanese system | **+97.83** | +25.54 | +30.98 | **+93.48** |

On the 310 BA settings, K was +77.42 for the original. Changes in K
were −53.87 after rewording, −92.90 with Japanese chat, −80.97 with
English chat and −42.58 with the Japanese system. All changes stayed
negative under arbitrary assignments of missing outcomes across all 384.

**Exploratory BB result.** Under Japanese system instructions, the 311
complete BB settings gave −9.65, +18.33, +20.90 and −47.91. These signs
held in each seed half, each temperature, the matched orders and the
all-settings missing bounds. The AA match in the table did not survive
returning to that order's 312 settings. In BB, the JA / JA shift was
−33.13 with common instructions alone and +15.23 with all twelve Fields.
This split merits a fresh test.

## Coverage and limits

48 new seed labels, four temperatures and two policies. Of 129,024
scheduled attempts, 128,642 produced valid digits. There were 293
connection errors and 89 invalid outputs, the latter all at temperature
1.2. After early connection errors, we staggered six panels. Two panels
stopped on disconnects after a pause and resumed only unsent slots.
No missing response was replaced. Metered usage at inherited rates
was approximately USD 4.13, with a further USD 0.24 reserve for
unmetered requests. These are estimates. This is one model with fixed
translations and scripted histories. It cannot identify an internal
memory process or a general property of either language.

[Coverage](results/analysis/coverage.csv) · [Action counts](results/analysis/actions.csv) · [Offline verification](methods.md)
