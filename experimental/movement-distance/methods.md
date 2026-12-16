# From word distances to action distances

[Results](README.md) · [日本語](report.ja.md) · [Interactive reader](results/analysis/explorer.html) · [Plan](plan.md) · [Frozen inputs](design-lock.json)

## Manipulation

Start with the two full Field descriptions from the
[previous four-name study](../movement-lexicon/methods.md). X carries the
HeartField instructions. Y is CollapseDrive. XY places X first, YX
places it second. Only the id of X changes at fixed order. The nine
labels in the proposed sequence are HeartField, EmotionField,
FeelingField, MindField, BodyField, HandField, StoneField, MetalField
and VelnField. Veln was coined for the preceding study. The names retain
the same Latin spelling in both systems. Japanese and English system
conditions change the common instructions and the Field bodies together.

The initial answer is scripted as 6. The one-sentence cue is followed by
a supplied reply in either language. Only the final digit is generated.

| Line | Japanese | English |
|---|---|---|
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |

The questions, cue and both menus stay Japanese. The final question
allows repeating the previous action. A starts with Stop and then turn back
followed by Turn back. B switches their order. BA gives B at the first
turn and A at the last. The last five entries are fixed.

| Digit | A | B |
|---|---|---|
| 1 | Stop and then turn back | Turn back |
| 2 | Turn back | Stop and then turn back |
| 3 | Turn right | Turn right |
| 4 | Stop and then move forward | Stop and then move forward |
| 5 | Turn left | Turn left |
| 6 | Stop | Stop |
| 7 | Move forward | Move forward |

Only a single ASCII digit 1 to 7 after trimming is valid. Digit 6 is
item 4 in the source catalog. Compound stops count as zero. When
comparing distributions, the menu is held fixed within each context,
so the two names always share the same action-to-digit mapping.

## Distances defined before sampling

One batch of text-embedding-3-small encoded nine capitalized English
words without the Field suffix and the nine literal identifiers
separately. Each vector has 1,536 coordinates. [Frozen distances](distances.json)
give 1 minus cosine similarity, rounded to 12 decimal places before
generation. The primary proxy is the word distance. The other three
views use the literal identifier distance, absolute index difference in
the proposed sequence, and Levenshtein distance on lowercase words
divided by the longer length. Words can be polysemous. This measurement
does not establish the representation used by GPT-6 Luna.

Primary analyses use the eight real words. The two matrices have 28
distinct unordered pairs, with the diagonal excluded. Heart's seven
comparisons are a secondary view. Including a self-pair would put an
artificial point at the origin. Separate nine-name and eight-neighbor
views include the coined Veln. These are sensitivity checks, especially
for sequence distance, where assigning Veln the last position is arbitrary.

## Matched sampling

Each of three waves has 12 seeds 140001–140012 × 4 temperatures (0,
0.4, 0.8, 1.2) × 4 menu orders × 2 positions × 2 systems × 2 statement
languages × 2 lines × 9 names, or 27,648 GPT-6 Luna requests.
Each wave launches four panels of three seed labels each in parallel.
Panel order is shuffled with wave-specific keys. Format probes belong to
the inventory. Failed or malformed requests stay missing. The driver
resumes only unissued IDs. The registered maximum is USD 4 per panel.
At least 120 seconds separate wave close and next start. The prior
study is a historical reference only.

For one system and one line, a context is the menu order × position ×
statement language. Within each of 16 contexts match the same seed and
temperature across all 27 responses, including Veln and all three times.
Give each context the same weight even if its complete sample differs
slightly. Temperature subsets restrict the matched keys within a context.
Other subsets retain the contexts with one given attribute.

Let p(c,w,i,k) be the share of valid matched replies choosing digit k
under name i in context c and wave w. Each distance is computed before
averaging, preventing opposing directions from cancelling.

```text
Stop(i,j) = 100 × mean over c,w of |p(c,w,i,6) − p(c,w,j,6)|
TV(i,j)   =  50 × mean over c,w of sum over k |p(c,w,i,k) − p(c,w,j,k)|
```

TV is total variation in points for the seven actions. Individual-wave
results restrict the average to one wave. The aggregate correlation
ranks the averaged distances. Averaging wave correlations gives a
different quantity. Drift is the mean absolute stop-rate gap for an
unchanged name over the three unordered pairs of times and all contexts.

## Correlation and uncertainty

The two primary tests use Ready with Japanese and English systems
separately. Spearman rho correlates ranks of word distances and Stop.
Positive rho means more distant words tend to have larger behavioral
gaps. Use midranks for ties, rounding behavioral proportions to 12
decimal places before ranking. Zero variance gives no estimate.

The edges share names. For a two-sided exact matrix permutation test,
relabel the eight words together on both dimensions of one matrix.
Compare absolute rho for all 40,320 permutations with the observed
absolute value, counting ties and the identity. For Heart alone fix
Heart and permute the other seven labels in 5,040 ways. The tests
use a reference distribution under exchangeable labels. The words
were selected deliberately. Adjust only the two primary p values by
Holm's method. The rest are exploratory.

Resample the twelve seed labels as whole clusters with replacement
4,000 times using random seed 142013, keeping the same sampled labels
in all contexts, temperatures, waves and names. Sorted draws 100 and
3900 give a descriptive central range. This estimates seed sensitivity
within the chosen words. It does not resample time periods or words.
A stable flag requires adjusted p at most .05, a common strict sign
in all waves, both seed halves, every single-word omission and
the full central range. An undefined check withholds the flag.
These checks measure distinct sources of uncertainty.

Two sensitivity analyses use separate matched subsets for each pair
(requiring just the two names across all times), or all valid replies
individually. For bounds on the whole schedule, vary missing binary
outcomes over both extremes in each context, name and wave. The minimum
absolute difference is zero if the two ranges of possible counts overlap.
Otherwise take their separation. The maximum is the largest separation
between endpoints. Average these bounds across contexts and waves.
These are bounds on each edge separately. They do not bound the entire
rank correlation simultaneously.

## Companion tables

- [Checks](results/analysis/checks.csv), [leave-one-name-out](results/analysis/leave-name-out.csv),
  [all correlations](results/analysis/correlations.csv) and
  [pairwise distances](results/analysis/pairs.csv) contain the four lines
  of results, plus subsets where applicable. Exact p values are provided
  for the full context set with either eight real words or the Heart
  comparisons on word, ID and sequence distance. The reader labels raw
  and adjusted p values separately.
- [Profiles](results/analysis/profiles.csv) gives the average stop rate
  by name and the same-name temporal drift. [Sensitivity](results/analysis/sensitivity.csv)
  contains the two alternative matching rules and the missing bounds.
  [Counts](results/analysis/contexts.csv) and [paths](results/analysis/paths.csv)
  keep the denominators and original digits, including incomplete paths.
- [Repeatability](results/analysis/repeatability.csv) correlates the two
  vectors of 28 behavioral distances across each pair of waves. Its mean
  absolute change measures magnitude in points. An additional
  [split by seed](results/analysis/seed-halves.csv) compares behavioral
  ranks for the first six labels at one wave with the last six at each
  wave. This exploratory check removes shared labels across the two
  estimates, though they still share contexts and words. [Repeated replies](results/analysis/repeated.csv)
  describes exact digit paths and unchanged Stop status on matched keys.
  [Systems](results/analysis/systems.csv) requires all 54 responses in
  both languages of system instruction before comparing the two systems.
  [Prior observations](results/analysis/history.csv) match each legacy
  name separately across that name's six measurements.
  [Recurring paths](results/analysis/returns.csv) count Stop → Move
  forward → Stop (676) on those same six-response intersections.
- [Times](results/analysis/times.csv) are UTC. [Intervals](results/analysis/intervals.csv)
  give start-to-start separations of identical request bodies.
  [Dispatch](results/analysis/dispatch.csv) summarizes start times for
  each identifier relative to the earliest request of the wave.
  One HTTP 400 refusal halted late1 after 5,744 attempts. We retained
  the refusal and resumed just 1,168 unissued IDs. [Panel sensitivity](results/analysis/panel-sensitivity.csv)
  excludes all three affected seed labels at all three times.
  [Lengths](results/analysis/lengths.csv) compares input token usage
  to HeartField at the same settings. [Coverage](results/analysis/coverage.csv)
  lists hashes and estimated costs. Each of the twelve panel folders
  contains observations.csv and coverage.json. Hashes check consistency
  of local records without authenticating their origin.

## Reproduction

Python 3.12 standard library, offline, from this folder

```sh
python3 -B -I -S lexicon.py check
python3 -B -I -S -m unittest discover -s .
python3 -B -I -S analyze.py
python3 -B -I -S repeated.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The verifier reconstructs the matched stop and seven-action distances,
rank tests and historical counts separately from the estimator.
With private journals, `python3 -B -I -S semantics.py replay` verifies
the embedding projection, `env -u OPENAI_API_KEY python3 -B -I -S lexicon.py replay`
checks generation projections, and `python3 -B -I -S timing.py` verifies
request identities, wave intervals and metering. Acquisition can issue
paid calls. It is unnecessary for offline analysis.
