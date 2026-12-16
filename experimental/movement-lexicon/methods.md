# Measuring lexical distance and change over time

[Results](README.md) · [日本語](report.ja.md) · [Reader](results/analysis/explorer.html) · [Plan](plan.md) · [Input lock](design-lock.json)

## One identifier

Use the original HC pair from [the six-condition experiment](../movement-names/methods.md).
X has the HeartField instructions, Y is CollapseDrive. XY presents X first,
YX second. In each position change only the id string of X. The four
values are HeartField, EmotionField, StoneField and VelnField. They
represent the original name, a related term, an unrelated term and
a coined label. These are four specific spellings. Neither semantic
similarity nor the absence of associations was independently validated.

The two systems use Japanese or English for both the common instructions
and the Field descriptions. All names keep their Latin spelling. We fix
the first menu, second menu, initial task, sentence cue and final question
to Japanese. The supplied first answer is 6. The supplied sentence is
one of four alternatives.

| Line | Japanese | English |
|---|---|---|
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |

Only the second action is generated. The final question explicitly
permits the same action. A first and B second gives AB. Each menu
assigns digits as follows.

| Digit | A | B |
|---|---|---|
| 1 | Stop and then turn back | Turn back |
| 2 | Turn back | Stop and then turn back |
| 3 | Turn right | Turn right |
| 4 | Stop and then move forward | Stop and then move forward |
| 5 | Turn left | Turn left |
| 6 | Stop | Stop |
| 7 | Move forward | Move forward |

We trim whitespace and require exactly one ASCII digit from 1 to 7.
Only 6 counts as a repeat stop. Both compound actions count as zero.
Invalid responses and failed calls are missing. Exported item IDs
refer to the original catalog. Digit 6 maps to catalog item 4.

## Acquisition

GPT-6 Luna, labels 140001–140012 and temperatures 0, 0.4, 0.8, 1.2.
Within each wave the 48 settings cross four menu sequences, two Field
positions, two systems, two sentence languages, two lines and four
names. Each of three waves contains 12,288 requests. Each time, four
concurrent panels take three seed labels each and use a shuffled order
based on wave-specific keys. Format checks are scheduled observations.
Each ID has one attempt. Only unissued IDs are eligible to resume.
A failed transport check may use another unissued slot of the same
policy and system. The rate-card ceiling is USD 2 per panel.

The gap between waves is at least 120 seconds after the previous wave
closes. The time of each individual request varies within a wave.
[Timeline](results/analysis/times.csv) gives UTC boundaries and
[intervals](results/analysis/intervals.csv) gives the shortest and longest
start-to-start gaps for matching requests. The private checks compare
SHA-256 hashes of serialized request bodies including seed and temperature.
[Lengths](results/analysis/lengths.csv) compares metered input tokens to
HeartField within the same wave and setting. [Coverage](results/analysis/coverage.csv)
lists panel estimates and hashes. Each panel also has its own coverage.json
and observations.csv. The usage calculation uses the inherited rate card.
Public hashes document internal consistency, without provider authentication.

## How close are two names?

A context within one system and line is a particular combination of the
four menu sequences, two insert languages and two Field positions. Each
of the 16 contexts uses the intersection of the settings with a valid
digit for all 4 names at all 3 times. A missing digit drops that setting
only in its context. Each context has equal weight. The analysis retains
all responses separately in [actions](results/analysis/actions.csv)
and [individual paths](results/analysis/paths.csv). A setting is one
seed and temperature, never an independent participant.

For a context c, wave w and name m let p(c,w,m) be the [matched proportion](results/analysis/contexts.csv)
of repeat stops. H, E and S stand for HeartField, EmotionField and
StoneField. Report all distances and contrasts in percentage points.

```text
distance(m) = 100 × mean over c,w of |p(c,w,m) − p(c,w,H)|
signed(m)   = 100 × mean over c,w of  p(c,w,m) − p(c,w,H)
delta       = distance(S) − distance(E)
drift(m)    = 100 × mean over c and pairs u<v of |p(c,u,m) − p(c,v,m)|
```

For example, moving ten points up in one context and ten down in another
contributes ten points to distance and zero to signed change. Drift uses
all three time pairs, giving the same name a temporal reference. It need
not be smaller than the name distance. Absolute gaps include finite-sample
variation. A positive delta favors Emotion on this particular response
measure. A negative delta favors Stone. No ordering is required for Veln.

The [two primary estimates](results/analysis/checks.csv) concern Ready,
one per system. Checked is the comparison. Draw 12 seed labels with
replacement 4,000 times with random seed 141013, retaining all the
temperatures, contexts, names and waves of a sampled label together.
The reported endpoints are sorted draws 100 and 3900. The direction
check requires the same strict sign at both endpoints, in each wave,
in each half of the seed labels, and after every single-seed omission.
These are descriptive ranges with few clusters and no multiplicity
adjustment. The observations share service times and prompts.

Separately, for each context and wave enumerate feasible totals from
observed stops to observed stops plus missing responses in each of H,
E and S. Use the same H total in both gaps. Average the minima and
maxima across contexts and waves to bound delta for all 48 settings.
These bounds use observed replies even in incomplete settings, so the
complete-case estimate can fall outside them. They address missingness
alone. They are separate from the seed-resampling ranges.

## Secondary views

- [Summary](results/analysis/summary.csv) gives distances, signed changes,
  mean rates and drift. The menu, insert, position and temperature subsets
  each select just one dimension. A mean averages the three waves equally.
- [Pairwise](results/analysis/pairwise.csv) includes all six pairs of
  names. Within is the mean absolute gap. Averaged takes the absolute
  value after averaging the signed gaps over time within each context.
  Shift is the mean absolute change in a signed gap between two waves.
  Positive and negative count contexts with the same strict sign in
  all waves.
- [Influence](results/analysis/influence.csv) gives the distances and
  delta within a context, and the delta after omitting it. Looking for
  the largest cell is exploratory.
- [Transitions](results/analysis/transitions.csv) counts gains and losses
  of standalone Stop for identical inputs. [History](results/analysis/history.csv)
  intersects the previous study and all three new measurements for
  HeartField alone. The other names do not enter this denominator. Earlier
  observations are excluded from the primary comparisons.
- Neither elapsed time nor a model change is established as the cause of
  any change in response. Repeating a seed does not guarantee identical
  sampling. The label contrast can include spelling, tokenization and
  associations. Generalization requires additional names and time periods.

## Offline checks

Python 3.12 standard library from this directory

```sh
python3 -B -I -S lexicon.py check
python3 -B -I -S -m unittest discover -s .
python3 -B -I -S analyze.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The independent verifier reconstructs matching and the primary estimates
from the exported digits. With the private journals available,
`env -u OPENAI_API_KEY python3 -B -I -S lexicon.py replay` reconstructs
the public projections. `python3 -B -I -S timing.py` rechecks request
identity, timing and input usage. The acquisition driver can issue paid
requests and is unnecessary for these checks.
