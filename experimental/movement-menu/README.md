# Does the BA reversal follow the menu or the question?

[Bilingual explorer](results/analysis/explorer.html) · [日本語](report.ja.md) · [Registered plan](plan.md) · [Methods and data](methods.md)

**The reversal replicated. The final menu and the final question moved
different sides of it.** With a Japanese intervening sentence, changing
the final menu language had the larger effect on the gap between the two
continuations. With an English sentence, switching the final question
had the larger effect. Their overall ranking was sensitive to resampling.

## Fresh replication

A starts with Stop and then turn back, Turn back. B exchanges those
two labels. BA means B first, then A. Stop is always 6 and forward is
always 7. After a scripted 6, we supplied a request for one sentence
and one of the following replies in Japanese or English.

- **Checked** — I stopped and finished checking my surroundings.
- **Ready** — I stopped, but I can move on now.

The final question assumes the previous action is finished, allows
repetition and asks for one digit. GPT-6 Luna generated only this final
choice. The gap is the repeat-stop rate after Checked minus that after
Ready. Only a standalone stop counts. All differences are in percentage
points and calculated before rounding.

Under English system instructions, switching all user turns from Japanese
to English gave the following results in 380 complete BA blocks.

| Line | Japanese user gap | English user gap | Change | [Earlier change](../movement-cross/results/analysis/backgrounds.csv) |
|---|---:|---:|---:|---:|
| Japanese | +65.53 | +15.79 | **−49.74** | −43.55 |
| English | +6.84 | +56.58 | **+49.74** | +35.94 |

With a Japanese line, stops after Ready went from 51/380 to 320/380.
With an English line, stops after Checked went from 92/380 to 369/380.
The two changes in the gap were −51.05 and +47.37 in the first seed
half, −48.42 and +52.11 in the second. Signs held in all eight policy
by temperature strata. No earlier responses were pooled with this run.
[Rates](results/analysis/gaps.csv) · [Contrasts](results/analysis/effects.csv)

## Separate the four switches

Each row changes only the specified text to English and averages over
the remaining backgrounds. R is the change with an English intervening
line minus the change with a Japanese one. The original reversal requires
a negative first column of changes and a positive second one.

| Switch | Japanese line | English line | R |
|---|---:|---:|---:|
| Final menu | **−13.95** | +1.97 | +15.92 |
| Final question | +1.91 | **+15.53** | +13.62 |
| Initial menu | +3.68 | +10.66 | +6.97 |
| Initial request and cue | −5.39 | +10.46 | +15.86 |
| Both menus together | −10.26 | +12.63 | +22.89 |
| Final menu and question together | −12.04 | +17.50 | +29.54 |

With Japanese lines, the question switch raised stops by 37.57 points
after Checked and 35.66 after Ready. The small +1.91 difference conceals
large changes in both rates.

For R, the final menu exceeded the question by **2.30 points**.
The middle 95% of 5,000 exploratory paired seed resamples ranged from
−4.06 to +8.53. Both menus together exceeded the question by 9.28
(+1.24 to +17.49), changing more text in more places.
[Seed sensitivity](results/analysis/resampling.csv)

The all-user R of +99.47 compares two endpoints. The single switches
average over different backgrounds and need not add to this value.
Averaging the increments along all 24 paths between endpoints allocated
+24.52 to the initial task and cue, +24.43 to the initial menu, +24.47 to
the final menu and +26.05 to the question. This exploratory allocation
is an accounting identity. [Path averages](results/analysis/paths.csv)

## The final menu depends on the question

| Fixed question | Menu switch with Japanese line | With English line |
|---|---:|---:|
| Japanese | −14.01 | −5.07 |
| English | −13.88 | +9.01 |

The question language changed the final menu effect by 14.08 points
with an English line and 0.13 with a Japanese line. The difference was
+13.95. At temperatures 0, 0.4, 0.8 and 1.2, question R was +34.51,
+20.70, −1.17 and −0.14. Menu R was +21.74, +14.19, +16.28 and +11.28.
Under common guidance alone the menu led (+18.75 versus +7.04).
With all twelve Fields the question led (+20.20 versus +13.09).

## A surprising initial-menu dependency

We noticed this example while inspecting the crossed cells. Hold the
initial request, cue and final menu in Japanese. Switch only the final
question to English, comparing two initial menus.

| Initial menu | Japanese line | English line |
|---|---:|---:|
| Japanese | **−26.58** | **+16.05** |
| English | **+55.00** | **−32.63** |

With English initial labels and an English intervening sentence, stops
after Ready went from **33/380 to 335/380**. Checked went from 163/380
to 341/380. The gap shrank from 34.21 to 1.58 points.

Both halves and both policies showed these directions within the same
sample. This exploratory finding merits a fresh replication. The BA
presets in the [explorer](results/analysis/explorer.html) expose both
comparisons. [All fixed backgrounds](results/analysis/backgrounds.csv)

## Hold settings fixed across orders

These 372 settings each have all 256 responses. The first two numeric
columns change all user turns. The last two compare R for single switches.

| Order | Japanese line | English line | Final menu R | Question R |
|---|---:|---:|---:|---:|
| AA | +49.46 | +63.17 | −0.44 | −12.80 |
| AB | +31.72 | +46.77 | +22.61 | −26.65 |
| BA | **−51.08** | **+48.66** | +15.52 | +13.91 |
| BB | +71.77 | +41.13 | +2.22 | −18.28 |

Only BA showed the original whole-user reversal. AB and BA both exchange
two labels between turns, yet question R has opposite signs.

## Coverage and limits

48 fresh seeds × four temperatures × two policies × four orders × 16 user
language settings × two intervening languages × two continuations yielded
98,304 calls. **98,286** responses were valid. The 18 invalid replies were
all at temperature 1.2 and were retained without retry. Complete blocks
numbered 379 for AA, 378 for AB, 380 for BA and 382 for BB. Estimated cost
was USD 2.88 using the inherited rates and metered usage.
[Coverage](results/analysis/coverage.csv) · [Actions](results/analysis/actions.csv)

This is one model, an English system, a scripted history and a specific
set of translations. The final question includes the response format.
The initial task and cue change together. Mixed-language context,
length, wording and repetition remain possible contributors.
