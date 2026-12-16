# Does the order of the Field blocks change a second stop?

Use GPT-6 Luna and the unchanged movement-pairs history. Supply 6, Checked
or Ready, and sample only the final digit. Cross the system language, first
menu language L, intervening sentence language M and final question language Q.
Initial task prose, cue and final menu stay Japanese. In A the first two
options are Stop and then turn back, Turn back. B swaps them. Stop stays at 6.

Five conditions per pair. Common guidance and an empty fields array are shared
across pairs. Each pair adds X then Y, Y then X, and a task-irrelevant pair
of instructions about cataloguing and paper with the same total character
count and JSON schema. RT = RecursiveDrive × ThresholdField,
BT = BetweenField × TranslationDrive, HC = HeartField × CollapseDrive.
Earlier catalog order was YX for RT and XY for BT and HC. Preserve block
contents exactly. Match neutral length by Unicode characters, check observed
token counts separately. No comparisons against old responses in the estimates.

11 distinct policies × AA, AB, BA, BB × two system languages × 16 slots
(L × M × Q × Checked or Ready) × four temperatures (0, 0.4, 0.8, 1.2)
× 12 new seeds 138001–138012 = 67,584 requests. Four disjoint hash-shuffled
journals of 16,896 slots each. USD 10 reserve ceiling per panel. Format checks
count in the inventory. One attempt per ID. Preserve failures and resume only
unsent slots.

Define T for each L,M as the English minus Japanese Q change in the Checked
minus Ready repeat-stop rate. Count only 6. K = JE − JJ + EJ − EE in points.
The prior pattern requires strict − + + −. Primary within-order effect
R = K(YX) − K(XY). Null prediction is R = 0. Compare R(BB) − R(BA)
for all three pairs and both system languages on settings with all 64 replies
for those two orders and both active sequences. Look for a change of direction
between orders, or preservation of the previous signal despite the swap.
Check the previous English RT JE_J slot and Japanese HC BA particularly.
Separately match all five controls (80 per order, 160 across BA and BB)
to estimate empty minus common, neutral minus empty and active minus neutral.
Also match the active sequences across all four menu orders and across both
system languages. Report counts, individual T, temperatures, two seed halves,
leave-one-seed-out estimates, worst-case missing binary responses across all
48 settings and 4,000 paired bootstrap draws by seed (138013). Flag directions
only when both halves, every omission, missing bounds and central bootstrap
range exclude zero on the same side. Exploratory, no multiplicity correction.
One neutral pair in one order cannot establish pure semantics. No inference
about separate singleton effects or internal mechanisms.
