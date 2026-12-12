# Asking for a reason changes where the menu-order gap appears

[日本語](report.ja.md) · [Frozen plan](plan.md) · [Japanese prompts](design-lock.json) · [Figure](results/analysis/comparison.svg)

Japanese GPT-6 Luna chose one movement after a preview of a later narration task. A put stop–return before return, B reversed the two. The original remaining slots were right, stop–forward, left, stop, forward. We varied the first-turn request between a digit alone, a digit followed by the copied label and a digit followed by a short reason. Common instructions and all twelve Fields were crossed with four temperatures and 24 fresh seeds on the original menu. Each call had a fresh conversation. The measured turn ended there.

## Original menu

Among 191 complete six-way settings, the predicted reduction in the right-turn gap was 15.71 percentage points. Removing one seed at a time gave reductions of 14.21–16.94 points. Assigning the missing outcome either way over all 192 settings gave reductions of 15.63–16.15 points. The copy task also used two lines and retained a large gap. Copying may itself affect selection.

| Response | Right A / B | Gap (pp) | Stop A / B | Gap (pp) |
|---|---:|---:|---:|---:|
| Digit | 37 / 6 | +16.23 | 0 / 0 | 0 |
| Copy | 57 / 30 | +14.14 | 18 / 7 | +5.76 |
| Reason | 8 / 7 | +0.52 | 33 / 4 | +15.18 |

In A, 24 of 37 digit-only right choices corresponded to forward with a reason. Of the 33 reasoned stops, 26 corresponded to forward and seven to right. Settings link separate responses. Total variation between the two seven-way distributions was 18.85% for digit and 21.47% for reason. This exploratory measure is half the sum of absolute differences in canonical action shares. [Transitions](results/analysis/transitions.csv) · [Action counts](results/analysis/choices.csv) · [Distribution distances](results/analysis/distribution-distance.csv)

The right-turn gap shrank under common instructions (+22.11 to 0.00) and all Fields (+10.42 to +1.04), and at every temperature. The single-stop gap grew by 18.95 and 11.46 points respectively. [Strata](results/analysis/action-shifts.csv)

## Balanced swaps

Reusing intersections once per schedule, we paired every task with both orders. In the 96 wording pairs (two seeds), the right gap fell from 4.04 to 1.70 points. Stops rose in both arms to 103 vs 104 of 1,533. Across 48 layouts (two seeds), the third-choice gap fell from 5.73 to 0.78 points for right and 4.43 to 1.56 for left. Across eight script configurations (six seeds), the slot-4 matching contrast fell from 12.50 to 0.52 points. Panel denominators overlap. The [149-menu table](results/analysis/by-menu.csv) takes two seeds throughout. IDs follow the [original list](../seven-movements/protocol.json), with 6 and 7 denoting bare and modified return roles. [Paired contrasts](results/analysis/contrasts.csv) · [Script agreement](results/analysis/script-agreement.csv)

## The second line

Of 382 matched anchor reasons, 144 mentioned writing-related cues, including the previewed next turn or describing an action. Twenty just said 前に進む行動を選びました。 These are generated accounts. Overlapping lexical counts are exploratory and do not identify what caused the choice. [Patterns](results/analysis/cue-patterns.csv) · [Counts](results/analysis/reason-cues.csv) · [Frequent examples](results/analysis/common-reasons.csv)

There were 11,520 HTTP responses with no retries, 11,516 scorable digits and four format failures. All 384 copies matched the selected label. All 5,567 scorable reason outputs included a second line. The historical rate estimate was USD 0.4288. [Receipt](results/choices/coverage.json) · [Observations](results/choices/observations.csv)

Reproduce offline from this folder. Matplotlib is needed only for the figure.

```sh
python3 -B -I -S summarize.py
python3 -B -I -S language.py
python3 -I figure.py
```

With the original private journal, run `env -u OPENAI_API_KEY python3 -B -I -S reasons.py replay` to verify the published projection against the recorded responses.
