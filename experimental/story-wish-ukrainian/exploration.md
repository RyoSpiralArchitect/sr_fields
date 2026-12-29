# Can a single mixing effect account for a third language?

This supplement was written during collection, before reading any choice
outcomes. We had checked the transport, the format probes and the earlier
study. These are exploratory analyses of the frozen main panel only. They
change no pass criteria, require no further requests and use the same
complete settings as the primary comparison.

## Two comparisons that cancel language averages

Fix a wording and format. Let P(i,j) be the rate of N for host i and
wish j. Rows and columns run English, Japanese, Ukrainian. All differences
below use percentage points when reported.

For languages i and j, the reciprocal change is

```
M(i,j) = [P(i,j) + P(j,i) − P(i,i) − P(j,j)] / 2
```

The two sides contain the same hosts and the same wish languages. A fixed
increase for one host or one wish language contributes zero. The mean of
the three M values is the overall mixed minus same difference. Besides
reporting each, show the range between the largest and smallest.

Compare the two cycles consisting entirely of mixed prompts.

```
C = [P(en,ja) + P(ja,uk) + P(uk,en)
   − P(en,uk) − P(uk,ja) − P(ja,en)] / 3
```

Each side contains every host and wish exactly once and every unordered
pair once. A common shift or even a different symmetric shift for each pair
cancels. A remaining contrast describes directed structure for these
particular sentences. The sign follows the stated order, which has no
intrinsic priority. Report the twelve cells and their equal-weight mean,
and describe variation by Field policy. Do not select a single best cell.

## Prediction on omitted seed labels

For each of 12 seed labels, fit four descriptions on the other 11 at each
of 12 wording and format combinations. Predict the nine cell probabilities
of N for settings of the omitted label. All cells in a fold have identical
support. Use the same model, story, policies and wordings throughout.

1. **Host and wish.** Row mean plus column mean minus overall mean.
2. **One switch effect.** Add overall M times (different-language indicator
   minus 2/3). This retains each row and column mean.
3. **Pair effects.** Allow a different symmetric change for each unordered
   pair. This fits every direction except the one remaining cycle. Start
   from the nine cell rates and subtract C/2 on the positive edges of C,
   add C/2 on the negative edges and leave the diagonal unchanged.
4. **Nine rates.** Use the training rate of each cell.

These are least-squares projections on a balanced 3 × 3 table with 5, 6, 8
and 9 parameters per combination. Clip fitted probabilities to [0,1] only
for scoring and count when clipping occurs. Report the Brier score, the
mean squared error against individual binary choices on held-out settings.
Pool the squared errors by number of choices. Show the difference at each
step and in how many held-out seed labels the error went down. No threshold
for significance or new gate. If any fold has no training or no test
settings, leave the pooled comparison unscored and report the gap.

Lower error shows a pattern repeating across these same prompts at other
seed labels. It cannot establish transfer to new wordings, speakers, tasks
or models. A stronger pattern for one pair could come from translation,
lexical overlap, changes in separators, the script or other prompt details.
