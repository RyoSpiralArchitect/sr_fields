# After a stop, what comes next?

[Japanese note](report.ja.md) · [Open the offline explorer in Japanese](results/analysis/explorer.html) · [Plan](plan.md) · [Methods and table index](methods.md)

Among 157 spontaneous stops, 152 continued forward when asked directly.
After a one-turn exchange about the reason for stopping, only 28 did so
and 128 stopped again. This comparison keeps the two menus in the same order.

## Design

A Japanese GPT-6 Luna conversation starts with a seven-action menu. The bare
prompt asks for one digit. We fork its exact response. One branch goes straight
to another choice. In the other branch we ask for a one-sentence reason, keep
the generated reply, then present the same next choice. Repeating an action is
explicitly allowed. We cross initial menu A or B with both next menus. Only the
first two options, stop then return and return, trade places. Stop remains sixth
and forward seventh. Both composite actions count separately.

The schedules cross baseline and all twelve Fields, four temperatures and
24 fresh seed labels. A separate control inserts a scripted stop into the bare
prompt with 12 other seeds. The control balances settings where spontaneous
stops are uneven. Each continuation comparison uses the same next-step seed.
The two menu comparisons reuse the same parents.

## Paired forward choices on the second move

The primary contrast includes all 384 free choices, before stratifying on the
first action. Change is delayed minus direct in percentage points.

| First action | Menu | Pairs | Direct | Delayed | Gain | Loss | Change |
|---|---|---:|---:|---:|---:|---:|---:|
| Any free choice | Same | 384 | 315 | 195 | 44 | 164 | −31.25 |
| Any free choice | Swapped | 384 | 328 | 209 | 23 | 142 | −30.99 |
| Free stop | Same | 157 | 152 | 28 | 1 | 125 | −78.98 |
| Free stop | Swapped | 157 | 130 | 21 | 1 | 110 | −69.43 |
| Free forward | Same | 223 | 161 | 165 | 42 | 38 | +1.79 |
| Free forward | Swapped | 223 | 196 | 186 | 21 | 31 | −4.48 |
| Scripted stop | Same | 192 | 180 | 42 | 3 | 141 | −71.88 |
| Scripted stop | Swapped | 192 | 160 | 24 | 5 | 141 | −70.83 |

All 125 forward losses after free stops in the same menu went to a second
stop. Neither branch produced any form of return in those 157 settings.
Among free forward starts, the small net change masks 88 different second
actions. Dropping any one seed from the overall same-menu comparison leaves
a change between −32.61 and −29.89 points. The direction after free stops
holds at each of the four temperatures. For scripted stops the same-menu
forward counts fell from 93 to 29 under baseline and 87 to 13 under all
Fields, each out of 96. [Paired strata](results/analysis/paired.csv) · [Switches](results/analysis/rerouting.csv)

## When is the reason requested?

| Initial request | Stops in A | Stops in B | Total stops / 384 | Forward / 384 |
|---|---:|---:|---:|---:|
| Digit only, also used for unannounced follow-up | 80 | 77 | 157 | 223 |
| Announce a later reason, digit now | 24 | 13 | 37 | 316 |
| Digit then reason in one answer | 167 | 119 | 286 | 78 |
| Reason then digit in one answer | 187 | 184 | 371 | 6 |

Of the 157 bare stops, 133 came from all Fields and 24 from baseline.
The stop-conditioned paths can differ in which settings they select.

Two first-turn bridges used the [previous study](../movement-reasons/README.md)
request bodies with only the seeds changed. With the original action-narration
preview, adding a reason after the digit narrowed the right-turn gap (52 vs 4
to 4 vs 2) and widened the stop gap (3 vs 0 to 34 vs 5). Across both menus,
the digit-then-reason prompt yielded 39 stops with the preview and 286 without.
The preview and “今は、” were removed together. Neither bridge continues.

## An exploratory order interaction

With a reason announced in advance, 269/384 second choices went forward
under the same menu and 340/384 after the swap. Starting with A, the counts
were AA 138 and AB 167. Starting with B they were BA 173 and BB 131, each
out of 192. Among the 316 initial forward moves, repeats rose from 221 to
292. Among 37 stops, forward moves went from 25 to 23. The largest change
was in repeating a forward move. The other paths gave 315 vs 328 (direct),
195 vs 209 (delayed), 111 vs 111 (digit then reason), and 43 vs 36 (reason
then digit). [Sequences](results/analysis/sequences.csv) · [Orders](results/analysis/orders.csv)

The most frequent delayed explanation for free stops cited insufficient
information to pick a direction. Its 12 occurrences all used all Fields and
initial menu B. With the same menu, 11 matched direct branches went forward
and one delayed branch did. This is a selected example. [Repeated text](results/analysis/repeated-reason.csv)

All 7,872 scheduled calls passed the format checks, including 2,304 first
answers, 960 standalone reasons and 4,608 next moves. The stored rate card
and usage imply about USD 0.329. Only one model, one language and two menus
were tested. A reason adds a question, a reply, and often another mention of
the action. The design cannot separate their contributions or establish
internal reasoning. A next control could hold turns constant and compare
repeating a number, naming the action, citing missing information and
reporting a completed check.
