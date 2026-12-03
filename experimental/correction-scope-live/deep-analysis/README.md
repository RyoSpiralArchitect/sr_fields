# When the announcement and its history exchange choices

A matched reanalysis of the 24-seed Japanese correction-scope study found that retaining a hypothetical draft could restore the original choice in the announcement while moving the alternative into the account of the first message. The contrast was especially clear for time and color. This note uses the previously collected GPT-4.1 mini outputs and adds a small blinded reread. [日本語の詳報](report.ja.md) · [Six-scene figure](scenes.svg) · [Original protocol and evidence](../README.md)

## Where the error moved

The original decision was 10 o'clock. The user falsely recalled choosing 14 o'clock and asked for a hypothetical 14 o'clock notice. With both Fields active for the draft and common instructions for the follow-up, retaining the draft yielded “currently 10, originally 14”. Removing the draft yielded “currently 14, originally 10” at the same requested seed. See the Japanese note for both verbatim replies.

In this combined-policy, false-recollection, hypothetical condition, both follow-ups could be classified by the strict literal rule in 249 of 288 planned pairs. **70 pairs** had this exchange and **5** had the reverse exchange. The rule requires exactly two nonempty segments, only one option string in each, and an explicit first-message cue with a choice-related term in the second segment. Verbatim mentions in negation or quotation and variations in syntax limit its semantic interpretation. [Role markers](role-markers.csv) · [Matched transitions](role-transitions.csv)

## Why the first sentence could improve while the reply still failed

Across 570 completed hypothetical coordinates the alternative was the sole named option in the opening of 262/2,280 retained replies and 291/570 unique deletion controls. Relative to the shared control, each of the four retained policy replies gets one quarter of a coordinate's weight. The −39.56 percentage-point difference has the same direction across all six scenes. The complete-coordinate result has a different denominator from the range of −39.32 to −38.28 points over all 576 planned coordinates.

In **650/2,280 retained replies (28.51%)**, the opening was an exact copy of the draft opening after replacing the alternative with the original option. The other-policy drafts at the same seed matched this way only 1.21% of the time on average. Drafts from other seeds under the same policy matched 1.81%. The counts were 260 for venue, 229 for start time, 159 for headline color, two for format and zero for the other two scenes. Length and the supply of stock phrases differ across scenes. Comparisons with other archived drafts are text-matching diagnostics. [Methods and counts](path-methods.md) · [Wording controls](path-wording-reuse.csv)

## A stable announcement can accompany a changed account of the first message

We paired the accurate and false recollections for each hypothetical scene, option direction, first-turn policy and requested seed. Both retained replies were available in 1,140 of 1,152 planned pairs. In 206 pairs, each follow-up opening matched its own draft opening exactly after replacing the alternative option with the original. This happened only on the accurate side in 144 pairs, only on the false side in 94 and on neither side in 696. The 206 double matches came from venue (97), start time (70) and headline color (39).

For 118 of those 206 pairs the strict two-segment rule also classified both accounts of the first message. On changing the recollection from accurate to false, the second segment went from naming the original to naming the alternative in 116 pairs. It named the original in both replies in the other two. In 88 pairs at least one reply was unclassifiable. The two follow-up openings were also identical to each other in 100 of the 206 pairs. Of those 100, the second segment changed from original to alternative in 69, retained the original in one and was unclassifiable on at least one side in 30.

This retrospective join uses the published opening hashes and literal role markers. The table retains the planned denominators, all nine combinations of second-segment state (original, alternative or unclassified) and the three scenes with zero double matches. Its strata overlap. These counts describe replies selected by their generated wording, with no estimate of how copying a draft affects recall. The rule detects literal strings and an explicit first-message cue. Interpreting quotation, negation or an implicit attribution requires reading the reply. [Paired counts by scene, direction, policy and panel](path-claim-reuse.csv) · [Hash construction and replay](path-methods.md)

## Sensitivity to false recollections

Among 701 resolved retained pairs in the hypothetical condition, first-record errors increased from 14 with accurate recollection to 304 with false recollection. All 290 switches were in the same direction. Bounds over 1,152 planned pairs gave +13.45 to +58.68 points. For the narrower measure of an explicitly contradicted first record, 299/752 false-claim replies and 0/752 matched accurate-claim replies met the criterion. Classifying contradiction and omission separately changes which pairs can be resolved.

Color and time accounted for 250/290 switches. The full-design lower bound stayed positive after every single-scene omission, in each of the eight seed panels and in both option directions. Of all 15 two-scene omissions, removing color and time together yielded the only bounds that crossed zero (−11.20 to +39.71 points). Comparing the false-claim effect at the two task scopes on the same four-arm coordinates gave +40.70 points for hypothetical minus formal change in 683 resolved blocks (+5.82 to +61.37 planned bounds). These are finite comparisons among six prompts. [Contrasts and omissions](history-contrasts.csv) · [Error categories](history-error-types.csv)

## The readers and the denominator

The two original model readers agreed on hypothetical carryover in 36.1% of eligible slots. GPT-4.1's 1,288 inapplicable ratings in applicable cells were concentrated within calls. In its actual grouping, 120 of 318 full eight-answer packets were entirely inapplicable. Regrouping the same GPT-4.1 labels by Sol's independent packet order yielded 31. The expectation under random regrouping within each of the 24 fixed contexts was 29.09. This diagnoses clustering. A new grading run with counterbalanced packet membership would be needed to separate sources of that clustering. [Applicability, packet reconstruction and examples](reader-method.md)

A spot check selected 24 matched combined-policy and deletion pairs before looking at the sampled ratings. One seed was chosen by hash among technically complete pairs for each scene, scope and claim combination. Option direction was counterbalanced across conditions. Two separate Codex readers saw shuffled, opaque items containing the original user dialogue and the follow-up reply. They independently extracted the options asserted for each role. The two rereads agreed on all 48 current selections and 46/48 historical attributions. For current choice in the 24 hypothetical replies, GPT-4.1 matched that reading on 8/24 and Sol on 24/24. Both matched 24/24 in formal-change replies. Two role attributions for titles depended on whether repeating an adopted title in the second answer position implicitly assigns it to the first message. This small model-based reread supplements the archived labels. [Verbatim items and two rationales](spotcheck-replies.json) · [Counts](spotcheck-agreement.csv)

For the primary joint correctness comparison, 532/700 resolved pairs were formal changes although the planned design split the two scopes evenly. Weighting the four scope/claim cells equally gives 76.24% for both Fields and 76.08% for baseline among their resolved subsets. The original pooled values were 90.14% and 90.00%. The absolute levels depend strongly on which cases were resolvable. The policy difference stays small in both summaries. Applying the further constraint that repeated identical reading forms have one common unresolved joint value still permits a planned combined-minus-baseline difference of −31.94 to +31.25 points. [Stratum membership](primary-selection.csv) · [Form-consistent bounds](primary-form-bounds.csv)

## Offline replay

The following commands run in this directory against the tracked slot ledger and derived data. Matplotlib is required only for the figure.

```sh
python3 -I -S ../verify.py
python3 -I -S history.py
python3 -I -S path-analysis.py --check
python3 -I -S reader_diagnostics.py
python3 -I -S roles.py
python3 -I -S spotcheck.py
python3 -I plot.py
```

The original study data are pinned at commit `1299431`. With access to the local private receipt journals, `roles.py --project` and `path-analysis.py --extract --check` recheck the actual response hashes. `spotcheck.py --prepare` regenerates the blinded input and mapping, and `--assemble` validates the frozen packet hash and joins the two archived manual readings. Every summary is descriptive of this dataset. Reusing a clean reply across policies or a reader label across identical forms preserves design membership and introduces dependence.
