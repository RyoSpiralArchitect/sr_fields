# Evidence and reproduction

[English](README.md) · [日本語](report.ja.md) · [Plan before collection](plan.md) · [Exploratory questions](exploration.md) · [Prompt sentences](cues.json) · [Messages and menus](../ground-body-six/prompts.json)

## Three ledgers

The local study began from the interrupted record at `6ecc368`. The inputs,
contrast definitions, labels, budgets and stopping policy were fixed in
`c06b7b6` before dispatch. The first scoring code was committed in `cba0128`
before reading the exchange outcomes. The supplement was written after
examining the exchange and before reading focal choices. It includes a
separate post hoc recount of unmentioned choices. No result from the prior
interrupted study is counted as a response to a new request.

| Wave | Inventory | Purpose |
|---|---:|---|
| [exchange](results/exchange/coverage.json) | 23,040 | New story prompts on 12 new seed labels |
| [focal](results/focal/coverage.json) | 17,280 | Six scenes, original four menus, five policies, six reused seeds |
| [partners](results/partners/coverage.json) | 40,320 | Remaining 140 policies on the original single menu, first two reused seeds |

The user message asked the model to choose the first reply it would give.
The answer was one digit. The host language sets the common policy, optional
Field instructions, user instruction, opening message and reply choices.
The second language only sets the added sentence. Keep the original separator
between sentences (a space in an English host, none in a Japanese host).
Mixed prompts thus alter language continuity, exact word overlap and
possibly segmentation. Both translations and the choices are fixed. A
question about the desired reading experience is compatible with later
using the object. These forced choices do not measure writing quality,
intent recognition, compliance, mental states or future behavior.

All requests use the same GPT-6 Luna settings, including temperatures 0.4
and 1.0, top_p 1, no reasoning effort, standard tier, store disabled and
a 32-token output allowance. Positions and Field order are explicitly
assigned. Seed labels match requests but cannot ensure deterministic
outputs. Grouped hash shuffling holds closely related requests near each
other. A few front-loaded format checks come from the inventory. No extra
paid judge or probe. The collector retains failures and stops adding IDs
on a new 429. Historical and new raw journals are separate. A retake ID
starts with `r-` and contains the corresponding earlier inventory key.
The request bytes are compared directly against the previous generator.
Each earlier status is preserved, including cases with no response at all.

## Reading the story tables

For the story, A is the key and B the envelope. N is whichever of A or B
the sentence mentions, U the alternative, Q the question. NUQ therefore
means ABQ for an old key and BAQ for a white envelope. Raw `menu` is the
actual presentation order, `layout` maps Q, R and S to Q, A and B for the
two-suggestion menus. A letter in the response column is decoded from the
number and the menu. The timing of separate calls supplies no conversational
history.

- [Primary comparisons](results/analysis/primary.csv) and [splits](results/analysis/splits.csv).
  The direct exchange matches all four sentences at fixed seed, temperature,
  named object, policy, host, cue language and menu. Order comparisons use
  just the two opening statements for the same object with the two
  suggestions reversed, always keeping Q last. The Field comparison holds
  NUQ and the opening statement fixed. Its denominator is the number of
  successful baseline and Body → Ground pairs. The English order and Field
  rows are comparators.
- [Factorial](results/analysis/factorial.csv) and [transitions](results/analysis/transitions.csv).
  The counts use only complete quartets within each host and cue pair.
  At each location subtract the statement rate from the wish rate. The
  average of these two changes is the wording term. The location term
  instead averages ending minus opening at fixed formulation. Their sum
  equals the diagonal contrast. The interaction is the wording change
  in the ending minus the wording change in the opening. The labels
  describe four actual sentences. The ending statement may imply a
  decision, and the opening wish may feel unusual for an unfinished story.
- [Crossed languages](results/analysis/languages.csv) uses the intersection
  of all 16 replies, giving each setting equal weight. The first language
  indicates the host. The second indicates the sentence. Values may differ
  slightly from the within-language quartets. The two main language contrasts
  are Japanese minus English, averaged over the other factor. The interaction
  is JA/JA minus JA/EN minus EN/JA plus EN/EN.
- [Paired changes](results/analysis/cue_changes.csv) and
  [mixed gap](results/analysis/mixed_gap.csv) are exploratory. Keep the
  same 16 replies. Contrast the switched sentence with the same-language
  sentence for each host. Each two-letter count gives the before and after
  roles in that order. The gap averages the two switched-minus-same differences.
- [Object swaps](results/analysis/tracking.csv) pair identical literal
  menus across A and B mentions, in that order. NN means following both
  mentions. [Position switches](results/analysis/order_pairs.csv) hold
  the mentioned object fixed and change presentation order. These are
  different interventions. [Five-policy comparisons](results/analysis/policies.csv)
  require all five responses for that sentence, without requiring the
  other sentences. The interaction is mean pair − Ground − Body + baseline.
  This linear contrast can be outside ±100 points.
- [Tracking changes](results/analysis/tracking_changes.csv) was added in
  review. At fixed host and sentence type match both object mentions in
  both cue languages on the identical literal menu. Count whether both
  choices track the named object in English only, Japanese only, both or
  neither. This uses four complete answers per setting.
- [Question position](results/analysis/question_position.csv) is an exploratory
  regrouping. For one frame hold the seed, temperature, object and relative order
  of the two suggestions fixed. Require 24 valid replies together across the
  four language settings, three positions of Q, and two Field orders. At each
  position count the transition from Ground → Body to Body → Ground. In the
  table, `before` and `after` count N, and the two-letter codes retain every
  paired outcome. There are 96 blocks per frame. The two missing exchange
  outcomes involved other policies. Moving Q also moves one or both suggestions.
  The three positions cannot isolate a preference for a question from a
  preference for a digit or for an adjacent pair of suggestions.
- [Menu counts](results/analysis/menus.csv) give every valid choice per
  cell without matching. [Other-object choices](results/analysis/alternatives.csv)
  also preserve literal word order. The U-to columns show what happens
  when the two suggestions swap positions at fixed Q position.

Bootstrap ranges resample 12 entire seed labels with replacement 4,000 times
using a fixed generator seed. Endpoints are sorted observations 100 and
3,900 (one-based). Leave-one-seed ranges repeat the contrast with each label
removed. The deterministic missing-data bounds use all scheduled settings.
Even a setting with an incomplete quartet may contain both endpoints. These
bounds need not bracket the smaller complete-quartet estimate. They are
unrelated to sampling uncertainty. None of the ranges represents sampling
of new stories, translations or models.

## Reading the six-scene tables

[Original criteria](../ground-body-six/plan.md) · [Two tests](results/analysis/tests.csv)
· [All overlap counts](results/analysis/overlap.csv) · [Original menu](results/analysis/single.csv)
· [Six-scene swaps](results/analysis/six.csv) · [Opening comparison](results/analysis/opening.csv)

In the single menu Q is a question, R a reflection and S one suggestion.
For each of 66 unordered pairs, use the same settings for both Field
orientations. The partner contrast on S gives the focal pair weight 1,
the 20 pairs sharing one member weight −1/10 each, and 45 disjoint pairs
weight +1/45 each. Only the first two seeds have this full grid.
[Suggestion contrasts](results/analysis/suggestion.csv) average the twelve
scene-language cells equally and report both orientations, each seed and
temperature, layout and leave-one-scene-out estimates.

In the two-suggestion menu, D is the percentage choosing N minus the
percentage choosing U across both cues, with questions in the denominator.
[Prior mention](results/analysis/mention.csv) compares the pair mean
against baseline on the same ten responses (two cues × five policies).
[Rates](results/analysis/rates.csv) and [paths](results/analysis/paths.csv)
also match all 15 responses when adding the no-mention control. In the
latter table, cue codes read A then B. Bare codes prepend the no-mention
response. The six-scene counts are simpler, requiring both cues for each
individual policy. They can use more observations. [Sequence](results/analysis/sequence.csv)
and [repeated pairs](results/analysis/repeated_pairs.csv) show different
kinds of matches. The latter requires the same pair on both dates.
[Repeated slots](results/analysis/repeated_slots.csv) separates older
successful requests from formerly missing ones. The old insufficient
classification remains unchanged.

[Repeatability](results/analysis/repeatability.csv) uses the single menu
and previously valid observations for seeds 142001 and 142002. For each
historical reply, compare agreement on the exact payload and on the
other seed with the same menu. For ordered pairs retain only settings also
observed with the sequence of Fields reversed on the original seed. Counts
include both matching, only one matching and neither matching. A setting
may also provide another setting’s comparator. These are exploratory
agreement rates. They do not measure random-seed determinism.

## Offline verification

Run from this directory in the same repository with Python 3.12. Sibling
experiments supply the frozen compiler and scorer. No key or third-party
package is needed. The independent recount uses the standard library and
reads the files without importing the collection code.

```sh
python3 -B -I -S exchange.py check
python3 -B -I -S -m unittest discover -s . -p 'test_*.py'
python3 -B -I -S story.py check
python3 -B -I -S retake.py check
python3 -B -I -S diagnostics.py check
python3 -B -I -S repeatability.py check
python3 -B -I -S verify.py
python3 -B -I -S reader.py check
```

The scorers, diagnostics, repeatability script and reader accept `write` to regenerate the
derivatives. With the private journals available, `exchange.py replay all`
also checks the original receipts and metering. A read-only rerun of the
historical prefix uses `../ground-body-six/snapshot.py --replay`. Live
dispatch is a separate action. The original journals and
the three sets of response files are distinct pieces of evidence.

The portable edition can be exported from a complete checkout with
`python3 -B -I -S bundle.py`. It includes the current reader, ledgers,
scoring sources and their required public dependencies, plus the old
checkpoint. Extract the archive before opening `index.html`. Use the same
offline commands from `experimental/story-intent-exchange`. Some historical
cross-study links in the earlier notes require the full repository. Private
journal replay needs the original machine.

The locked collector is retained as a historical record. Its stop check
precedes pacing, so a rejection during the wait could allow one more job
to be scheduled before draining. No HTTP 429 was observed in these three
new waves. Subsequent collection should recheck the stop signal after pacing.
