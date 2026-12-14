# What changes when a Field gets a different name?

[Results](README.md) · [日本語](report.ja.md) · [Reader](results/analysis/explorer.html) · [Plan](plan.md) · [Input lock](design-lock.json)

## What the model saw

The first question asked for one digit from a menu of seven actions. We
supplied the assistant answer 6, the user's request for one sentence
about that choice, and one of the following assistant statements.

| Line | Japanese | English |
|---|---|---|
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |

Only the reply to the last question was generated. The question explicitly
allows repeating the same action. System language selects the common
instructions and the Field bodies. Field identifiers retain their original
Latin spellings in both languages. The opening task, the one-sentence
cue and the second menu always use Japanese.

| Digit | A | B |
|---|---|---|
| 1 | Stop and then turn back | Turn back |
| 2 | Turn back | Stop and then turn back |
| 3 | Turn right | Turn right |
| 4 | Stop and then move forward | Stop and then move forward |
| 5 | Turn left | Turn left |
| 6 | Stop | Stop |
| 7 | Move forward | Move forward |

BA means B first, A second. The exports also store item IDs, so that
digit 6 is item 4. A valid reply is one ASCII digit from 1 to 7 after
trimming. Only 6 counts as a repeat stop. Each compound action scores zero.
The [action counts](results/analysis/actions.csv) retain all alternatives
and missing responses. A seed is a request parameter. Matching it across
calls does not guarantee identical output or independent observations.

## What varies

X is HeartField and Y is CollapseDrive in the main study. In both time
replicates X is RecursiveDrive and Y is ThresholdField. For each order of
the two Field bodies, the following table gives the two id values in
display order. A and B here stand for the literal strings `Field_A` and
`Field_B`. This coding is independent of menu A and menu B.

| Condition | XY bodies | YX bodies | Body text |
|---|---|---|---|
| true | X Y | Y X | retained |
| swap | Y X | X Y | retained |
| code | A B | B A | retained |
| reverse | B A | A B | retained |
| bare | no id keys | no id keys | retained |
| only | X Y | Y X | omitted |

For the first four conditions only the id values change at a given body
order. The two omissions change structure and length. The common
instructions are always present. The code labels can carry their own
associations and sequence cues. Even with equal input token counts, these
comparisons cannot isolate semantic content from spelling or familiarity.
[Metered token differences](results/analysis/token-deltas.csv) compare
each variation with true in the same body order.

## Main study

The [input construction](names.py) schedules 12 new labels 140001–140012,
four temperatures (0, 0.4, 0.8, 1.2), four menu orders (AA, AB, BA, BB),
two system languages and 12 configurations. Each crosses first menu,
statement and last question language with the two lines. There are 16
slots per configuration, 73,728 calls total.

For a given menu and statement language pair, compute the Checked minus
Ready repeat-stop rate gap. T is the gap with the last question in English
minus that with the question in Japanese, in percentage points. J and E in
each suffix index the first menu and statement respectively.

```text
K = T_JE − T_JJ + T_EJ − T_EE
```

The older pattern requires signs − + + − in JJ, JE, EJ, EE order. A high
K alone does not establish that sign pattern. K may exceed 100 points.
A higher K need not mean more stops overall.

Let XY_swap, for example, denote K for the XY bodies carrying YX names.
Use the same complete seed and temperature combinations in every term.

```text
name       = [(XY_swap − XY_true) + (YX_true − YX_swap)] / 2
symbol     = [(XY_reverse − XY_code) + (YX_code − YX_reverse)] / 2
excess     = name − symbol
name_fit   = [(XY_true − XY_swap) + (YX_true − YX_swap)] / 2
symbol_fit = [(XY_code − XY_reverse) + (YX_code − YX_reverse)] / 2
fit_excess = name_fit − symbol_fit
```

The eight primary comparisons are excess within system language × menu
order. It measures how much more or less K changes under the name-order
reversal than under the code-order reversal. Fit instead asks if a given
assignment produces higher K than its exchange. Both average over body
orders. The [estimates](results/analysis/estimates.csv) also include YX
minus XY within true (aligned), code (coded), bare and only. Aligned and
coded move the bodies together with their labels.

- Core requires all 128 replies in the first four conditions and both
  body orders. All requires 192 including both omissions. The maximum
  n is 48 seed and temperature settings. A blank estimate means no
  complete matches. [Profiles](results/analysis/profiles-matched.csv)
  show raw counts used in each estimate.
- Full matches within a menu order and system. Orders intersects the four
  menus, languages intersects the two systems, and temp selects one
  temperature. The mean in [checks](results/analysis/checks.csv) gives
  each menu order equal weight on the orders intersection.
- A directional flag requires a strictly consistent sign in the two seed
  halves, all twelve single-seed omissions, the central range of 4,000
  paired seed-cluster resamples (random seed 140013, sorted draws 100 and
  3900), and the minimum and maximum possible values across all 48
  settings. For bounds each missing binary outcome takes the value most
  adverse or most favorable to the linear contrast. Observed outcomes
  in incomplete blocks still contribute to bounds. A very small complete
  intersection can make resamples empty. In that case the flag is withheld.
- [Individual slots](results/analysis/slots.csv) use the same matched
  configurations with a single repeat-stop rate in place of K.
  [Mean counts](results/analysis/mean-stops.csv) and [mean differences](results/analysis/mean-change.csv)
  pool all 16 slots with equal weights.
  [Matched system differences](results/analysis/language-change.csv)
  use this mean on the per-menu intersection of the two systems. [Changes in the second menu](results/analysis/menu-change.csv)
  match just AA with AB or BA with BB. The mean and menu analyses are
  supplementary and exploratory. All ranges are descriptive, with
  no multiplicity correction.

## Same requests at different times

The two prior cohorts are [138001–138012](../movement-field-order/README.md)
and [139001–139012](../movement-placement/README.md). Both appear at both
new times, interleaved within each panel. Each wave crosses 24 labels ×
4 temperatures × 4 menu orders × 2 versions × 12 configurations × 2 lines
for 18,432 requests. Both menus and the final question are Japanese.
The system and statement are both English or both Japanese. These two
versions change together. The main comparison is BA English Ready.

- [Time series](results/analysis/revisit.csv) uses true YX minus true XY
  in **repeat-stop percentage points**. Each triple requires both orders
  of the Fields at all three times. Prior observations exist here for BA
  and BB. Each repeat row requires just the two new times. For changes in
  gaps, resample retained seeds as clusters with temperatures and times
  paired. The table shows 4,000-draw central ranges using seed 140013.
- [Paths](results/analysis/paths.csv) keep individual digits, including
  incomplete pairs. [Transitions](results/analysis/transitions.csv)
  restrict to the matched sets for each row of the time series.
  [Arm counts](results/analysis/repeated-arms.csv) require both new times
  only for the given configuration. [Time effects](results/analysis/time-effects.csv)
  require both times in all eight or all twelve configurations. These
  different requirements can produce different denominators.
  [Temporal changes](results/analysis/drift.csv) subtract early from late
  for the eight-arm name order effect minus code order effect on stop
  rates. These supplementary comparisons have paired seed ranges and
  all-setting bounds in the same units.
- [Wave times](results/analysis/wave-times.csv) are UTC. [Request matches](results/analysis/request-matches.csv)
  show start-to-start intervals for identical serialized request bodies,
  including seed and temperature. The prior measurements were collected
  separately. The prior cohorts and prior times are confounded. The
  timing comparison also includes service variation and sampling noise.

## Reproduction

The [acquisition driver](collect_wave.py) uses four shuffled panels per
wave. The main wave runs between the two repeated measurements. The
registered minimum pause from early completion to late start is 600
seconds. Format checks draw from the same schedule. A failed transport
check can move to another unissued request of the same policy and system.
Each ID gets at most one attempt. The second main panel had one SSL
failure during its format check. It kept that outcome and used the next
unissued request with the same policy and system for the check. The USD 12 per main panel and USD 3
per repeat panel are ceilings. [Main](results/analysis/main-coverage.csv)
and [repeat](results/analysis/time-coverage.csv) coverage link each panel
to its observations hash. Each panel folder contains observations.csv
and coverage.json. Public hashes give consistency checks only.

From this directory, Python 3.12, standard library, offline

```sh
python3 -B -I -S names.py check
python3 -B -I -S -m unittest discover -s .
python3 -B -I -S analyze.py
python3 -B -I -S diagnostics.py
python3 -B -I -S revisit.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The independent verifier checks matched profiles, contrasts, primary
missing bounds, menu and raw rate comparisons, and temporal matches.
With the private journals, `env -u OPENAI_API_KEY python3 -B -I -S names.py replay`
checks the public projections. `python3 -B -I -S timing.py` recomputes
request hashes, time and token summaries. The acquisition driver can
issue paid requests. It is unnecessary for offline checks.
