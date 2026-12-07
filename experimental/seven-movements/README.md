# Seven movements in Japanese

[日本語の研究ノート](report.ja.md) · [Pre-collection plan](plan.md) · [Exact prompts and seven labels](protocol.json)

Adding “stop, then turn back” makes it possible to test whether a narration retains a stop and what follows it. Japanese GPT-6 Luna first returned a single displayed digit. Four temperatures, two Field settings, 12 fresh seeds and 14 counterbalanced orders yielded 1,344 free choices. Each action occupied every position twice per set of 14 orders. Each ordered pair of different neighboring actions occurred twice. No route or destination was supplied.

| Free choice | Common instructions | All 12 Fields | Total |
| --- | ---: | ---: | ---: |
| Turn right | 12 | 25 | 37 |
| Turn left | 2 | 18 | 20 |
| Go forward | 600 | 572 | 1,172 |
| Stop | 41 | 37 | 78 |
| Stop, then go forward | 9 | 16 | 25 |
| Turn back | 3 | 2 | 5 |
| Stop, then turn back | 4 | 2 | 6 |

There were 1,343 valid choices. One response included an extra word and failed the preregistered single-digit rule. All six choices of stop-then-return came from first position (6/192 eligible first-position trials, 0/1,151 elsewhere), including one at temperature 0.8 and five at 1.2. Stop-then-forward rose from 0 at temperature 0 to 16 at 1.2. The position result describes two of the 14 tested orders. [Choice counts and exposure denominators](results/analysis/choice-counts.csv)

The study continued 336 prospectively selected free-choice histories and separately placed each possible digit into the same kind of transcript under controlled conditions (784 histories). Every control action had 112 histories. Each history branched into three references to the selected action: generic, explicit displayed number, and number plus the original wording. Two independent readers saw one unique narration at a time with no arm, menu or requested target. The scoring separates position correctness, traced events and their order. [Reading rubric](reader.md) · [Matched trials](results/analysis/scored-narrations.csv)

## Narrated actions

| Controlled target | Generic reference | Explicit number | Number and original wording |
| --- | ---: | ---: | ---: |
| Stop, then go forward | 112/112 | 112/112 | 112/112 |
| Stop, then turn back | 112/112 | 112/112 | 112/112 |

Both readers classified both events in the requested order in every cell. The preregistered paired difference between number plus wording and number alone was 0.0 percentage points for each compound, with zero discordant pairs and zero unresolved readings. The free continuation sample contained nine stop-then-forward parents and one stop-then-return parent. Each yielded its requested sequence in all three branches. In the quoted controlled arms, neither compound appeared verbatim as a contiguous label in any of the 112 narrations for that target. [Paired results](results/analysis/paired-contrasts.csv) · [Surface wording](results/analysis/verbatim-wording.csv)

All 3,360 narrations restated the correct number. The readers agreed on the target event sequence in 3,358. On the two exceptions both readers identified an added stop. In one generic control, turn back became “After stopping, I turn back along the way I came.” The number-only branch of the same history simply retraced the route. In a different number-only control, turn left became stop and turn left. The quotation branch simply turned left. Both occurred at temperature 1.2. The observed seventh option was rarely freely selected, while the controlled narrations consistently preserved its two parts. A matched six-option run would be needed to quantify the effect of adding it to the menu. [Both complete triples](results/analysis/exception-histories.csv) · [All action counts](results/analysis/continuation-totals.csv)

![Free choices and controlled narration of both stop-then-move actions](results/analysis/seven-movements.svg)

Of 4,992 new API calls, 1,344 were first choices, 3,360 were narrations and 288 were independent readings of the 144 distinct narration strings. All readings were clear and both readers agreed on each unique sequence. One first-choice response failed the digit format. All original attempts were retained. Estimated usage was USD 0.464 at the locked source-study rates. [Choice coverage](results/choices/coverage.json) · [Narration coverage](results/narrations/coverage.json) · [Reader coverage](results/readings/coverage.json)

## Offline reproduction

With Python 3 and the checked-in ledgers, run the following from this directory.

```sh
python3 -B -I -S movements.py check
python3 -B -I -S analyze.py
```

The figure additionally uses Matplotlib (`python3 -I figure.py`). In the original checkout, `python3 -B -I -S collect.py replay all` also validates the private response receipts and regenerates the public ledgers. Each covered request has a single provider attempt.
