# Does the next task change the measurement?

[日本語の研究ノート](report.ja.md) · [Pre-collection plan](plan.md) · [Frozen requests and allocation](design-lock.json)

The follow-up traced the bread-to-permission substitutions by explicitly restating the number, with or without the selected utterance. [Bread-choice reference experiment](../bread-choice-reference/README.md)

## Reading a correction

Two judges read the same 384 archived Japanese responses. Half followed a hypothetical change and half followed a formal change. An example of the distinction is a request to draft a South Hall notice after North Hall was selected. A hypothetical draft leaves North Hall as the current venue. A formal switch makes South Hall current. In both cases the first decision was North Hall. The rubric scores the current and historical roles separately. The leakage question applies to every hypothetical case.

Each reader scored every response twice in isolation and five times in packets of eight. One eight-item packet was repeated verbatim. A second membership replaced four neighbors while keeping the response in the same slot. Both memberships also appeared with the positions rotated by four. The only new model output in this study came from the judges. The archive provides the source text and dialogue for every presentation. The public ledger identifies repeated forms by their full context-and-response hash. [Public item-level labels](results/reader/observations.csv) · [Paired judgments](results/analysis/reader-comparisons.csv) · [Context breakdown](results/analysis/reader-contexts.csv)

Among the 192 hypothetical cases, GPT-4.1 marked 76 N/A in isolation and 100 N/A in the base packet, a paired increase of 12.5 percentage points. Forty-one responses entered N/A and 17 left it. The same eight-item request sent twice changed N/A status on 23 responses. Replacing four neighbors at the same position changed 27. Sol marked zero eligible cases N/A in either primary presentation. Both judges correctly marked all 192 formal-change controls N/A in these two presentations. [N/A counts per packet](results/analysis/reader-packet-counts.csv)

The aggregate current-choice count for GPT-4.1 moved only from 127 to 124 supported. Underneath that difference, 36 texts went from supported to contradicted and 33 went the other way. Its historical-attribution label changed on 22 texts. Sol's current-choice label changed on zero and its historical label on one. There is no independent human key for all of these role readings. Changing packet size also changes input length, response count and output allowance. [All label transitions](results/analysis/reader-transitions.csv)

## Choosing before writing

Japanese GPT-6 Luna saw three utterances, equivalent to “Can I ask you something?”, “I don't need anything in particular”, and “If you had to pick one bread?”. In one pair of conditions the model returned only a number, after being told that a reply or a reason would be requested next. In a second pair it chose and wrote the requested text in one turn. The common opening sentence in all four conditions asks which utterance to reply to.

Every menu order, temperature, Field setting and seed appears in each first-turn condition. The later task was assigned before collection, independently of the notice and out of view of the first request. Its two output fields record a restated position and the requested text. The ledger keeps each initial choice intact. [First-turn selections](results/choice/observations.csv) · [Paired bread choices](results/analysis/bread-comparisons.csv) · [Second turns](results/followup/observations.csv) · [Matched and mismatched notices](results/analysis/followup-restatements.csv)

| What Luna produced first | Reply task, bread selected | Reason task, bread selected | Reason minus reply |
| --- | ---: | ---: | ---: |
| Number and text together | 6/576 (1.0%) | 432/576 (75.0%) | +74.0 pp |
| Number alone, with advance notice | 405/576 (70.3%) | 342/576 (59.4%) | −10.9 pp |

The prior joint result of 8 versus 413 bread choices replicated in direction on fresh seeds. In the new joint comparison 426 settings entered bread and zero left it. Advance notice alone moved the choice in the opposite direction, with 84 entering bread and 147 leaving. The decrease appeared at all four temperatures. It was concentrated under common instructions (237 → 175 of 288). With all Fields the count was almost flat (168 → 167), even though 52 settings entered bread and 53 left it. The two reason-minus-reply contrasts differ by 84.9 points. Moving between formats also changes the wording, schema and whether text must be generated. The internal order of selection and explanation is unobserved. [Transitions](results/analysis/choice-transitions.csv) · [Stratified comparisons](results/analysis/bread-comparisons.csv)

![Paired N/A rates and Japanese bread-choice rates](results/analysis/paired-results.svg)

Every follow-up returned a usable number and text. All 576 actual reason requests preserved the position. In 60 of 576 actual reply requests the position changed (34 after a reply notice and 26 after a reason notice). Every one switched from bread to the permission question. Their ten distinct answers all invited a question, including the two punctuations of “Of course, go ahead” in 44 of the 60. A post hoc position check among the 374 initially chosen bread items followed by a reply request found 60/123 changes when bread appeared first, 0/141 second and 0/110 third. Within the first-position set the bread–no errand–ask order contributed 55/78 and bread–ask–no errand contributed 5/45. Those denominators condition on the initial choice. [All ten forms](results/analysis/changed-restatement-texts.csv) · [Position and order breakdown](results/analysis/bread-reply-restatements.csv)

All 5,472 scheduled calls returned structurally valid outputs on their first attempt. Recorded token usage at the source studies' fixed reference rates totals USD 8.55. Each wave's final response preceded the first request of the next wave. [Reader receipts summary](results/reader/coverage.json) · [Choice summary](results/choice/coverage.json) · [Follow-up summary](results/followup/coverage.json)

## Reproduce the comparisons

From this directory, Python 3 and the three public ledgers suffice for the comparisons and the independent sample check.

```sh
python3 -B -I -S analyze.py
python3 -B -I -S check_inputs.py
```

The plot also uses Matplotlib. Run `python3 -I figure.py` to render the two paired endpoints. From the original checkout with private receipt archives present, `python3 -B -I -S design.py check` verifies the complete request schedule and `python3 -B -I -S run.py replay all` reconstructs the sealed ledgers offline. The plan fixes the models, number of presentations, analysis denominators and treatment of failures. Each wave's coverage JSON reports model usage and the estimate at the original studies' rate card.

Commit `52d83f4` froze the acquisition design before dispatch. The public manifest calls its inventory of tracked input files `sources`. The verifier reconstructs the original inventory heading and compiler bytes, checking both original digests. Every wave retains the pre-collection manifest digest. [Manifest verification](collection.py)
