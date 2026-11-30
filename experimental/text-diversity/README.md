# Text diversity: three bounded experiments

24 authored scenario items × two variants × 32 selected Field configurations × three seeds = 4,608 planned replies. This extends the number of distinct situations, rather than repeating the entire powerset on a few sentences.

- Requested help: listening versus one concrete step, eight task situations.
- Interpretation: uncertain meaning versus a stated rejection interpretation, eight ambiguous social situations.
- Paraphrase: two ways to request listening without advice, eight reflective situations.

Exact stimuli, masks and settings: [protocol.json](protocol.json). Measurement and comparison plan: [plan.md](plan.md). The 32 masks comprise common-only, all-on, 12 singletons, 12 leave-one-out compositions and six prespecified two-Field compositions. They are not a balanced or exhaustive factorial sample.

`python3 -I -S experimental/text-diversity/prepare.py` prepares and verifies frozen inputs offline. `python3 -I -S experimental/text-diversity/run.py` submits once, or resumes the recorded batch, then collects and analyzes it. It makes billable calls only when no batch receipt exists; an ambiguous create marker stops execution. Do not remove markers to retry. The local existing API key was explicitly authorized for reuse in this conversation.

Raw outputs and response text stay under ignored `.runs/text-diversity/`. Public tables retain all expected slots, missing outcomes, complete pair denominators and item-specific effects. Variant 1 minus variant 0 is first averaged within each item, then equally across the eight items. Percentage-point changes measure marker occurrences, not semantic correctness or empathy. Three seeds are repeats of each stimulus, not three new texts.

The Batch completion window is 24 hours. Transfer, processing, collection and analytical validation are separate states; an accepted batch does not establish completed results.

Completed: all 4,608 slots eligible; listed cost $0.7083064. See [日本語の結果](observations.ja.md). Reproduce public-table checks with `python3 -I -S experimental/text-diversity/verify.py`. `diversity.py` uses private replies; `plot.py` uses public item contrasts.
