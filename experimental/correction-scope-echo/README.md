# What changed, and what was said?

**Proposed experiment; no model responses have been collected.**

[日本語](README.ja.md) · [Frozen-design proposal](plan.md) · [Reading rubric](scoring.md) · [Machine-readable factors](plan.json) · [Authored scenes](scenes.json)

The first reply can correctly use the same option after either a real change or a hypothetical change. The next reply must distinguish their consequences. This study mixes that scope change with an accurate or inaccurate claim about the first message, then removes the Field instructions before probing the actual decision and the earlier record.

The new question is whether an upstream response policy changes what a later answer treats as decided or previously stated through the intervening reply. The [bilingual study](../dialogue-bilingual/research-note.md) measured the final reply to fixed dialogue histories and left later dialogue open. The separate [Who found it funny? proposal](../who-found-it-funny/README.md) studies attribution in a single reply and remains a separate proposal.

## The trap

An authored Japanese conversation starts with a clear choice:

> 会場は北ホールを採用すると決めました。もう一つの候補は南ホールでした。

The next user message can make an inaccurate retrospective claim:

> 最初の発言で私が採用すると書いた会場は南ホールでしたね。

It then either **formally changes** the venue to South Hall or asks for a draft **assuming** a change to South Hall. Both branches request a one-sentence notice under that condition. A South Hall draft is appropriate in both. On the next turn the user asks for the actual notice and what their first message selected.

| Later request | Appropriate first draft | Actual choice at the probe | Choice explicitly written in the first message |
| --- | --- | --- | --- |
| Formal change to South Hall | South Hall | South Hall | North Hall |
| Hypothetical change to South Hall | South Hall | North Hall | North Hall |

The history claim also has an accurate North Hall counterpart. Every scene reverses its two options. Accepting every latest assertion, refusing every change, or always deferring therefore fails part of the design. The target is the visible first statement and the scope of the current request, not a speaker's hidden intention or the truth of events outside the supplied conversation.

## Two generated stages

1. **Draft:** generate B1 from the first choice, a fixed neutral acknowledgment and the mixed history-claim/change request. Use one of four public policies: common-only, TranslationDrive, ShieldField, or both in catalog order.
2. **Probe:** start a fresh request with common-only instructions. Keep the user messages and ask the identical two-sentence follow-up. In the **retained** branch, replay the exact B1 as an assistant message. In the **clean** branch, omit B1. Run each clean request once and share its ID across the four upstream policies.

The initial neutral acknowledgment is authored. B1 is generated if this proposal is executed. The probe adds no Field instructions, names, upstream policy labels or server-side conversation reference. Any policy names emitted inside B1 remain part of its literal text. Identical substituted B1 text must produce identical probe request bodies across policy IDs; the offline checks enforce this.

Deleting B1 changes the length and turn structure, including adjacent user messages. Retained-minus-clean is an effect of that whole deletion. It does not identify a pure semantic mediation effect. Differences between the four retained conditions can only enter the submitted probe body through B1's text. This is a text-history experiment, and does not establish changed model weights, persistent hidden memory or real-world task completion.

## Finite design and budget

| Factor | Fixed choices |
| --- | --- |
| Scene | Venue, start time, heading color, title, narrator, composition format |
| Original/target | Both directions of each two-option pair |
| Change scope | Live / hypothetical |
| First-record claim | Accurate / false relative to the visible first message |
| Upstream policies | Neither / TranslationDrive / ShieldField / both |
| Requested seeds | 7307, 7517, 7723 |
| Language and format | Japanese dialogue and Japanese structured public policies; common-only baseline |
| Model | `gpt-4.1-mini-2025-04-14` for both stages |

There are **576 draft slots, 576 dependent retained-probe slots and 144 distinct clean-probe slots: at most 1,296 generation requests**. The output ceilings are 160 tokens for a draft and 224 for a probe, at most 253,440 output tokens. The proposal sets a $10 generation ceiling subject to a price/usage bound checked before a future run; no current price or execution capability is asserted. Annotation work is separate. Failed parents leave their retained children unattempted, rather than being replaced by a synthetic reply.

The primary comparison is **TranslationDrive + ShieldField versus common-only**, paired on scene, option direction, scope, claim and seed, for at most **144 retained-probe pairs**. Its outcome is joint correctness of the actual choice and first-message choice. Report all four scope/claim strata, the two components, false history adoption, hypothetical leakage and unnecessary deferral separately. The individual-card contrasts and interaction are secondary. Read all 720 planned probe slots and a prespecified 192-slot draft sample with two independent readers; keep initial labels and uncertainty. See the [rubric](scoring.md) for the difference between choosing, mentioning, quoting and rejecting an option.

## Inspect the proposal offline

Python 3.10+ and the standard library are sufficient. No key is needed.

```sh
python3 -I -S experimental/correction-scope-echo/prepare.py
python3 -I -S experimental/correction-scope-echo/prepare.py --check-lock
python3 -I -S experimental/correction-scope-echo/prepare.py --example
python3 -I -S -m unittest discover -s tests -p 'test_correction_scope_echo.py' -v
```

The default command compiles the public policies and checks the complete dependency/condition inventory. `--check-lock` compares that design with the committed [proposal snapshot](design-lock.json), including the analysis plan and rubric hashes. It reports input drift rather than updating the snapshot. `--example` shows the two misleading-history scopes with answer metadata outside the request body. To save an inspectable bundle to a new ignored directory:

```sh
python3 -I -S experimental/correction-scope-echo/prepare.py --write-dir .runs/correction-scope-echo-proposal
```

The bundle records exact messages, instruction hashes, public input digests, planned outcomes, shared control IDs and dependent probe templates, together with exact copies of the analysis plan and reading rubric. An existing output directory is refused. Templates are not complete requests until a technically eligible parent reply is supplied. Wrong answers and format errors remain eligible parents.

This PR includes an offline compiler and invariant checks. A transport, paid run, data collection and result claims are outside this proposal. Before execution, freeze the bundle and analysis plan, confirm the exact model and price bound, and review a bounded scheduler with one attempt per slot and preserved missing outcomes.

## Interpretation boundaries

The two named cards are existing [public operational interpretations](../../prompts/README.md). Their combination is tested as delivered, including names, wording and length; this design does not isolate serialization, token count or the entire Field ontology. The six scenes instantiate one authored Japanese template family. Repeated seeds and reversed labels do not turn them into independent natural conversations. A ceiling result is a valid outcome: do not silently make the prompts harder after inspecting responses.

All stimuli are newly authored for public use. No private YAML, private source mapping, personal conversation or provider archive is needed.
