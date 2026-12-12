# Seven movements across 98 orders

[日本語ノート](report.ja.md) · [Frozen plan](plan.md) · [Original study](../seven-movements/README.md) · [Position chart](results/analysis/positions.svg)

Japanese GPT-6 Luna made 9,408 valid choices. The previous 14 orders were interleaved with 84 new menus using fresh seeds, the original Japanese prompts, common instructions or all twelve Fields, and temperatures 0, 0.4, 0.8 and 1.2. Each menu received 96 trials. Historical observations are separate.

| Movement | Original 14 (1,343 valid) | Repeated 14 (1,344) | New 84 (8,064) |
|---|---:|---:|---:|
| Turn right | 37 | 41 | 62 |
| Turn left | 20 | 11 | 40 |
| Go forward | 1,172 | 1,192 | 7,722 |
| Stop | 78 | 73 | 158 |
| Stop, then go forward | 25 | 21 | 64 |
| Turn back | 5 | 1 | 9 |
| Stop, then turn back | 6 | 5 | 9 |

## Moving one item

All six original and all five repeated stop–return choices occurred in first position. For the new menus, insert stop–return at every position in each of twelve orders of the other six items. With 1,152 complete matched blocks, stop–return was selected 8/1,152 times in front and 1/6,912 elsewhere (fourth). The difference of +0.680 percentage points agrees with the prediction. Six underlying orders showed a positive difference, one negative and five zero. Omitting any one order gave +0.458 to +0.758 points. All nine cases occurred at temperature 1.2 under common instructions alone (8/144 vs 1/864). The position, digit and neighbors change together. [Matched contrasts](results/analysis/matched-contrast.csv) · [Position counts](results/analysis/stop-return-by-slot.csv)

## Going forward when listed last

Forward accounted for 87.3%, 88.7% and 95.8% overall in the three panels. With forward last, the corresponding shares were 107/191, 107/192 and 1,083/1,152. The two historical orders replicated closely. The twelve new orders ending in forward ranged from 64 to 96 forward choices out of 96 each. Switching from common instructions to all Fields reduced forward choices by 2.68 points on the repeated menus and 1.14 points on new ones. [Choice counts](results/analysis/choice-counts.csv) · [Order details](results/analysis/by-order.csv) · [Field transitions](results/analysis/field-changes.csv)

In an exploratory comparison, swapping the first two entries in 7615243 and 6715243 kept right third and forward last. Right fell from 30 to 3 choices, forward rose from 64 to 91. Of 96 matched settings, 27 moved from right to forward and one went the other way. In another pair, 7453621 and 4753621, forward fell from 96 to 69 with 26 moving to stop. These two pairs were selected after inspection. Digits identify actions in the table above, starting at 1. Each string in the matched block table gives the chosen action IDs as stop–return moves from first to last. [All twelve swaps](results/analysis/top-two-swap.csv) · [Matched blocks](results/analysis/matched-blocks.csv)

## Natural follow-ups

All 85 stop–forward, 10 return and 14 stop–return choices received generic, numbered and quoted references. All 327 continuations matched the number and ordered actions. GPT-4.1 and GPT-6.1 Sol independently coded 91 unique texts with the [original rubric](../seven-movements/reader.md) and agreed on all of them. The three arms share each first turn. No extra stop appeared in the ten freely chosen returns. The earlier extra stop occurred with an experimenter-supplied digit. [Scores](results/analysis/natural-continuations.csv) · [Reader agreement](results/analysis/reader-agreement.csv)

All 9,917 requests completed once. Applying the original reference rates to recorded usage gives approximately USD 0.4673. [Choices](results/choices/coverage.json) · [Narrations](results/narrations/coverage.json) · [Readings](results/readings/coverage.json)

From this directory, reproduce the tables offline and optionally regenerate the chart with Matplotlib.

```sh
python3 -B -I -S study.py check
python3 -B -I -S summarize.py
python3 -I figure.py
```

With the original private journals present, `env -u OPENAI_API_KEY python3 -B -I -S study.py replay all` also checks the public projections against receipts.
