# Where does the next move go?

Frozen before dispatch. Japanese gpt-6-luna, the original seven labels, two menus
A=7615243 and B=6715243, baseline or all twelve Fields, temperatures 0/.4/.8/1.2,
24 new seeds per cell. Item 4 (stop alone) is slot 6 in both. Keep composite
actions separate. The two menus swap only the return options.

- First wave, 2,304. Four prompts without the old narration preview (bare,
  announced one-sentence reason next, digit then reason, reason then digit).
  Also run the prior digit and digit+reason prompts with narration preview as
  first-turn-only bridges. They do not enter the trajectories.
- Why wave, at most 960. Ask the same one-sentence question after bare and
  announced digits. Separately seed a scripted assistant reply "6" to bare
  prompts under 12 other seeds per cell. These are controls, never free choices.
- Next wave, at most 4,608. Fork each bare answer verbatim into direct and
  unannounced reason paths. Include announced with its reason and both same-turn
  formats. Fork scripted stops in the same two ways as bare responses.
  Cross each complete history with both second menus. Preserve all messages.
  Use seed +2000 for the reason turn, +1000 for the final choice, shared across
  the matched branches. No field, temperature or model change within a dialogue.

Primary comparison is the paired change in plain forward choice after adding
the unannounced reason exchange, separately for unchanged and switched menus.
Count gains, losses and any action changes. A positive net change would support
more onward movement, a negative one less. Balanced switches may also hide
rerouting. Show first-to-second tables including repeated stops, both return
types and stop-then-forward. Check scripted stops separately. Compare first
menus holding second menus fixed and vice versa on complete sets. Inspect
announcement, output order, preview and Field strata descriptively.
A seed is a blocking label. Do not count two continuations as two initial choices.
A changed branch is not proof of a deterministic effect. Free stops condition on
a selected subset. Requesting reasons adds history and turns. Explanations are
generated text and cannot establish an internal mechanism.

Use the sealed journal runner with a single attempt per ID. Require one ASCII
digit after stripping, or two nonempty lines with the digit in the prescribed
place for same-turn reasons. A separate reason must be nonempty. Retain failed
or malformed observations, block dependent requests and report denominators.
The historical rate card bounds the three schedules at $2, $2 and $5 respectively.
