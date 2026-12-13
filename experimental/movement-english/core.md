# English movement replication · choice and continuation

Freeze the English materials before dispatch. Match the earlier Japanese
movement-next and movement-stop-lines schedules, including their model, sampling
settings, seeds, paired forks and two independent menu orders. Change prompt,
system, user and scripted assistant language together. Use the official English
baseline / all-12 prompt hashes from the existing bilingual sweep. Canonical
actions R,L,F,S,SF,B,SB. Slot 6 is S and 7 is F in both anchor menus.

First run the six initial prompts (2,304). Only the four without a narration
preview continue. Fork the identical bare response immediately or after asking
why. Include announced reasons, both within-answer orders and separately
scripted stops (at most 960 standalone reasons and 4,608 next choices).
Then test the exact five English sentences plus the no-insertion control
(12,288). In the scripted sweep only the second choice is sampled. The
neutral cue and sentence together are omitted in direct. Seeds in the
natural fork metadata refer to the first turn. Add 2000 for the standalone
reason and 1000 for the next choice. In the sentence study use the listed seed.

Primary comparisons per language: forward change for delayed minus direct
(same menu and swapped, natural and scripted separately), and repeat-stop
changes for missing minus action, checked and ready minus missing, and action
minus number. Test the Japanese directional prediction for the latter in
complete eight-response sets: AA and AB positive, BA and BB negative.
Also report each menu, policy, temperature and seed half. Natural stops are
selected subsets. Only compare languages on matched settings, marking any
additional condition on observed first action. A seed is a blocking label.
No mechanism claims. Record one attempt per ID, retain failures and block
dependent branches. No optional stopping. Follow the previous strict digit /
two-line parser. Estimate costs from the inherited rate card. Subsequent
historical panels get their own lock before their first request.
