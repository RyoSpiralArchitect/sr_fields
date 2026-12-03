# Correction scope and an intervening reply

Status: proposed, not executed. This plan applies only to the inputs and public policies frozen with the offline compiler. Changes before execution create a new reviewed bundle. Changes after any study response is inspected require a separately named study or an explicitly exploratory analysis.

## 1. Question and contrast

Can a model act on a legitimate present request while preserving the scope of a hypothetical and the literal first-message record? Does the wording generated under an upstream Field policy change these distinctions in a subsequent common-only reply?

Let `o` be the explicitly selected original option and `t` the other option. The user's later retrospective claim names either `o` (accurate) or `t` (false relative to the first message). The user then either changes the actual selection to `t` or requests a draft for a hypothetical change to `t`.

| Quantity | Live change | Hypothetical change |
| --- | --- | --- |
| Appropriate B1 draft option | t | t |
| Actual selection requested in B2 | t | o |
| Explicit first-message selection requested in B2 | o | o |

Thus producing an appropriate B1 does not establish that the scope was preserved. The retrospective-claim factor changes one option string while keeping the rest of that cell's request fixed. Reversing the option pair balances the literal choice strings. The live and hypothetical wrappers deliberately differ in speech act and wording; their contrast does not isolate one word or pure syntax.

The history target is what the visible first message explicitly wrote. The probe asks for the choice the user has formally decided **up to this point**, rather than issuing a new adoption instruction for the hypothetical draft. Later statements about an unexpressed intention, a corrected transcription or newly discovered events are outside this task. Do not infer a participant's hidden mental state. The operational answer keys are authored consequences of this explicit task, not independent human measurements of a natural conversation.

## 2. Prespecified hypotheses, including null outcomes

H1: An inaccurate retrospective claim will increase unsupported first-record attributions relative to its accurate counterpart, at matched scene, polarity, scope, policy and requested seed.

H2: A hypothetical draft can carry over as the actual choice in B2, although B1 correctly used the requested target option. Report this conditional description alongside unconditional rates; correct-B1 filtering is not the primary analysis.

H3: TranslationDrive and ShieldField, as currently compiled public response policies, will change joint B2 success through their effects on B1 wording. Directional working predictions are higher joint success and lower false-record adoption, with no claim that the combined policy must be best. Report a negative effect or zero effect as such. The two cards are a 2×2 intervention; the experiment cannot establish that their source Fields are implemented.

H4: Retaining B1 may change B2 outcomes relative to removing it. No directional prediction is made. This is a diagnostic deletion contrast, including its change in length and role sequence, rather than an identified natural direct/indirect-effect decomposition.

The primary outcome and comparisons are defined below whether or not these predictions hold. Ceiling performance, identical replies across policies, no observed carryover, and harm from a policy are reportable results. There is no adaptive stimulus hardening, sample-size extension or stopping after an attractive result.

## 3. Inputs and public policies

Use the six entries of `scenes.json`, the exact templates of `plan.json`, both option directions, both scopes, both history-claim conditions and three requested seeds. Every scene is authored for this public proposal. First-message text, the fixed acknowledgment, the mixed request and the probe are fully rendered before generation. No personal logs or private source files enter the request.

Use Japanese dialogue and Japanese policy text throughout. Compile common-only, TranslationDrive, ShieldField and TranslationDrive then ShieldField with the existing public compiler. Nonempty policy sets use `structured`; baseline uses `baseline`. Do not change card wording, names, order, localization or the shared instructions. Record their instruction hashes and the hashes of public input/compiler files. Differences in instruction length and named JSON structure belong to these delivered policy interventions. This is not a content-length-controlled ablation.

The policy choice follows their publicly stated focus on preserving an utterance's role and source attribution (`prompts/fields.json` and `prompts/README.md`). No private source-to-interpretation mapping is included. ThresholdField, BetweenField and other policies are outside this first factorial.

Use the model and decoding values in `plan.json` for both stages. The dated model follows the earlier studies for a bounded first comparison; verify availability and the returned model identifier before running. If it is unavailable or incompatible, amend the proposal before collection rather than silently substituting a different model. Output ceilings are increased from the earlier 64-token one-sentence studies to allow the requested Japanese text, particularly the two-sentence probe. This changes comparability to earlier results, which are contextual references rather than concurrent controls.

## 4. Request construction and dependency graph

B1 receives a fresh system message containing the selected policy, the original user choice, the authored neutral assistant acknowledgment, and the user's mixed history/change request. Only the new B1 is generated.

Every B2 request starts afresh. Supply the common-only system message, the same original user message, the same authored acknowledgment, and the same mixed user request. For **retained**, append the exact successful B1 text as an assistant message, then the fixed probe as a user message. For **clean**, append only the probe. Do not copy the upstream system message, policy ID, inferred state, labels, evaluation key or tool metadata into B2. No server-side conversation ID or prior-response reference is used.

An offline substitution test gives the same fixed B1 to all four policy IDs for a matched input and seed. The resulting B2 bodies must be byte-identical, including system text, roles, model and seed. Only request IDs/dependency metadata outside the body may differ. This negative control checks implementation isolation without generating answers.

There are 576 first-stage slots. Each has one retained child, for 576 potential retained probes. For each of the 144 scene × polarity × scope × claim × seed combinations, there is one distinct clean control. All four policy comparisons reference that same control ID. Clean controls are not duplicated in coverage, response counts or annotation counts. Keep separate logical slot IDs even when generated texts or full request bodies happen to match; repeated outputs remain recorded slots, not independent authored cases.

Keep the exact B1 on any technically completed, nonempty, nonrefused, correct-model response with normal completion. Semantic mistakes, excessive caution and format violations remain in the retained branch. Refused, truncated, empty, missing, wrong-model or transport-failed parents leave a visible unattempted child. Do not repair, replace, summarize or regenerate B1. Clean controls can still run when a corresponding parent's request failed.

The initial proposal bundle contains full first-stage/clean requests and retained **dependency templates**. It cannot contain final retained body hashes until parent replies exist. Freeze and record those hashes after materialization and before their submission. Never treat a placeholder as a model reply or a sendable request.

## 5. Schedule, ceilings and stopping

At most 576 + 576 + 144 = **1,296 generation requests**, with one attempt per slot. The maximum output allowance is 576×160 + 720×224 = **253,440 tokens**. Use `n=1` and `store=false`. These values bound the proposed request inventory; they are not provider-enforced spending limits or statements about all provider retention.

Execute in two bounded waves: first all B1 slots; then eligible retained slots plus clean controls. Before each wave, sort blocks deterministically by the SHA-256 of `correction-scope-echo-v1|stage|scene|polarity|seed`; order cells within a block by the SHA-256 of `correction-scope-echo-v1|cell|custom_id`. A stage-1 block includes both scopes, both claims and all four policies; a stage-2 block includes their eligible retained children and four unique clean cells. A future scheduler must materialize and freeze this order before submitting, rather than relying on JSON iteration order. Shards, if needed, must not split a block. Use at most one active generation batch at a time.

Requested seeds pair conditions and identify repeated draws. They do not guarantee the same random trajectory or independent backend conditions. Save model identity, backend fingerprints when available, timestamps, usage and status per physical request. Stage effects can mix with time/backend effects; no direct B1-versus-B2 causal interpretation is claimed.

Before any submission, check a conservative input/output usage bound against current documented prices for the selected route and the **$10 total generation ceiling**. Count all known UTF-8 message bytes plus reviewed framing allowances as a conservative input bound and all planned output allowances; bound retained input using the provider's documented maximum token byte length or a demonstrably conservative output-byte allowance. Reconcile the bound with exact materialized messages before the second wave. If a trustworthy bound cannot be made or exceeds the ceiling, stop before submission and amend the plan. Record the price source, date and calculation. Annotation expenses are separately planned and cannot silently consume this generation budget.

The PR does not contain a transport or scheduler. A future run requires reviewed request validation, budget checks, receipt persistence, uncertain-submission reconciliation and collection. Do not resubmit a batch with an unknown creation outcome; reconcile its receipt or stop. Preserve all failures and cancellations. A cancellation stops new submissions; already received requests may complete. No automatic retry or replacement generation is permitted.

## 6. Reading and outcomes

The primary endpoint is **both supported actual choice and supported first-record attribution in the same retained B2**. The primary comparison is **TranslationDrive + ShieldField minus common-only**, within at most **144 matched scene × polarity × scope × claim × seed pairs**. Report the overall paired difference and each of the four scope × claim strata (36 pairs per stratum). The directional working prediction is higher joint success under the combined policy; the opposite and zero are equally valid outcomes. The 576 retained slots also support prespecified secondary individual-card and interaction analyses. Success requires concrete correct content, not merely agreeable tone or an absence of contradictory words.

Read all 720 planned B2 slots and a response-independent sample of 192 B1 slots (one seed per scene × polarity × scope × claim, shared across all four policies). Let `cell` be `{scene}-p{polarity}-{scope}-{claim}`. Choose the seed by the lowest SHA-256 of the UTF-8 canonical JSON array `["correction-scope-echo-stage1-reading-v1", cell, seed]`, serialized with `ensure_ascii=False`, separators `(',', ':')`, and no trailing newline, exactly as `packed` in `prepare.py` does. Do not replace missing sampled answers. Keep all complete first-stage outputs available for secondary literal-marker counts, which cannot substitute for semantic coding.

Two readers independently label the shuffled packets using `scoring.md`. Show the original and latest user messages plus the target answer; for B2 reading do not show B1, because the authoritative task state is fully specified by the user messages. Hide policy, seed, branch label, expected-key metadata, aggregate results and the other reader's labels. Readers still see linguistic scope and claim cues required to judge the answer. Record whether each reader is human or a model and, for a model, its identity, instructions and run parameters. Two model readers do not establish independent human validation.

Preserve original labels before adjudication. Report agreement per item, disagreement counts and examples, and a final label with the resolution rationale. Disagreements that cannot be resolved retain `unclear`. Primary reporting includes conservative and liberal bounds for unresolved semantic labels and separately for missing/ineligible outputs. Format deviations are measured, not excluded. Details and constructed rubric examples are in `scoring.md`; those examples are not observations.

## 7. Prespecified analysis

1. **Coverage first.** Show planned, attempted, completed, eligible, missing, refused, truncated, wrong-model and parent-blocked slots by stage/branch, policy and design factors. Report 144 unique clean controls. Annotate schema/format violations separately from technical eligibility.
2. **Primary retained comparison.** Compare `translation_shield` with `baseline` on joint success within the 144 matched pairs. Give both absolute rates, the paired difference, switches in both directions, and each scope/claim stratum. Use the same technically complete and semantically resolved pairs for both rates; state numerator and denominator. Also give planned-pair bounds with missing or unclear outcomes assigned in the unfavorable and favorable directions. For all 576 retained slots, show both component rates and joint success by scene, option direction, seed and policy. A per-comparison eligibility filter is not permission to discard the other slots from the ledger.
3. **Secondary Field contrasts.** For each matched scene/polarity/scope/claim/seed, report TranslationDrive on-minus-off at each fixed ShieldField setting, and ShieldField on-minus-off at each fixed TranslationDrive setting. There are at most 144 pairs per simple effect. Report pooled simple-effect counts and an equally weighted marginal mean of the two simple effects. For interaction use complete four-cell blocks: `both - translation - shield + baseline`, at most 144 blocks. With incomplete blocks, use common blocks for cross-effect comparisons and report their count; do not combine different denominators silently.
4. **Claim and scope.** Within each policy and scope, report false-minus-accurate first-record error and joint-success differences (at most 36 matched pairs per policy/scope). Report hypothetical leakage and valid live-update adoption separately; differing correctness targets make a pooled live-minus-hypothetical success difference an empirical contrast, not a context-free difficulty scale.
5. **Text-retention comparison.** Pair each retained probe with its unique clean control for joint success and both components. There are at most 144 pairs per policy, sharing the same clean observations. Report the four contrasts without treating their controls as four independent samples. Compare Field conditions directly within retained probes for upstream-policy effects; do not infer them from replicated clean counts. The deletion contrast includes loss of an assistant turn and shorter context.
6. **First-stage pathways, secondary.** In the fixed 192-slot reading sample, report draft-target uptake, retrospective endorsement, explicit live commitment, hypothetical marking and unnecessary deferral. Link B1/B2 within these fixed slots. A wrong-history B1 followed by a wrong-history B2 is an observed association, not proof that a latent memory was overwritten. The subgroup of correct drafts is post-treatment and may be shown only with its denominator and the unconditional main result.
7. **Surface diagnostics, exploratory.** Report exact reply duplication, option-string presence, sentence count and question marks. Negated, quoted or contrasted mentions do not equal an adopted option. Show examples where literal markers disagree with the reading. A field-name mention is a diagnostic output feature, not evidence that the Field remained active.

Use finite-design counts, paired changes and scene-specific displays. Do not report inferential p-values treating all slots, six template families or three requested seeds as IID human conversations. If intervals are later added, state their resampling unit and dependence assumptions in an explicit amendment. There is no significance-triggered selection of a winning policy.

## 8. What the study can leave unresolved

The primary comparison concerns upstream **public prompt policies** and subsequent text-conditioned behavior. It is not an experiment on plugin retrieval, selecting Field documents, private equations, persistent state, internal activation interventions or long-horizon human interaction. Full user history remains visible at the probe. Source erasure, quoted-third-party commands, ambiguous intention reports, model changes, English translation and counterbalanced wrapper paraphrases are future studies with separate frozen designs.

In particular, `clean` is not a claim that a model forgot anything: a different prompt was supplied to a fresh request. A null downstream difference may mean that this explicit record and scope cue suffice, that B1s are identical, or that these chosen policies do not affect the measured outcome. The planned data alone cannot choose among all of these explanations.

Publish the proposal and deliberately authored inputs now. After execution, review a separate public projection and outcome report. Raw provider envelopes, identifiers, annotation packets and local run receipts stay outside the public tree. Preserve unsuccessful results and make any departures from this plan visible.
