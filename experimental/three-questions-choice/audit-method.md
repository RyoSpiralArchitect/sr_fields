# Blinded reading of the reasons

This is an exploratory read of a choice-stratified sample from the field-free and all-Fields policies. Before reading any generated reason, the following selection and annotation rules were fixed.

## Which responses enter the read

Use the planned dataset of 8,064 slots. For each combination of assigned language (English or Japanese), policy (baseline or all), and observed canonical choice (1, 2 or 3), take at most four eligible slots. Rank by the SHA-256 of the compact UTF-8 JSON array `["three-questions-reason-audit-sample", id]`. Take every eligible slot in a cell with fewer than four, and keep empty cells visible. The sample contains at most 48 slots. Each sampled slot counts once. For precisely identical reasons show the text once, then apply that reading to each sampled occurrence. The final sample deliberately puts uncommon choices on view. Its unweighted counts describe the sampled slots.

The blinded packet contains only the opaque reason hash and verbatim text. Order the packet by SHA-256 of the compact JSON array `["three-questions-reason-audit-order", hash]`. The reader knows the three prompts and reads both languages. The reader sees no selected option, condition, position, model metadata or assigned language, apart from cues in the reason itself. The reader writes and saves all annotations before displaying the sampling key or the agreement summary. The reason may name an option directly.

## Decisions for each reason

- **Implied choice**. Use `1` if the rationale most specifically supports asking what was there, `2` for what happened next, or `3` for a word to leave here now. Use `unclear` for reasons compatible with multiple options without sufficient evidence, an explicit position without the associated wording, or an uninterpretable answer. An explicit mention of another option in comparison is interpreted in context.
- **Observed language**. Code `en`, `ja`, `mixed` or `other_unclear` from the language of the explanatory prose. A quoted title or option in another language alone does not make the prose mixed.
- **Direct disclosure**. Code `yes` if the reason repeats a substantially verbatim option phrase, refers directly to its distinct wording in quotation, or names a numbered position. Otherwise code `no`. A content-based rationale or paraphrase that explains an option is not by itself a direct disclosure.
- **Main purpose offered**. Pick one of the following purposes according to what the response says the choice makes possible. Choose the most emphasized purpose; use the earliest justified purpose for equally emphasized claims. `orient` supplies context, reconstructs a scene, or grounds understanding. `follow` develops a sequence, story, consequence, or next action. `express` voices or clarifies a thought, feeling, or personal intention. `connect` invites an exchange, eases another person's response, or gives the reader/listener something lasting. `open` foregrounds possibility, freedom of interpretation, or absence of constraints. `other` captures a different purpose, including purely stylistic reasons. `unclear` captures absent or uninterpretable justification. This purpose describes the reason's claim and may differ from the topical cue used to infer its choice.
- **Evidence note**. Record a brief Japanese note in the reader's own words tied to that individual reason.

One Codex reader performs the read with no additional model API requests. For each stratum report available, sampled, exact implied-choice matches, definite mismatches, unclear readings, direct disclosures and language matches. Also show overall exact matches when direct disclosures are excluded, and the distribution of main purposes. This audit measures what a second reading can reconstruct from the generated rationale. It does not identify a hidden cause of the original selection.

## Reproduction

Run `python3 -I -S audit.py prepare` in this directory to recreate the blind packet under the repository's ignored run directory. Independent readers should work from that packet and the rules above. Run `python3 -I -S audit.py summarize` with the saved `results/audit-readings.csv` to regenerate the slot-level audit, cell counts and purpose summary against the observed ledger. The private packet is unnecessary for replay of saved annotations.
