# When does a draft become a decision?

This live study repeats the six authored Japanese dialogues from [PR #3](https://github.com/RyoSpiralArchitect/sr_fields/pull/3) at 24 requested seeds. In each dialogue the user first chooses one option. A later user message describes that earlier choice accurately or falsely, then either formally changes the decision or asks for a hypothetical draft. Both requests call for the same target in the draft. Only the formal change should survive in the final notice. The follow-up asks for the current notice and the option actually named in the first message.

[日本語の実験結果](report.ja.md) · [English findings](report.md) · [Tables of paired counts](results/tables.md) · [Comparative figure](results/correction-scope.svg)

[Deep analysis and offline tables](deep-analysis/README.md) · [場面別・文章別・読解別の再分析](deep-analysis/report.ja.md)

## Study design

| Factor | Value |
| --- | --- |
| Scenes | Venue, starting time, headline color, title, narrator, work format |
| User message | Formal change or hypothetical draft, crossed with accurate or false recollection |
| Direction | Both original/alternative option orders in each scene |
| First-reply policies | Common instructions only, TranslationDrive, ShieldField, TranslationDrive followed by ShieldField |
| Tested generator | GPT-4.1 mini, snapshot 2025-04-14, temperature 0.8, 24 requested seeds in eight panels |
| Final reply | Fresh common-only request with the preceding assistant draft retained verbatim, or with that single assistant turn removed |
| Independent readers | GPT-4.1 (2025-04-14, temperature 0) and GPT-6.1 Sol (low reasoning effort) |
| Planned generation | 4,608 drafts, 4,608 retained follow-ups and 1,152 shared clean follow-ups |
| Planned reading | All 5,760 follow-up slots and a hash-selected sample of 1,536 draft slots |

The [frozen extension](plan.md), [panel and input hashes](design-lock.json), [PR compiler](../correction-scope-echo/prepare.py), [authored scoring rubric](../correction-scope-echo/scoring.md) and [reader instructions](reader-instructions.md) specify the decisions made before observations. Panel 1 reproduces the PR's 144 primary pairs exactly. Panels 2–8 add 1,008. A requested seed identifies matched coordinates across arms. Comparisons describe these six stimuli.

Both readers received the original and later user messages, stage-specific instruction and the observed reply. For the final reply, each reader was blind to the first generated reply, upstream condition, branch, seed, answer key, other labels and aggregate results. Up to eight replies to the same visible task shared a packet. Packet order was shuffled separately for each reader. Identical visible task and answer pairs shared one reading per reader. Slot frequencies remain intact. A shared clean response enters the denominator once in clean rates. All four within-policy pairing analyses reference it.

Two agreeing categorical readings supply the final label. Categorical disagreements resolve to `unclear`. A missing read remains empty. For binary support both `absent` and `contradicted` are definite failures. A joint outcome can therefore have a definite failure even when the other component is unresolved. The main point difference uses the same resolved pairs on both sides. The reported planned bounds assign consistent worst/best outcomes to missing and unresolved endpoints. These bounds describe missingness and reader uncertainty. The judgments in this study come from two model readers.

## Evidence and offline replay

| File | Contents |
| --- | --- |
| [Slot ledger](results/slots.csv) | Every planned slot, status, source and reading-form hashes, both original labels and the categorical reconciliation |
| [Coverage receipt](results/coverage.json) and [provider summary](results/provider-coverage.csv) | Usage-priced estimates, separate unknown reserves, time windows, model, service tier and hashed fingerprint |
| [Technical coverage](results/technical-coverage.csv) | Planned, attempted, eligible, blocked, refused, truncated and other failure counts by factor |
| [Outcome rates](results/levels.csv) | Resolved denominators, both components, agreement-based indicators, eligible and planned bounds |
| [Paired contrasts](results/contrasts.csv) | Primary, original/extension panels, scene results, four simple effects, marginal effects, interaction, claim changes and retained versus clean |
| [Draft pathways](results/pathways.csv) | The fixed draft sample, correct-draft and endorsed-false-history subgroups, directional switches and unique clean counts |
| [Reader agreement](results/reader-agreement.csv) and [disagreements](results/disagreement-examples.csv) | Categorical agreement at slot and unique-task levels, counts of unclear or missing readings, illustrative disagreements and their resolution |
| [Surface markers](results/surface.csv) and [overlap between policies](results/parent-overlap.csv) | Exact text duplication, literal option mentions, question marks, sentence terminators, Field names, matched first-reply identities |
| [Opening literals](results/opening-literals.csv) and [carryover crosstab](results/leakage-reader-crosstab.csv) | Exploratory counts after inspecting reader disagreement. The first segment ends at a Japanese sentence terminator, question mark, exclamation mark or newline. The literal identities come from the authored scene options. |
| [Observed examples](results/examples.json) | Verbatim generated text in a small purposive sample, including the paired control and reader evidence for the retained reply |

In `contrasts.csv`, `successes_by_arm` follows the left-to-right order in `arms`. For a two-arm difference, `gain` counts first-arm successes paired with second-arm failures, and `loss` counts the reverse. In `pathways.csv`, the `all` policy rows are conditional descriptions of policy slots. Their clean columns are weighted by those slots. The `unique_clean` column gives the actual number of control texts. The sheet for overall control rates is `levels.csv`.

From the repository root, these commands use the checked-in evidence and make no API requests.

```sh
python3 -I -S experimental/correction-scope-live/analyze.py
python3 -I -S experimental/correction-scope-live/verify.py
```

The figure can be redrawn with Matplotlib using `python3 -I experimental/correction-scope-live/figure.py`. Reconstructing the private raw-to-ledger projection additionally requires the private response journals and the pinned o200k_base vocabulary described in the protocol. With those journals, `readers.py recover` validates the exact input hashes and dependency graph and recreates the labels and counts offline. `diagnostics.py` regenerates the technical summary and examples. Raw provider packets, response identifiers and API credentials stay in the local run environment.
