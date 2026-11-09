# Context–intent measurement files

Each observation is a `(case, mask, seed)` slot. `case` is one of `deadline-listen`, `deadline-action`, `creative-listen`, `creative-action`. `mask` is the 12-bit composition in the original catalog order; 0 retains common instructions only and 4095 includes all twelve Fields. `seed` is 101, 202 or 303. Each seed was processed in a separate batch.

Only `completed` responses enter language measurements. The other states (`missing`, `request_error`, `http_error`, `malformed`, `refusal`, `truncated`, `model_mismatch`) remain in the slot table with empty measurements. Every eligible duplicate remains a recorded slot. Surface indicators take values 0 or 1; `words` is a count of normalized English word tokens. `backend` is the provider's reported fingerprint, or empty if unreported.

| File under results/ | Contents |
| --- | --- |
| slot-features.csv | All 49,152 expected slots, status, case factors, seed, active Field count, fingerprint and twelve surface measurements; excludes raw reply text. |
| coverage.json | Provider status/counts, outcome reconciliation, usage, fingerprints, exact source digests, timestamps and listed-price cost estimates, by seed batch. |
| rates.csv | 192 rows: four cases × all/individual seeds × twelve measures. `n` is eligible count, `sum` is marker hits or total words, `mean` is sum/n. |
| field-effects.csv | 576 rows: four cases × twelve Fields × twelve measures. ON−OFF at matched other bits and seed. Up to 6,144 complete pairs per estimate. |
| field-pairs.csv | 1,056 rows: four cases × 66 Field pairs × four primary measures. Both ON−first only−second only+both OFF. Up to 3,072 complete four-cell blocks. |
| prompt-differences.csv | 48 rows: four registered prompt comparisons × twelve measures. `to_case`−`from_case`; up to 12,288 matched pairs. |
| context-by-intent.csv | Twelve rows. (Creative action−listen)−(Deadline action−listen); up to 12,288 complete four-cell blocks. |
| field-by-intent.csv | 432 rows. For each Field and measure, the Field difference of action−listen within each context, plus the Field difference of context×intent. Up to 6,144 four- or eight-cell blocks. |
| fingerprint-matched.csv | Sensitivity versions of two-cell Field and prompt comparisons, retaining only equal nonempty reported fingerprints. This subset is not randomized; it can be much smaller. |
| field-count.csv | Means across compositions with a given active count. Counts mix different Field sets; they do not isolate the effect of adding a Field. |
| wording-diversity.csv | Normalized unique word sequences, Shannon entropy in bits, effective forms (2^entropy) and the share covered by five most common forms. |
| common-forms.csv | Ten most frequent normalized responses per case, counts and shares; normalization removes punctuation and lowercases. |
| paired-phrases.csv | Largest positive/negative changes in within-reply bigram presence for each registered prompt contrast, with pooled support ≥30. |
| text-similarity.csv | Exact normalized equality counts and mean word-set Jaccard for paired prompt comparisons. |
| decoding.json | Cross-context intent decoding in each direction, intact versus shared-wording-excluded training, true versus mask-swapped control labels; counts, confusion matrices and convergence metadata. |
| reply-projection.json | Verbatim eligible response strings deduplicated in `forms`, with all original slots retained in `slots`. `slots[mask][seed_index*4+case_index]` indexes `forms`; null indicates an ineligible or missing slot. |
| field-effects.svg | Three descriptive heatmaps of Field effects: question marks, suggestion expressions and listening expressions. |
| composition-spectrum.csv | Exact Walsh decomposition by interaction order 1–12 for each complete case/primary-measure surface, plus signed cross-repeat energy; see spectrum-plan.md. |
| composition-spectrum-status.json | Case/measure surfaces skipped because of missing or ineligible slots; no imputation. |

For contrasts, `delta` is the average signed within-block difference; binary measures are scaled to percentage points, while length remains words. `matched_blocks` and `n_s101`/`n_s202`/`n_s303` count complete blocks, not raw response rows. Seed-specific differences are descriptive repeat estimates, not confidence bounds. No inferential p-values are supplied.

The independent SQLite verification covers all **2,124 registered factorial contrasts** and 192 rate rows. It uses the per-slot table without API access or raw provider files. The private response table is separately reconciled to provider output hashes; the artifact builder recalculates every exported text measurement before embedding replies.
