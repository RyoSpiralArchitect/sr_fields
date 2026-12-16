# When does a choice change?

[日本語](choices.ja.md) · [Counts and missing outcomes](coverage.csv)

A request for a reason can change the number chosen, the reply written under that number, or the next choice after the reply. We measured these separately. In the seven-action comparisons A begins with “Stop and then turn back” followed by “Turn back”. B reverses them. Turn right stays third in the reference layout. An A−B difference is in percentage points.

| Study and report | Observation |
|---|---|
| [Reader and notice](../../experimental/reading-size-and-choice-notice/README.md) | On 192 hypothetical revisions, GPT-4.1 changed its current-choice support judgment 69 times between single and grouped reading. In a separate Luna task, asking for reasons versus replies changed bread choice by +74.0 points with text now and −10.9 with only a preview. |
| [Bread reference](../../experimental/bread-choice-reference/README.md) | Of 267 new bread-first cases, 102 returned a different number after an indirect reference. Naming “1” reduced this to zero, with or without the quotation. |
| [Seven movements](../../experimental/seven-movements/README.md) | Move forward accounted for 1,172 of 1,343 valid first choices. Free choices supplied just six stop-then-return examples. |
| [Matched positions](../../experimental/movement-orders/README.md) | The original 14 layouts yielded 41 right turns in 1,344 repeats. The new 84 gave 62 in 8,064. The A/B pair selected after inspecting 12 pairs yielded 30 versus 3 in 96 matched settings. |
| [Prefix swap](../../experimental/movement-prefix-swap/README.md) | The right-turn gap recurred at +24.02 points in 383 matched settings for the prespecified layout. Across 23 other right-turn layouts it was +7.16. It had been +28.13 in 96. |
| [Writing and overlap](../../experimental/movement-factors/README.md) | In a follow-up matched on reading and length, the gap was +24.21 when the long option and option 4 shared the same script and +13.42 otherwise. |
| [Reason or copy](../../experimental/movement-reasons/README.md) | Within 191 complete sets the right-turn gap was +16.23 for a digit, +14.14 for copying and +0.52 for a reason. The stop gap reached +15.18 with a reason. |
| [Next move](../../experimental/movement-next/README.md) | After a natural stop with the menu unchanged, 152/157 went forward immediately. After a reason exchange, 28 went forward and 128 stopped again. |
| [Scripted lines](../../experimental/movement-stop-lines/README.md) | With a scripted first stop, missing information gave 1,923/2,042 repeat stops versus 657/2,043 after simply naming the action. |

Compared with a digit alone, copying narrowed the right-turn gap by 2.09 points and giving a reason narrowed it by 15.71. Yet total variation across all seven actions rose from 18.85% for a digit to 21.47% for a reason in an exploratory comparison. The subsequent fork also changes history length and turn structure. The scripted follow-up fixes the first action and avoids conditioning on who originally stopped. Its results describe a different population.

The nine studies record **73,828 attempted requests** and 73,780 completed. The 77,188 projected rows include multiple ratings per grouped request. Run `python3 -B -I -S scripts/check_movement.py --check` from the repository root to verify observation hashes, status totals and the inventory. Individual reports give matched denominators. A completed request can still be excluded from a comparison.

[Continue · Which language matters after a stop?](languages.md)
