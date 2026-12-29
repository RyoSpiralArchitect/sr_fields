# Evidence and reproduction

[English](README.md) · [日本語](report.ja.md) · [Bilingual reader](results/analysis/explorer.html#en/wish) · [Original plan](plan.md) · [Exploratory supplement](exploratory.md)

## Timing and limits

The [earlier study](../story-intent-exchange/README.md) motivated both the
English-host language switch and the Field-order comparison. The new
inventory uses separate seed labels. Prior observations never fill a
missing answer. The local plan, exact prompts, decision rules in prose and
inventory were committed in `629e770` on 27 December 2026 at 04:17:36 JST.
The first local journal row was registered at 04:17:54. The first 16
requests were format checks, with the first sent alone. The draft PR
was opened during collection. The scoring implementation in `6d72595`,
the [additional contrasts](exploratory.md) in `a3abf33`, the independent
recount in `038c7f3` and the two-direction summary in `40a6833` followed
during collection before inspecting choices. The timestamps document
our local process. We did not preregister with a third party.

The coverage record gives a receipt digest and an estimated cost using
the same frozen rates as the earlier study. It does not expose a provider
transaction log or verify billing. Only recorded outcomes are projected.
A menu number is a choice among supplied first replies. Even if the model
asks a question it could later use the object. No cognition, free writing,
reader reaction or conversational memory is measured.

## Exactly what changed

[Stimuli](stimuli.json) · [Original menus](../ground-body-six/prompts.json) · [Input lock](design-lock.json) · [Collector](study.py) · [Stop guard](dispatch.py)

The **host** language controls the policy, instruction, initial sentence
and three response options. The **wish** language controls the second
sentence, including its noun. A mixed condition changes that sentence
inside the same user message. The two new objects are tested in the
English host only. All other words in the English suggestions remain
unchanged.

| Style | Between sentences | Delimiters around the wish |
|---|---|---|
| `inline` | One space for English hosts, empty for Japanese hosts | None |
| `quote` | Same as inline | U+201C and U+201D |
| `line` | One LF | None |
| `separate` | One LF | U+201C and U+201D |

All four preserve punctuation and two LFs before the reply menu. Both
languages use the same quotation characters. In particular there is no
speaker label. A quoted sentence can change perceived attribution.
The same noun may overlap lexically with the reply, or may only correspond
through translation. A different verb can change the writer's intent.
These manipulations cannot by themselves identify a salience mechanism.

The hash shuffle interleaves the main and fresh panels within blocks of
seed, temperature, menu and named object slot. They share collection time.
The fresh panel is a change of nouns and suggestions on this one story.
The same seed label gives a matching key, with no promise of identical
outputs. Temperature 0.4 and 1.0, six menu orders, five policies, both
object mentions and 12 seeds give 1,440 settings per condition.

The five policies, in reader order, are the common instruction alone,
Ground, Body, Ground → Body and Body → Ground. Every request is independent.
The build excludes model-facing condition names or study IDs. Before
scheduling another request the sender rechecks the stop flag after
pacing, under the same lock used to signal a rejection. Already admitted
requests are drained. A simulated rejection during the wait checks this
case. The earlier study's collector stays frozen.

## Public evidence

[Digit ledger](results/wish/observations.csv) · [Coverage and metering](results/wish/coverage.json)

- `panel` selects main or fresh. `object` indicates which noun is mentioned.
  `menu` gives the displayed order of A, B and Q. In the main panel A is the
  key and B the envelope. In the fresh panel A is the coin and B the notebook.
  `layout` uses the inherited letters R and S for the two suggestion slots.
- A valid reply is one ASCII digit after stripping surrounding whitespace.
  `position` is one-based. `item` decodes that position in the literal menu.
  The named suggestion N is the choice equal to `object`, U the other
  suggestion, and Q the question. Missing outcomes have no choice.
- [Raw counts](results/analysis/raw.csv) retain every valid reply in each
  condition. [Support](results/analysis/support.csv) counts how many whole
  settings were usable. [Matched rates](results/analysis/rates.csv) require
  all 24 replies per main-host setting or all eight replies for fresh.
  Missing zero in a matched row describes that subset. Subtract its
  `n` from `planned` to see how many settings were excluded.
- `axis=all` is the overall result. The other rows are overlapping
  breakdowns. `menu` always means literal A/B/Q order. `order` is relative
  N/U/Q order. At a fixed relative order, switching objects also switches
  the two suggestions' literal positions.

## Crossed comparisons

[Effects](results/analysis/effects.csv) · [Paired transitions](results/analysis/transitions.csv) · [Host and object panel comparisons](results/analysis/crossed.csv)

At fixed host, panel and wording let Y be the percentage choosing N.
Language contrast is Japanese minus English at each format. For a Japanese
host this direction goes from mixed to same language. In each wish
language the quote effect averages quoted minus unquoted across both line
positions. The line effect averages new line minus inline across quotation
conditions. Their interaction is the quote difference on a new line minus
the quote difference inline. Report combined formatting as separate minus
inline. A comparison of bare Japanese and separately quoted English
changes two factors together. Compare it with the fixed-format gaps.

Transitions are ordered from the first condition to the second. For example
QN means a question first and the suggestion naming the object second.
Subtract NQ and NU from QN and UN, then divide by the number of matches
and multiply by 100 for the change in points.

The host comparison requires 48 responses for each matched setting.
Left is English host and right is Japanese host. For the object comparison,
left is main and right is fresh, both in the English host with the original
wording only. Match all 16 responses at identical slot labels. The nouns
and the contents of the suggestions change together. In both comparisons,
`switch_change` is the right-hand language gap minus the left-hand one.

[Tracking](results/analysis/tracking.csv) compares both noun mentions
without changing the menu. A hit requires both selections to follow their
respective mentions. Match all 16 answers for a single wording across
objects, languages and formats. Up to 720 matches per host, wording and
panel. The four counts both, English only, Japanese only and neither
are mutually exclusive.

[Question positions](results/analysis/positions.csv) · [Reversals](results/analysis/reversal.csv)

Hold seed, temperature, mentioned object and relative order of suggestions
fixed. Move Q through three positions. Require both Field orders across
all positions, both wish languages and four formats for the selected
wording. This gives 48 replies in each of 96 blocks. At a position,
`before` counts N for Ground → Body and `after` counts N for Body → Ground.
Subtract the last-position gap from the first-position gap. Both can
have magnitude up to 100 points, so their difference can reach 200.
The other three policies do not enter these comparisons.

## Decisions and sensitivity

[Six decisions](results/analysis/criteria.csv) · [Contrast details](results/analysis/sensitivity.csv)

The [plan](plan.md) specifies four questions, including two assessed
separately on the original and new object pairs. All six decision rows
refer to the English host. A 95% support requirement takes precedence over
any observed change. For consistency the reported value is the smallest
of the four format means, with an additional sign check on each of the
twelve individual gaps. The combined comparison uses equal weights for
the three wording pairs and includes exactly ±10 points in the outer bands.

For each linear contrast the sensitivity table resamples entire seed
labels, applying the same 4,000 draws to paired conditions. Each draw
pools retained settings. Endpoints are order statistics 100 and 3,900.
The seed-omission range drops one label at a time. Missing lower and upper
bounds use all scheduled settings, assigning each unavailable endpoint to
zero or one according to its signed coefficient and preserving every known
endpoint. These bounds concern the full planned contrast and need not
contain the estimate on the smaller complete subset. No range accounts
for new stories, model choice, multiple testing or language conventions.

[Rewording](results/analysis/rewording.csv) and [overlap](results/analysis/overlap.csv)
answer the [supplementary questions](exploratory.md). In a pattern code
the three bits refer to quote only, line only, then both for the English
wish. A one denotes N. All eight patterns partition the plain-Japanese-only
subset. The all-four-format counts use all complete settings.

[Reciprocal language switches](results/analysis/bilingual.csv) use the
same 48-reply matches as the host comparison. Mixed minus same language
is the mean of the moves away from each host's language. Japanese minus
English is the mean of changing the wish to Japanese in each host.
`separate_minus_inline` measures how each difference changes when adding
both marks. This descriptive decomposition was added during collection.
It is restricted to the key and envelope because the other two nouns only
have an English host.

The [joint pattern table](results/analysis/joint.csv) was added after
the results. Each digit gives the presence of N in host/wish order
EN/EN, EN/JA, JA/JA, JA/EN. Thus `p0101` counts N only for the two mixed
prompts and `p1010` counts N only for the same-language prompts. A gain
requires N in the mixed prompt and Q or U in its same-language counterpart.
The host labels on `en_gain` and `ja_gain` refer to the unchanged host.
The sixteen pattern counts partition the same 48-reply matches.

## After inspection and independent review

The [order table](results/analysis/order_patterns.csv) counts individual
blocks for the plain original English wish and English host. Each pair of
labels records the change in N from Ground → Body to Body → Ground, first
with Q first, then with Q last. `gain_loss` requires both changes within
the same block. `flat` means the N indicator stayed the same. This gives
a different comparison from the difference between average gaps. In the
separate split of the bilingual comparison by relative order, use
`compare=host` and `axis=order` in [crossed.csv](results/analysis/crossed.csv).
Count positive `left_switch` with negative `right_switch`, grouped by
which suggestion comes first after removing Q.

The [code point supplement](results/analysis/digit_codes.csv) gives only
the experimental ID and the Unicode code point of the single rejected
decimal digit in each of 19 receipts. This supplementary projection can be
checked against the private read-only journal with
`python3 -B -I -S wish_diagnostics.py project` on the original machine.
Like the public ledger it cannot establish the provenance of the responses
by itself. The primary ledger and all primary results keep those items
missing. [Alternative readings](results/analysis/digit_readings.csv)
compare strict ASCII, Unicode NFKC normalization and Unicode decimal value
on the same menus. The latter two are post hoc. `valid` covers both panels,
`common48` is the matched denominator for the bilingual comparison and
`positive_both` counts how many of the 12 wording and format combinations
gained N in both directions. The original decision criteria stay fixed.

## Offline verification

Use Python 3.12 from this directory. The inventory rebuild uses sibling
modules in this repository. The independent recount uses only the standard
library, public files and frozen input digests. No API key is needed.

```sh
python3 -B -I -S study.py check
python3 -B -I -S study.py verify
python3 -B -I -S -m unittest discover -s . -p 'test_*.py'
python3 -B -I -S analysis.py check
python3 -B -I -S overlap.py check
python3 -B -I -S wish_diagnostics.py check
python3 -B -I -S verify.py
python3 -B -I -S reader.py check
```

Use `write` in place of `check` on the three table generators and reader
to rebuild derivatives. The reader embeds one decoded character per scheduled
response, including a dash for each missing choice. Change the interface
language independently of the prompt. The controls update the URL fragment.
The exact-digit panel shows a single slot even if it is excluded from a
complete comparison.

With Node 22, run `node check_reader.cjs` to compare the reader's calculations
with the CSV rows. The check covers the literal menu and other filters,
the nine transitions at each question position, both-object pairs,
reciprocal language switches and all four tabs in English and Japanese.
It runs the JavaScript
with a minimal document stub. Layout and mouse interaction need a browser.

Run `python3 -B -I -S bundle.py` from a complete checkout to create
`.runs/story-wish-format/share/sr-fields-story-wish.zip` at the repository
root. Extract the full archive, open `index.html` and use the same commands
from `experimental/story-wish-format`. The archive contains both story
readers, their tables, the earlier interrupted checkpoint and the explicitly
listed dependencies. Some links to older experiments require the full
repository. Private journal replay with `study.py replay` requires the
original machine. The explicit live modes are separate from verification.
