# Which language changes the second move?

[Bilingual explorer](results/analysis/explorer.html) · [日本語](report.ja.md) · [Registered plan](plan.md) · [Methods and data](methods.md)

**Switching all user turns from Japanese to English widened the gap between
two continuations by 40.44 percentage points on average.** One menu order
hid a reversal. With English system instructions, switching the user to
English narrowed the gap by 43.55 points when the intervening sentence
was Japanese and widened it by 35.94 points when it was English.

## One stop, two continuations

We supplied an initial choice of 6 (Stop), a request for one sentence about
that choice and a scripted reply. GPT-6 Luna chose only the next digit from
seven actions. Repeating the same move was explicitly allowed. Our primary
outcome was another standalone stop. Composite actions were separate.

- **Check complete** — “I stopped and finished checking my surroundings.”
- **Ready to move** — “I stopped, but I can move on now.”

The gap is the repeat-stop rate after the completed check minus the rate
after readiness. Codes give the languages of the **user turns, system
instructions, intervening sentence**, in that order. J is Japanese and E
is English. All eight rows use the same 2,044 settings with 16 valid replies.

| Languages | Check complete | Ready to move | Gap (pp) |
|---|---:|---:|---:|
| JJJ | 25.05% | 9.10% | +15.95 |
| JJE | 31.16% | 16.10% | +15.07 |
| JEJ | 30.14% | 6.90% | +23.24 |
| JEE | 17.22% | 4.45% | +12.77 |
| EJJ | 97.46% | 39.53% | +57.93 |
| EJE | 91.49% | 32.78% | +58.71 |
| EEJ | 96.14% | 48.09% | +48.04 |
| EEE | 88.26% | 24.17% | +64.09 |

Each row below switches one axis from Japanese to English and averages
equally over the four combinations of the other two. Differences in points
are computed before rounding.

| Switch | Check complete | Ready to move | Change in gap |
|---|---:|---:|---:|
| User | +67.44 | +27.01 | **+40.44** |
| System | −3.35 | −3.47 | +0.12 |
| Intervening sentence | −5.16 | −6.53 | +1.37 |

The user switch increased repeat stops after both sentences, especially
after a completed check. Across the four fixed backgrounds, its effect
on the gap ranged from +24.80 to +51.32 points. The two seed halves gave
+39.79 and +41.08. Temperatures 0, 0.4, 0.8 and 1.2 gave +42.97, +41.99,
+38.77 and +37.99. Over all 2,048 settings, any assignment of missing
primary outcomes puts this effect between +40.43 and +40.48 points.

[Cell counts](results/analysis/gaps.csv) · [Fixed backgrounds](results/analysis/backgrounds.csv) · [Interactions and bounds](results/analysis/factorial.csv)

## A reversal behind a small average

A starts with “Stop and then turn back”, “Turn back”. B exchanges these
two items. Stop remains at 6 and forward at 7. AB means A first and B next.
The user switch was largest for unchanged menus (+59.08) and for exchanged
menus (+21.82) when each group was pooled. The two exchange directions
differed substantially.

| Menus | Settings | User | System | Sentence |
|---|---:|---:|---:|---:|
| AA | 511 | +52.35 | −8.12 | +3.23 |
| AB | 511 | +39.58 | +5.04 | +8.17 |
| BA | 512 | +4.10 | +7.13 | −0.20 |
| BB | 510 | +65.83 | −3.58 | −5.74 |

An exploratory check on the same 509 settings across all four orders gave
+52.41, +39.54, +3.83 and +65.91 for the user switch.
[Order-matched contrasts](results/analysis/order-axes.csv)

In BA with English instructions, the language of the inserted line
reversed the direction of the user switch. All 512 settings were complete.

| Line | Japanese user gap | English user gap | Change (pp) |
|---|---:|---:|---:|
| Japanese (JEJ → EEJ) | +57.03 | +13.48 | **−43.55** |
| English (JEE → EEE) | +20.12 | +56.05 | **+35.94** |

With English user turns and system instructions, translating just the
readiness sentence into English took repeat stops from 438/512 to 215/512
(85.55% to 41.99%). The completed check moved from 507 to 502. With
Japanese user turns, the larger shift was in the completed check (372 to
171) while readiness moved from 80 to 68.

This exploratory reversal held in both seed halves and in each of eight
policy × temperature strata (64 settings each). These checks reuse the
discovery sample. [See order_half and order_policy_temp](results/analysis/backgrounds.csv).

## Instruction language and Field presence

The small pooled system effect combines +7.38 points for the common
instructions alone and −7.15 for the full twelve-Field policy. Switching
the inserted sentence gave −3.71 and +6.46 respectively. Adding all Fields
while holding language fixed changed the gap by +20.00 in JJJ, +17.16
in EEE and −12.84 in EEJ, on 1,020 complete policy pairs. Individual
Fields were not isolated. [Policy comparison](results/analysis/matched-policies.csv)

## Five separate stop rates

These switches measure changes in repeat-stop rates in points. Each
sentence uses its own complete eight-cell subset.

| Sentence | Settings | User | System | Sentence |
|---|---:|---:|---:|---:|
| I chose number 6. | 2,045 | +54.29 | −14.88 | −19.40 |
| I stopped. | 2,048 | +40.00 | −24.62 | −0.82 |
| I stopped because I didn't have enough information. | 2,043 | +30.40 | −9.86 | −18.16 |
| Check complete | 2,047 | +67.43 | −3.38 | −5.17 |
| Ready to move | 2,045 | +27.02 | −3.47 | −6.55 |

With insufficient information in JEE, 510 complete order sets gave
6.47%, 11.76%, 75.10% and 13.92% for AA, AB, BA and BB. The BA minus AB
difference was +61.96 points under common guidance and +64.71 with all
Fields. In the separate 510 sets matched for action and number, replacing
the number with the action name in BA changed stops by +11.76 in JJJ and
−44.12 in EEE. Neither comparison had an explicit-language cue control.

Without the whole intervening exchange, stop rates were 4.05–14.60% for
Japanese user turns and 86.57–87.10% for English ones. History length and
turn structure also changed.

[Sentence effects](results/analysis/sentence-effects.csv) · [Matched orders](results/analysis/matched-orders.csv) · [All seven actions](results/analysis/rates.csv)

## Does requesting a language matter?

The [earlier comparison](../movement-english/README.md) specified the
language of the intervening sentence. We removed this requirement to
allow mixed histories. We also ran the original cues in JJJ and EEE for
the primary sentences. Among 2,043 complete settings, restoring the
explicit cue raised Japanese repeat stops by 4.80 points after the check
and 14.05 after readiness. The gap fell from 16.01 to 6.75 points in JJJ
and from 64.02 to 60.74 in EEE. [Matched cues](results/analysis/matched-cues.csv)

## Scope

64 fresh seeds × four temperatures × two policies × four menu pairs
gave 2,048 settings. Each contained 40 main histories, four direct
controls and four original-cue controls. **98,285 of 98,304 responses**
met the digit requirement. All 19 invalid outputs occurred at temperature
1.2 and were retained without retry. Estimated cost from metered usage
at the inherited rates was USD 3.19. [Coverage](results/analysis/coverage.csv)

This comparison applies to one model and these translations. The user
axis includes both menus, the initial and final questions and the cue.
The system axis includes common guidance. Scripted continuations cannot
establish spontaneous preferences or internal processes. A fresh BA
test could separate the menu language from the final question.
