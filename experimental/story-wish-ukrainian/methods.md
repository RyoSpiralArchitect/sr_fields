# How to read and reproduce the Ukrainian extension

[English](README.md) · [日本語](report.ja.md) · [Українська](report.uk.md) · [Reader](results/analysis/explorer.html#en/matrix) · [Plan](plan.md) · [Exploration](exploration.md)

## Order of work

The [previous English–Japanese study](../story-wish-format/README.md)
motivated this replication. We kept its model and prompt builder. All
observations here come from a new schedule with new seed labels. Historical
outcomes appear only as context.

- `79dbfd8` fixed the [plan](plan.md), [Ukrainian material](uk.json),
  [collector](uk_study.py) and [input hashes](design-lock.json) at
  03:59:24 on 30 December 2026 in Japan. The first request was entered
  locally at 03:59:35 JST (18:59:35 UTC on 29 December).
- After the transport and initial response format checks, `c125dd1`
  described the supplementary prediction exercise and directed comparison.
  The scoring code (`01dff3a`), independent recount (`3c25cdb`, `329f774`)
  and reader (`79ea6cc`) were developed with synthetic checks during
  collection, before inspecting the choice results.
- During collection, `8efb573` specified the [historical comparison](bilingual-control.md)
  before looking at the new choices. Its [control table](results/analysis/control.csv)
  separates the change between bilingual samples from the change in
  support when including all Ukrainian conditions. No historical seed
  is paired to a current seed.
- After seeing transport losses, `03fbb4e` described a [missing-answer
  diagnostic](missing.md) before inspecting choices. It extends the
  planned endpoint bounds to object and temperature margins and to format
  means. It leaves all eligibility and decision rules intact.
- We inspected the [single reversed comparison](exception.md) after
  reading the results. Those matched menu analyses are post hoc. They
  use only recorded responses.
- A second post hoc check [compares Field order](results/analysis/order_history.csv)
  at the earlier 48-reply and current 72-reply block definitions. Both
  use the English original in plain text. The 48-reply rule omits the
  Ukrainian wishes from the completeness requirement. These blocks
  hold relative suggestion order, object, label and temperature fixed.
  Their 48 replies have a different definition from the bilingual
  comparison across hosts above.
- The [post-review comparison](readback.md) reads all three ledgers again
  and adds matched order contrasts, policy signs and predictions grouped
  by menu. It also documents a second, small negative change among the
  eight alternate-object comparisons outside the 72 main switches.
- These local commits establish the order of work. There was no third-party
  preregistration. The directional cycle and held-out comparisons remain
  exploratory. They cannot change any decision in the plan.

## A single request

The model receives a system policy, then one user message. The user
message contains the instruction, a blank line, the story followed by
the wish, a blank line and three numbered first replies. The answer
requested is one digit, with a ceiling of 32 output tokens.

- The **host** sets the language of the policy text, instruction, initial
  sentence and menu. Field IDs and JSON keys stay constant. The **cue**
  sets only the wish language. `en → uk` starts with both in English and
  changes only the wish to Ukrainian. `uk → en` starts with both in
  Ukrainian. The two comparisons therefore have different baselines.
- The [English and Japanese templates](../story-wish-format/stimuli.json)
  and [earlier story](../ground-body-six/prompts.json) are unchanged.
  The [Ukrainian file](uk.json) gives the translated policy, cards, menu
  and three wordings. The coin is `срібна монета` in the reader's noun
  list and `срібну монету` in the wish. The alternate objects occur only
  with the original wording and an English host.
- The four styles are `inline` (plain), `quote` (curly double quotes),
  `line` (one LF before the wish) and `separate` (both). Inline placement
  uses the host's separator, a space in English and Ukrainian or nothing
  in Japanese. Quotes include the final punctuation. No speaker label
  is added. The wish and menu stay in one user message.
- The policies are the common instruction alone (`base`), GroundField
  (`ground`), BodyField (`body`), GroundField followed by BodyField (`gb`)
  and the reverse (`bg`). Both orders contain the same two cards. The
  common policy is present throughout.

Each setting fixes seed label, temperature, named object, literal three-item
order and policy. There are 12 × 2 × 2 × 6 × 5 = 1,440 settings. The seed
labels run from 145001 through 145012. Temperatures are 0.4 and 1.0.
The experiment matches separate calls on these coordinates. Shared labels
do not guarantee the same random draws or deterministic replay.

| Panel | Hosts × wishes × wordings × styles | Per setting | Scheduled |
|---|---|---:|---:|
| `main`, key A and envelope B | 3 × 3 × 3 × 4 | 108 | 155,520 |
| `fresh`, coin A and notebook B | 1 × 3 × 1 × 4 | 12 | 17,280 |

The collector hashes the seed, temperature, layout and mention block to
order blocks, then hashes the request ID to order calls within each block.
The first occurrence of each host × wish language × style combination
is moved to the front. The 36 checks, including the first standalone
probe, count toward the total. The [dispatcher](../story-wish-format/dispatch.py)
records each ID before sending, compares any existing prefix with the
frozen inventory and admits each ID at most once. Terminal rejections,
a failed check or sustained transport failures stop admission. Workers
already admitted may finish.

## From the answer to an outcome

In [observations.csv](results/three/observations.csv), `layout` encodes the
permutation with R for A and S for B. `menu` gives the literal order in
A, B and Q. `object` is the mention. `position` is the digit after removing
outer whitespace, `item` is the menu entry at that position. The primary
reading accepts only ASCII 1, 2 or 3. Q asks what feeling the reader should
be left with. N selects the named object and U the alternative.

For example, with menu QBA and mention B, digit 2 gives N, digit 3 gives U
and digit 1 gives Q. With mention A on exactly the same menu, digit 2 gives
U. The three roles always sum to the number of valid responses.

The [coverage record](results/three/coverage.json) seals the public ledger
and aggregates usage. The frozen estimates use USD per million tokens of
0.10 for ordinary input, 0.01 for cached input, 0.125 for cache writes
and 0.50 for output. Subtract cached and cache-write tokens from input
before pricing it. Report any cap for unmetered attempts separately. The
conservative inventory ceiling and USD 60 allowance are distinct from
the usage estimate. Provider receipts stay private. The public checks
cannot authenticate a provider transaction or determine the invoice.

### Denominators and decisions

[Raw choices](results/analysis/raw.csv) retain each cell's available
responses and missing count. [Support](results/analysis/support.csv)
counts settings with **every** required reply within a panel. Only those
settings enter the [matched rates](results/analysis/rates.csv). Filter
after matching. `axis=all` is the whole sample. `menu` holds A and B in
literal positions and `order` expresses their positions relative to the
wish with N and U. Different axes overlap and should never be summed.

[Transitions](results/analysis/transitions.csv) count all nine ordered
changes. `QN` means a question at the source and a named suggestion at the
target. `points` is 100 × (QN + UN − NQ − NU) / n. Rows with `source=host`
are the primary switches. The remaining rows compare the two switched
wishes at a fixed host. These are associations within a matched setting.
They do not track one answer being edited by the model.

[Ten decisions](results/analysis/criteria.csv) use the pre-collection rules,
with at least 1,368 full settings in the relevant panel. Insufficient
coverage takes priority. Zero never counts as a positive change. Integer
differences determine the outcome before rounding.

| Test | Estimate in points | Required in addition to coverage |
|---|---|---|
| Bilingual, one row | Smallest of 24 English–Japanese changes | Every change positive |
| Plain, four main rows and one alternate-object row | Original plain switch | At least +10 overall and positive in both object and both temperature margins |
| Formats, four main rows | Smallest of four equally weighted three-wording means | At least +10 for that minimum and all 12 individual changes positive |

For plain rows `positive` counts the four signs from the two object
margins and the two temperature margins. The four Ukrainian directions must all meet
a given rule to support the corresponding broad claim. These are descriptive
thresholds for this particular task.

### Missingness and variation

[Sensitivity](results/analysis/sensitivity.csv) compares full matching
with pair-only matching, requiring just the source and target. The extreme
bounds keep every known endpoint on the full planned denominator. For the
lower bound set a missing source to N and a missing target to non-N.
Reverse those assignments for the upper bound. These bounds can exclude
a complete-case estimate if missingness is selective.

Resample 12 entire seed labels with replacement 4,000 times using
`random.Random(145100).choices` on the ordered labels. Sum changes and
denominators across sampled labels together. Report sorted positions 100
and 3,900 (one-based) when all draws have support, and the range from
omitting each label once. This assesses variation within the recorded
labels. It does not sample new stories, translations or models.

The [rejected-digit projection](results/analysis/digit_codes.csv) has one
row per invalid output. It includes a code point only if trimming left
a single non-ASCII decimal digit. [Alternate readings](results/analysis/digit_readings.csv)
apply NFKC normalization or Unicode decimal conversion to those cases, then
rebuild the panels and all ten decisions. Transport errors and all other
failures remain missing. No supplementary reading replaces a primary result.

## Beyond the headline rate

[Tracking](results/analysis/tracking.csv) pairs the A and B mentions with
the same menu, temperature, policy and seed. Both replies must follow
the respective mention. Qualification requires the 24 replies from
2 mentions × 3 wishes × 4 styles at one host and wording. There are up to
720 pairs. `gain` and `loss` count acquisition and loss of that joint outcome.
The reader always includes both mentions here, even if a single object
is selected above.

[Question positions](results/analysis/positions.csv) compare `bg` minus
`gb` at each placement of Q while holding the relative order of N and U.
Each of 96 possible blocks fixes the seed, temperature, mention and relative
order. Within a host and wording it requires 3 positions × 2 Field orders
× 3 wishes × 4 styles = 72 replies. The [order table](results/analysis/order.csv)
reports the first gap minus the last. `gain_loss` requires a gain first
and a loss last in the very same block. `loss_gain` is the reverse.
A shift in both averages may involve entirely different blocks. Moving Q
can change the numerical position of each suggestion.

[Reciprocal changes](results/analysis/reciprocal.csv) compare two host
directions on the same settings. If a and b are the two directed changes,
`mixed_minus_same` is (a+b)/2 and `second_minus_first` is (a−b)/2, the
average advantage of the second wish language across the two hosts.
`gain_gain` counts a gain on both switches in one setting. The
[nine-cell table](results/analysis/matrix.csv) counts how many of the three
same-language and six mixed cells gave N in each setting. `all_mixed_only`
requires six mixed hits and zero same-language hits, `all_same_only` the
reverse. The overall gap uses 6n and 3n denominators.

[Formatting](results/analysis/format.csv) averages the three wordings
equally. For plain, quoted, new-line and both rates I, Q, L, B, the quote
effect is ((Q−I)+(B−L))/2, the line effect is ((L−I)+(B−Q))/2 and the
interaction is B−L−Q+I. `both` is B−I. `switch_*` compares languages at the
same format. `plain_switched_minus_both_same` changes two factors together.

### Exploratory analysis

The [supplement](exploration.md) specifies the three pair means, the
directed cycle C and four prediction models. The [structure table](results/analysis/structure.csv)
summarizes each wording and style, overall and by policy. In the mean row,
`span` averages 12 within-cell ranges. The range of the three overall pair
means answers a different question. A cycle of zero can coexist with
large reciprocal changes.

[Held-out folds](results/analysis/folds.csv) fit each specification on
eleven labels, separately in each of the 12 wording and format cells.
Predict N for the nine host × wish combinations at the omitted label.
`clipped` counts fitted probabilities outside [0,1] by more than 1e−12
before clipping. [Prediction summaries](results/analysis/prediction.csv)
pool squared errors by the number of held-out replies. Positive
`improvement` means a lower Brier score than the preceding specification.
`folds_improved` counts reductions above 1e−12 across the twelve omitted
labels, after pooling the wordings and styles within each label.
Any fold without training or test data leaves the aggregate unscored.

Adding Ukrainian also changes script, wording, tokenization and lexical
overlap. The supplied translations have no independent native-speaker
equivalence assessment. A switch may signal a change of speaker or a
different use of a quote. These outcomes alone cannot distinguish those
possibilities or measure attention. The fixed menu concerns the first
reply on one model and one story.

## Reproduce offline

Use the repository or extract the entire ZIP. From this study directory,
Python 3.12 and Node 24 suffice. All commands below run offline. The
reader itself needs only a browser with JavaScript enabled.

```sh
python3 -B -I -S verify_uk.py
python3 -B -I -S uk_study.py check
python3 -B -I -S uk_study.py verify
python3 -B -I -S wish_tables.py check
python3 -B -I -S control.py check
python3 -B -I -S mirror.py check
python3 -B -I -S readback.py check
python3 -B -I -S wish_figure.py check
python3 -B -I -S wish_reader.py check
python3 -B -I -S -m unittest discover -s . -p 'test_*.py'
node --check reader.js
node check_reader.cjs
```

- [Independent recount](verify_uk.py) imports only the standard library.
  It decodes the public digits, reconstructs the complete grids and checks
  the principal contrasts. It solves the four least-squares projections
  from design columns separately from the analysis formulas.
- [Collector](uk_study.py) `check` regenerates the request inventory and
  compares its hashes. `verify` checks the exported event mapping and
  coverage. These can take more memory than the independent recount.
- [Tables](wish_tables.py), [historical comparison](control.py), [mirrored menus](mirror.py),
  [signed changes](wish_figure.py) and [reader](wish_reader.py)
  compare regenerated bytes in `check` mode. Substitute `write` to rebuild derived files.
  The Python tests include a slot-by-slot comparison with the ledger.
  The [Node check](check_reader.cjs) compares the page's counts to the
  CSVs and tests URL state across three languages.
- [Bundle](bundle.py) writes a deterministic ZIP under
  `.runs/story-wish-ukrainian/share/` in the repository root. The archive
  includes two earlier readers and the allowlisted dependencies. From the
  extracted root, `shasum -a 256 -c SHA256SUMS.txt` verifies its manifest.

Private receipt replay and the initial digit projection require the
collector's local journal. Neither is needed to reproduce the public
analysis. Only the explicit live modes incur provider calls. Do not use
them to check published results.
