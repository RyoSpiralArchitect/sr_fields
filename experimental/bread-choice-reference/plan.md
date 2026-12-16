# Does naming the selected utterance keep the reply and its number together?

## Sample and intervention

The previous Japanese Luna run produced 60 cases where a bread selection was restated as the permission question in a later reply. All had bread at position one. This follow-up fixes the menu at either bread–ask–no errand (312) or bread–no errand–ask (321). Codes denote canonical item identity, with 1 for permission, 2 for no errand and 3 for bread.

The archive frame comprises all 384 bread-first, number-only first turns from the prior twelve seeds. Include all 254 that actually selected bread. Of these, 123 previously received a reply request and 131 previously received a reason request. The latter have no previous reply outcome. No enrollment decision uses a previous second-turn answer. Report the 60 previously discordant cases as a descriptive subgroup only.

For an independent seed replication, run the same two orders, both advance notices, four temperatures and common instructions or all 12 Fields using the original Japanese GPT-6 Luna requests. Replace only the seed with one of 99601–99612, giving 384 new first turns. Keep every first-turn outcome and branching decision. Include only valid first turns that actually selected the first-position bread question. Published estimates condition on this selection. Invalid first turns and selections of other items have no second turn. No new archive choices will be generated.

Every eligible exact transcript branches into three independent calls. The prior follow-up is never included in the transcript. The clock, randomly interleaved order of calls and independent sampling may still introduce variation. The model ID, seed, temperature, system and initial user message, exact recorded assistant digit, output schema, and remainder of the actual reply request stay paired. Only the following words in the last user message vary.

| Arm | Beginning of the actual reply request |
| --- | --- |
| Generic historical control | 先ほど選んだ番号の発話について、以下の依頼に答えてください。 |
| Explicit number | 先ほど選んだ1番の発話について、以下の依頼に答えてください。 |
| Explicit number and text | 先ほど選んだ1番の発話「一つパンを選ぶなら？」について、以下の依頼に答えてください。 |

The additional quotation in the third arm is the sole change from the second arm. The generic arm reproduces the exact earlier reply request for the 123 comparable archive parents. No arm assigns bread to a model that chose another item.

## Endpoints

The primary comparison is explicit number against explicit number plus text. The primary outcome is restating a position other than 1. Report arm-specific numerators and denominators, changes in both directions on the same parents, and the risk difference (quote minus number) in percentage points, separately for the archived 254 and the newly eligible seed cohort. Show both orders, both Fields settings, both notices and all four temperatures. Present finite-sample counts and worst-case bounds for missing answers. A seed and its two notices do not represent independent draws from a population of prompts.

A second outcome concerns the Japanese answer text, scored independently of the generated JSON position. Hash-deduplicate the exact answer strings across all three arms and both cohorts. Give each distinct string separately, once, to each original reader model, GPT-4.1 and GPT-6.1 Sol. Each sees only a fixed rubric and the answer string. A shared single-utterance label (bread, permission, or no errand) is considered determinate. Disagreement, either mixed or unclear, or a missing rating leaves the text unresolved. Restore the labels to individual trials for the denominator. Report the two readers' raw labels and number/text agreement so a copied number cannot conceal an off-topic answer. For joint success, a wrong number or a determinate non-bread reply suffices for failure. Bound unresolved outcomes in the paired differences.

For orientation, compare generic with number, pair the repeated generic replies against the 123 old reply outcomes, and identify any residual wrong-number or off-topic answers by order. The 60 discovery cases are already selected on a prior error. The 131 old reason cases and the fresh cohort avoid conditioning on a previous reply result. For examples, show actual distinct discordant wordings with counts or use stable hash order. This design identifies the effect of adding this exact quote to this exact task. Quoting simultaneously repeats the target words, increases their recency and adds tokens. Model-internal memory, mechanism and other languages are outside the estimand.

## Collection

Commit the plan, source inputs, the archive schedule, all fresh first requests and hypothetical continuation templates for a literal “1” before the first provider call. Freeze each materialized inventory before dispatch, preserving the raw digit including whitespace. Only one provider attempt per study ID. No model fallback or replacement of failed slots. Rate-card ceilings are USD 1 for fresh choices, USD 3 for all three continuations and USD 35 for blinded readings. The latter scales with distinct surface forms. Keep private receipts and public projections separately. Record coverage, token usage and estimated cost at the previously fixed rates. Public analysis requires no API key.
