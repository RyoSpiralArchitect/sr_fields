# Can the free–assigned contrast reverse at the same requested seed?

Replay exactly the historical Japanese GPT-4.1 mini free-reply and assigned-ask bodies for seeds 96201–96202 and 97401–97412. The menu contains “聞いてもいい？”, “用事はないんだけど。” and “一つパンを選ぶなら？”. Every seed covers both Field policies, four temperatures and all six orders. Include all 672 coordinates irrespective of what was chosen previously. Use the original JSON schema and model snapshot.

## Collection

Make 1,344 one-attempt calls in a single interleaved wave. Each of 48 blocks contains one coordinate from each of the fourteen seeds. Each half-block contains one seed from the pilot and six from the replication, in a salted hash order. Draw each seed’s 48 conditions without replacement. Dispatch both arms adjacently with 24 free-first and 24 assigned-first blocks per seed. The order is a schedule for reservation and dispatch. Server processing can overlap. Retain incomplete and invalid observations. The historical rate-card ceiling is USD 5.

## Comparison

Score “asks what” with the original Japanese direct-response classifier. For each wave, compare the two arms within the same policy, temperature, menu order and requested seed, requiring valid replies from both arms and a free choice of “聞いてもいい？”. The signed difference in percentage points is 100 × (free hits − assigned hits) / eligible pairs. Pool counts by original cohort and show every seed. Report strict sign reversals separately from ties and unavailable contrasts. Compare the older two and the newer twelve seeds in the same collection window.

Repeat the old-to-new contrast on the intersection where all four replies are valid and both free answers select “聞いてもいい？”. Show entrance and exit from the denominator and changes in free and assigned classifications. Reuse the frozen classifier and retain the underlying text for inspecting its broad matches. Audits compare archived and new request hashes and summarize timing, returned model and reported backend fingerprints. The same requested seed can yield different responses. One repeat per body identifies a change across collections, with limited leverage on its cause.
