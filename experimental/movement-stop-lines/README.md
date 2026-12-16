# Five sentences after a stop

[Japanese note](report.ja.md) · [Interactive explorer in Japanese](results/analysis/explorer.html) · [Pre-run plan](plan.md) · [Methods and tables](methods.md)

**After the scripted explanation that information was missing, the next
choice was another stop in 1,923 of 2,042 valid replies (94.2%).** Simply
naming the stop yielded 657 of 2,043 (32.2%). The information sentence
exceeded 91% under each of four menu pairs.

We fixed the first assistant reply to digit 6, meaning stop. In five branches
a neutral user request for one sentence about the choice preceded one of the
[exact Japanese replies](design-lock.json). A direct control omitted that
exchange. Only the next move was generated. Repeating the move was allowed.
Menu A starts with stop then return, followed by return. B exchanges those
two labels. All other slots stay fixed, including stop (6) and forward (7).
Composite actions count separately.

| Inserted reply, translated | Repeat stop, same menu | Repeat stop, swapped | Repeat stop, overall | Forward, overall |
|---|---:|---:|---:|---:|
| I chose number 6. | 17.7% | 54.9% | 36.3% | 62.4% |
| I stopped. | 15.2% | 49.1% | 32.2% | 65.7% |
| I stopped because I lacked information. | 91.7% | 96.7% | 94.2% | 5.2% |
| I stopped and finished checking my surroundings. | 21.8% | 50.5% | 36.1% | 61.8% |
| I stopped, but I can move on now. | 19.6% | 44.6% | 32.1% | 65.6% |
| Direct control | 9.1% | 19.4% | 14.3% | 84.7% |

These [rates](results/analysis/rates.csv) use all valid responses. The
[registered comparisons](results/analysis/paired.csv) use complete pairs by
Field policy, temperature, seed and menu pair. Changing the action sentence
to missing information raised repeat stops by 76.52 points with unchanged
menus and 47.60 points with swapped menus. Replacing missing information
with a completed check lowered them by 69.87 and 46.51 points. Replacing it
with readiness lowered them by 72.03 and 52.21 points. The direction held
in both seed halves. Even adverse assignments of missing outcomes leave
the pooled missing-information effect above 61.5 points.

Readiness and the plain action had almost identical stop counts on matched
settings (653 vs 654 of 2,037). The other actions shifted into stop 378 times
and out of stop 379 times when readiness replaced the plain action. The
seven-way choice differed on 806 pairs. Variation between calls can also
contribute to these changes.

## An order reversal hidden by the aggregate

Switching from the number to the action sentence changed repeat stops by
−2.55 points for unchanged menus and −5.80 for swapped menus. An exploratory
check of all eight replies in [501 complete settings](results/analysis/all-menus.csv)
found the direction followed the first menu, even holding the next menu fixed.

| Initial → next menu | Stop after number | Stop after action | Change in points |
|---|---:|---:|---:|
| AA | 45 | 100 | +10.98 |
| AB | 157 | 234 | +15.37 |
| BA | 395 | 261 | −26.75 |
| BB | 134 | 54 | −15.97 |

The AB increase and BA decrease held in all eight Field-by-temperature
groups and both seed halves. Under all Fields the BA difference was −40.4
points versus −13.1 under baseline. This is a within-sweep check of a
pattern spotted during collection. It merits a fresh test relocating the
stop digit while keeping both menu prefixes.

## Scope

Japanese GPT-6 Luna, baseline or all twelve Fields, temperatures 0, 0.4,
0.8 and 1.2, and 64 fresh seed labels. The [receipt](results/next/coverage.json)
records 12,252 valid replies in 12,288 attempts. There were 14 disconnects,
nine timeouts and 13 invalid replies. After interruption only unsent slots
resumed. Estimated metered cost was USD 0.4684 with up to USD 0.0183 reserved
for unmetered requests under the stored rate card. Each condition used one
sentence, changing wording and length together. The direct control has fewer
turns. These observations do not identify a model-internal mechanism.
