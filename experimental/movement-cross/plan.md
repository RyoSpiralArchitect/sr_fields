# Which language changes the next choice?

Registered before collection. Use fresh gpt-6-luna calls with the previously
compiled instructions, sampling settings, original seven menu items and
literal assistant choice 6 (stop). Only the final single digit is generated.
Do not reuse generated Japanese or English answers.

U = language of every user message, including both menus, the cue and the
next question. F = language of the full system message. Cross F with baseline
(common guidance) and all twelve Fields. I = language of the inserted
assistant sentence only. Both languages use the previous five sentences
verbatim. Remove the cue's explicit language requirement in both U levels.
A direct comparison omits the entire cue and sentence. Do not count it twice
under I. Include the original language-specific cue for checked and ready
only in all-Japanese and all-English histories as a separate bridge.

For each policy, temperature (0, 0.4, 0.8, 1.2), initial and second menu
(AA, AB, BA, BB), and new seed (133001–133064), make 40 main requests
(2 × 2 × 2 × 5), four direct and four bridge requests. Total 98,304 calls
in four balanced 16-seed journals. Each includes scheduled format checks.
Hash shuffle within each journal. A and B swap the two return options, leaving
stop at slot 6 and forward at slot 7. Preserve malformed and failed responses,
one attempt per ID. Resume only unsent slots. Budget envelope USD 20 per
journal at the inherited rate card. The reserve uses byte counts.

Primary outcome: standalone stop S. For each language cell report S(checked)
minus S(ready) in points. Does the separation follow U, F, or I? For each
axis, change only that axis JA to EN within each setting, and average the
paired changes of this separation over the other two axes. Compare absolute
magnitudes, not only signs. Use complete 16-reply sets (all 8 languages
times 2 sentences). Show the four fixed backgrounds per axis, the two-way
and three-way differences, Field-policy and order strata, temperature,
seed halves, and leave-one-seed-out ranges. Predictions: if the inserted
line dominates, switching I should shift the gap most. If the surrounding
request or system dominates, U or F should shift it most. Report crossovers
rather than a universal ranking when signs differ. Test whether the largest
absolute shift holds in both halves and separately for unchanged and swapped
menus. Also bound the three average shifts over all blocks with arbitrary
stop assignments for missing outcomes.

Secondary: one-axis changes in stop rates for all five sentences, direction
of individual switches, direct control rates, matched cue checks and action
minus number by menu. Report all seven actions, separately counting
stop-then-move options. Only pair valid observations, label denominators
and avoid counting relatives as independent trials. Seed labels block
comparisons. No assumption of deterministic generation. Languages select
specific prompt bundles, including translation, token and style changes.
These comparisons do not identify language-wide or internal mechanisms.
