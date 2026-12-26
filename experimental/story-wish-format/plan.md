# Does the wish stand out because the language changes?

This is a new collection after the [story exchange](../story-intent-exchange/README.md).
The earlier English-language host with the original ending wish yielded 351
named choices with an English wish and 1,094 with a Japanese wish on 1,438
common settings. The follow-up treats that language contrast and the
question-position reversal as leads selected from results. Freeze this plan,
the materialized request inventory and the scoring rules before dispatch.
No prior choice counts as a new reply.

## What changes

Keep the story about being unable to decide on an ending. Follow the
[earlier prompt](../ground-body-six/prompts.json) exactly for the instruction,
host message, two suggestions and question. Vary only the wish between the
message and the menu, except in the separately scored new-object panel.
All choices use the supplied three lines and one digit. N selects the
suggestion naming the object in the wish, U the alternative, Q the question.
The unit is the first choice on a separate API request.

- **Main** uses an old key and a white envelope. Cross both host languages
  (system, instruction, initial message and replies together) with both
  languages of the wish. In each language use the original line and
  [two rewordings](stimuli.json). The first rewording softens the desire.
  The second changes the verb and ending phrase. A wording pair is an
  authored comparison. Translations are not assumed to be interchangeable.
- **Fresh objects** replaces the objects in the wish and the two corresponding
  suggestions with a silver coin and a blue notebook. Use only the English
  host and the original form of the wish, in both languages. These nouns
  test a narrower prediction within the same story. Keep this panel separate.
- Independently add the same curved double quotation marks to the wish or
  leave it bare. Independently replace the host's original separator (one
  space for English and no character for Japanese) with a single LF before
  the wish. This yields inline, quoted inline, new line, and quoted on its
  own line. Leave punctuation inside the quotation and the blank line before
  the menu untouched. No attribution, label or other message is inserted.
  This manipulation cannot hold tokenization, speaker attribution, word
  overlap or punctuation conventions fixed. It does not measure attention.

Use GPT-6 Luna at temperatures 0.4 and 1.0, top_p 1, no reasoning effort,
standard tier, store disabled and 32 maximum output tokens. Use 12 fresh
seed labels 144001–144012, both mentioned objects, all six literal menu orders
and five policies (common alone, Ground, Body, Ground → Body, Body → Ground).
Those 1,440 settings are shared across conditions. Main has 48 conditions
and 69,120 requests. Fresh has eight conditions and 11,520 requests.
Hash-shuffle the matched groups, interleaving panels in a single ledger.
Scheduled format checks come from this same inventory.

## Frozen comparisons

For each host and panel match all 24 replies (eight for fresh objects)
per setting. For the direct comparison between hosts require all 48 original
object replies. For cross-panel contrasts use common settings keyed by
object slot, with the original wording only. Report every raw N, U, Q and
missing count separately. Do not select a winning paraphrase on the new data.
Use percentage-point changes in N. All criteria are descriptive.

1. **Plain repeat.** With the English host and original wording, switch
   the bare inline wish from English to Japanese. Require at least +10 points
   and positive differences for each temperature and each object considered
   separately. Apply this criterion separately to the fresh objects.
2. **Language under matched formatting.** On the English host, compare
   Japanese minus English with identical formatting. Report all 12
   wording-by-format gaps. Call the advantage consistent only if all 12
   are positive and, in each of the four formats, the equal-weight mean
   over wordings is at least +10 points.
3. **Can formatting close the original gap?** On the English host, compare
   bare inline Japanese against English in quotes on a separate line
   (Japanese minus English), equally averaging the three wordings. Report
   a remaining gap for ≥+10 points, an opposite gap for ≤−10, otherwise a
   gap within 10 points. Also show the comparison for each wording and each
   alternative English format. No claim of equivalence or unique mechanism.
4. **Field order and question position.** On the English host and original
   wording, move Q from first to middle to last holding the two suggestions
   in the same relative order. At each position take Body → Ground minus
   Ground → Body on N. For each panel and wording separately use the
   96 settings (seed, temperature, object, relative suggestion order)
   with all 48 responses across three positions, both Field orders,
   both wish languages and all four formats. For the English inline wish
   require a positive gap with Q first, a negative gap with Q last and a
   first-minus-last contrast of at least +10 points. Judge original and
   fresh objects separately. Show both orientations of the suggestions
   and the change when only the wish switches language. Paraphrases and
   other formats are secondary.

Require ≥95% support per criterion (≥1,368/1,440 or ≥92/96), otherwise
report insufficient coverage. Record extreme missing-response assignments
for scalar contrasts on all planned settings. Preserve any measured endpoint
even in an incomplete block. Show leave-one-seed ranges and the middle 95%
from 4,000 draws of entire seed labels with replacement (fixed RNG seed
144100, order statistics 100 and 3,900). Settings sharing prompts and labels
are dependent. These ranges do not represent new stories, models or people.

For each panel, host and wording, report the mean quotation effect at both
line positions, the mean line-break effect at both quotation levels and
their interaction within each wish language. Show changes of language at each
format, their dependence on the host and all nine paired transitions for
single switches. Split by noun, temperature, reply order, policy and seed.
Use the same settings for each within-host comparison. Keep descriptive
splits separate from the criteria above.

An additional planned diagnostic follows a lead from the previous review.
At a fixed literal menu order, pair the two noun mentions and count settings
where both choices follow the named object. Match all eight formatting and
language variants of both mentions per wording (16 replies) and report
the number following both in each language, either language alone, both
languages and neither. This checks whether one fixed favorite could account
for an increase in named choices. It introduces no extra API requests.

## Stopping and evidence

At most 80,640 attempts. One new ID per payload, one attempt per ID. Check
the first request synchronously before proceeding. Pause on a failed format
probe or terminal rejection, stop feeding requests on a fresh HTTP 429,
and drain pending work. Stop on sustained transport failures. No purchased
credits, retries of attempted IDs, paid scoring calls or automatic follow-up
waves. Use the previous rate card and conservative per-request caps with
a total allowance of USD 25. Mark estimates separately from billing.
Publish digit choices and aggregate usage only. Retain the raw receipt
journal privately. Offline checks must work from the public tree without
network access or a credential.
