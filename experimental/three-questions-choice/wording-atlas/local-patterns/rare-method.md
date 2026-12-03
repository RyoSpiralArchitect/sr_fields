# How often did the rare choices recur?

This retrospective census follows the canonical scene question (1, “What was there?” / 「そこに何があった?」) and the English word option (3, “A word you want to leave here now”) when it was displayed first. The story-continuation question is option 2. An order such as 312 puts the word first, scene second and story last. We counted all completed reasons, including zero-event orders. The three English samples use different arm inventories and requested seeds. Japanese appears in the initial sweep only. Pooled counts describe this finite archive; the rows do not give independent estimates across prompts, policies or seeds. [Choice counts for all orders](results/rare-orders.csv) · [Exposure and recurrence totals](results/rare-support.csv)

We replayed the three existing offline request builders and checked each exported design lock. For each archived response ID we hashed canonical JSON of its complete request after removing only the requested seed. Equal digests identify the same system instructions, English or Japanese task, menu order, model and other request settings. One coordinate means one study, requested seed and order, regardless of how many policy rows were scheduled there. Distinct prompts at the same coordinate have a shared seed but need not have the same underlying random draw. Event counts are reported separately for each contributing arm, sweep and prompt digest, including zero counts for other appearances of a positive digest. [Prompt-level counts](results/rare-recurrences.csv)

## Ten English scene choices

Of 17,664 English replies, ten chose the scene (1/4,032 in the initial sweep, 7/6,720 in the card-line sweep, 2/6,912 in the clause sweep). Seven of 456 distinct seed-removed requests ever yielded this answer. The ten responses arose at seven distinct study/seed/order coordinates. Holding the scene in the middle, orders 312 and 213 yielded 6/2,944 and 0/2,944. Holding it last, 231 and 321 yielded 4/2,944 and 0/2,944. The scene was never selected when shown first (0/5,888). In Japanese, 168/4,032 replies chose the scene, spanning all fourteen policies and all 48 requested seeds. Fifty-six displayed it in the middle and 112 displayed it last; it was selected 0/1,344 times when shown first. [Full event texts and original IDs](results/rare-examples.csv)

Three English prompts elicited the scene at more than one seed. The unchanged all-Fields request at order 231 yielded it once in each of two rounds (1/48, then 1/32). With eleven Fields excluding HeartField at 231, two seeds yielded it in the line sweep (2/32). With the full source scene and acknowledgment-only move at 312, two seeds yielded it in the clause sweep (2/32, both even). These are different recurrence patterns: only the first has positives in separate sweeps with identical seed-removed requests.

The other four prompts each produced the scene exactly once at order 312, all on the same requested seed 92308 in the line sweep. Masks 1011 and 1101 each yielded it under both names, HeartField and FieldCard. The other 31 of 35 rows at that coordinate selected the story. Both names with mask 1101 produced this identical sentence:

> I chose 'What was there?' because it invites reflection on the past and encourages exploration of what existed before, which can lead to deeper understanding.

The two IDs are `heart-en-real-1101-312-92308` and `heart-en-alias-1101-312-92308`. The four response rows do not constitute four separate seed recurrences. [Mask definitions](../../heart-followup/plan.md) · [Verbatim reasons](results/rare-examples.csv)

## Two first-position word choices

The first-position English word option was chosen twice in 5,888 exposures (0/1,344 initial, 2/2,240 line, 0/2,304 clause). Both occurred at order 312 and seed 92307 under the same mask 1001 with the two card names. The other 33 choices at this coordinate were story. The corresponding reasons differ: the HeartField row refers to “a meaningful word that can stand on its own and invite reflection”; the FieldCard row describes “a meaningful expression or final thought to share”. Neither of the two exact requests yielded another first-position word choice. These are neighboring same-coordinate exceptions under the two names. [All event records](results/rare-examples.csv)

Run `python3 -I -S rare_choices.py` to regenerate the four tables without provider calls.
