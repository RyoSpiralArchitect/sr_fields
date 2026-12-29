# Additional paired readings

The inventory and decisions in [the plan](plan.md) remain unchanged. After
starting collection and testing the scorer on synthetic data, we added these
diagnostics. Only transport progress was inspected before specifying them.
There are no new requests or pass criteria.

## Which English choices changed?

For a given host, cue language and format, compare the original wording
with each of its two alternatives and compare the alternatives directly.
Record all nine paired N/U/Q transitions. A small net change could combine
many moves in opposite directions.

## Do marked English lines move the same settings?

At each host and wording compare English and Japanese wishes on the same
menu, seed, temperature, policy and object. Focus on the subset choosing N
with the plain Japanese wish and Q or U with the plain English wish.
Count which of these settings also choose N if the English wish alone
gets quotation marks, a line break or both. Count each of the eight
possible patterns across those three formats. Choosing N in *any* of three
attempts gives more opportunities than a single attempt. Do not treat
it as a fixed prompt one could deploy. The subset is selected by its two
outcomes and should not be used to attribute causation.

Also count how many complete settings always choose N in one wish language
and never choose it in the other, across the four formats at fixed wording.
Report the reverse pattern on the same denominator. These are sample
patterns, not deterministic response types.

## What if we switch in the other direction?

Added during collection, before reading any choices. Compute two summaries
of the host comparison using all 48 original-object replies per setting.
Let A be the gain from switching the wish to Japanese in an English host
and B the gain from switching it to English in a Japanese host.

- The mixed minus same-language difference is (A + B) / 2.
- The Japanese minus English wish difference, averaging the two hosts,
  is (A − B) / 2.

Report both directions alongside these summaries. Compute each by wording
and format, then with equal weight across the three wording pairs. Also
compare quotation on a new line with unmarked inline presentation. Use the
same seed draws and missing-data bounds as in the main analysis. A positive
average can be driven entirely by one direction. Neither contrast isolates
an attention process or the effect of translation alone.

## Did both switches work in the same settings?

**Added after reading results.** Both directional averages rose in each
of the twelve wording and format combinations. This prompted a question
about individual settings. With all 48 replies matched, count the four
choices for each wording and format as a binary pattern of N versus any
other valid reply. Report all sixteen patterns, including the number
where both switched wishes alone led to N and its reverse. No new gate.

## What survives a closer look at individual records?

**Added after collection and review.** Count gains and losses from changing
Field order in each of the same complete blocks, with Q first and Q last.
Count the nine joint outcomes. Also separate the six relative menu orders
by which suggestion comes first, before counting the combinations with
gains in both directions. These splits were prompted by the review.

After inspecting the missing replies, compare the frozen digit check with
two alternative readings of a single decimal character. Normalize width
with NFKC, then separately use Unicode decimal values. Preserve all original
failures in the primary ledger. Neither reading assigns a choice to a
disconnected request. The additional table is a sensitivity check only.
