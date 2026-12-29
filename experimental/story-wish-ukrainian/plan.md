# Does the switch travel to Ukrainian?

The [earlier study](../story-wish-format/README.md) found a higher share
of suggestions using a named object after changing the language of a wish
in either direction between English and Japanese. That was true at the
aggregate level in each of 12 wording and format combinations. This is
a new collection with contemporary controls. Historical replies never fill
a slot here. Freeze these rules, the strings, dispatch code and inventory
before the first request.

## What changes

Keep the story and three possible first replies. The host consists of the
policy, task instruction, unfinished story and menu. The wish is one sentence
between the story and menu. The model picks a single ASCII digit. Decode it
in the displayed order. N is the suggestion naming the requested object,
U the other suggestion and Q the question about the reader's feeling.

- Cross English (en), Japanese (ja) and Ukrainian (uk) independently as host
  and wish in the main panel. Use a key and an envelope. Test all nine cells
  for each of the three wording pairs extended into triplets and all four
  formats. The bilingual subset reuses the [same text](../story-wish-format/stimuli.json)
  and policy compiler as before.
- The [Ukrainian material](uk.json) includes a common policy and the two
  Field cards. Keep their identifiers, order and JSON keys. Use the same
  curved quotation marks for all languages. A plain separator is one space
  in English and Ukrainian hosts and empty in Japanese. The line manipulation
  replaces that separator with one LF. Two LFs precede the menu.
- In the fresh-object panel keep the English host and original wording, with
  the coin and notebook from the prior study. Cross all three wish languages
  and four formats. Use the Ukrainian accusative for the direct object.
  These are new responses about the same two additional objects.
- Use 12 new seed labels 145001 through 145012, temperatures 0.4 and 1.0,
  both mentions, all six literal menu orders and five policies (common alone,
  Ground, Body, Ground → Body and Body → Ground). Each condition has 1,440
  settings. The 108 main and 12 extra conditions require 155,520 and 17,280
  calls respectively. Use GPT-6 Luna with the earlier payload settings,
  one digit requested, 32 output tokens allowed. Randomize deterministically
  by seed, temperature, order and mention blocks and then by request ID.
  The first example of each host, wish and format triple is checked serially.

## Predictions and denominators

The transfer prediction is that a wish in another language increases N even
when Ukrainian replaces either side of an English/Japanese switch. The
alternative is a specific pairing or phrasing effect. A language with a high
same-language rate may have little room to increase. Report all directions
separately, including negative effects. Use oriented changes in percentage
points, switched minus same-language N at a fixed host and identical format.

Use the same 1,440 planned settings for comparisons. The main matched set
requires all 108 responses for the setting across the nine language cells.
Fresh requires all 12 in its own panel. For any planned decision below
require at least 1,368 complete settings (95%). If fewer, mark the decision
insufficient. These descriptive cutoffs are local to this experiment.

1. **Bilingual check.** Do English → Japanese and Japanese → English both
   increase N in each of the 12 wording and format cells? Require all 24
   oriented differences strictly positive. Report any misses individually.
2. **Plain transfer.** For the original plain wish, assess each direction
   involving Ukrainian separately (en → uk, ja → uk, uk → en and uk → ja).
   Require at least +10 points overall and positive changes for each noun
   and temperature separately. Full transfer on the plain wish requires
   all four. Keep partial outcomes visible.
3. **Wording and format.** For each of these four directions require all 12
   gaps strictly positive and the equally weighted mean over the three
   wordings at least +10 points in each format. Report every cell and the
   smallest mean. The broad prediction requires all four directions to pass.
4. **Other objects.** Use the same original plain rule in the fresh panel
   for en → uk. Compare en → ja alongside as a descriptive control.

## Planned readings

- Retain all raw choices and missing counts. Show the matched rates, all nine
  N/U/Q transitions for each switch and the directional differences by policy,
  noun, temperature, seed and relative suggestion order. For the main
  comparisons show a pairwise sensitivity requiring just the two endpoints.
  On the full matched grid compare the two switched wishes directly at
  each host. A cross-host average over directions can hide a cost on one side.
- For each language pair decompose the mean mixed minus same effect as half
  the sum of the two directional differences. Half their difference gives
  the advantage of the second wish language averaged over the hosts. Within
  the same settings count switches gaining N in both directions and the
  reverse. Count settings with N only on all six mixed prompts and on none
  of the three same-language prompts, and the reverse. Report by wording and
  format. Summarize the average of all six directed changes in each cell.
- Show the equal-wording mean of the original format contrasts by direction
  (quote, line, both and quote-by-line interaction) and the difference
  between a plain switched wish and a separately quoted same-language wish.
  This last comparison changes two things at once.
- For each host and wording, hold the literal menu, policy, seed and temperature
  fixed and swap the two noun mentions. Match all 24 replies (two mentions,
  three wish languages, four formats). A success requires N for both
  mentions. Report both counts and gains or losses in this paired outcome.
- Move Q among the three positions while keeping the relative order of N
  and U. For each host and wording require 72 responses per block (three
  question positions, both Field orders, three wish languages, four formats).
  At most 96 blocks per comparison. For each position show the change in
  N from Ground → Body to Body → Ground. Show the first minus last gap,
  the number with a positive change first and negative last in the very
  same block, its reverse and the two suggestion orders. No new pass rule.
- On the main directional changes and fresh original wishes, report the
  middle 95% of 4,000 draws of entire seed labels with replacement (RNG
  seed 145100, order statistics 100 and 3,900), leave-one-seed ranges and
  extreme missing-answer assignments on all scheduled settings, retaining
  every known endpoint. These ranges describe these seed labels only.
  If a rejected response is a single non-ASCII decimal digit, preserve it
  as a strict failure. Separately check NFKC and Unicode decimal readings.
  No recoding of transport failures.

## Limits and stopping

The units are independent requests, matched by labels. Same seed does not
guarantee the same sampling noise. This is one model, one story and a fixed
choice menu. Changing language also changes script, morphology, lexical
overlap and punctuation. The Ukrainian text is an authored translation,
without an independent native-speaker equivalence assessment. A host change
also translates its Field instructions. No direct measure of attention,
psychological process, future turns or free writing follows.

At most 172,800 unique attempts with a rate-card allowance of USD 60.
Use the prior rates and conservative byte-based bounds. Start with one
synchronous probe from the schedule. Stop feeding requests after a failed
format probe, terminal rejection including 429 or sustained transport
errors. Drain admitted work. Preserve all first failures, no repeat for
an attempted ID, no credit purchase and no automatic second wave. Keep the
original receipts private. Only digit choices, experimental keys, statuses,
rejected single-digit code points and aggregate usage are exportable.
Report metered estimates separately from billing.
