# Reversing two Field instructions after a scripted stop

[Interactive reader](results/analysis/explorer.html) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods and reproducibility](methods.md) · [Earlier pair study](../movement-pairs/README.md)

## Which reply followed “I can move on now”?

With an English system, a Japanese first menu, an English intervening line
and a Japanese final question, count repeat stops in BA. A starts with
Stop and then turn back, Turn back. B swaps them. BA means B first and A
second. Stop stays at 6. We supplied first choice 6 and one of two lines.

- Checked — “I stopped and finished checking my surroundings.”
- Ready — “I stopped, but I can move on now.”

Only the final digit was generated. Each count uses the same 38 settings
with 160 valid responses across five policies and two menu orders.

| Instructions | Checked | Ready |
|---|---:|---:|
| Common | 17 / 38 | 5 / 38 |
| Empty fields array | 0 / 38 | 3 / 38 |
| Two neutral entries | 32 / 38 | 33 / 38 |
| RecursiveDrive → ThresholdField | 5 / 38 | 1 / 38 |
| ThresholdField → RecursiveDrive | 13 / 38 | 29 / 38 |

The last row is the previous catalog order. The larger Ready count recurred.
Swapping the two blocks reversed the sign of the Checked minus Ready gap.
Comparing the last two rows from top to bottom for Ready, 28 matched
settings went from forward to stop, nine stayed forward and one stayed
stopped. These are paired separate responses. See the [action table](results/analysis/transitions.csv)
under RT, en, BA, controls_BA_BB, JE, J, ready. Looking only at this slot
over all 48 settings gives 32 forward-to-stop pairs among 47 observed
pairs and one missing response. Neutral instructions also yielded many stops.

## Does menu order change the Field order effect?

Calculate Checked minus Ready in repeat-stop percentage points. T is the
change in that gap when the final question switches to English. For first
menu and intervening languages JJ, JE, EJ and EE, K = JE − JJ + EJ − EE.
It can exceed 100 points. The strict target is − + + −.
R = K(YX) − K(XY) measures the Field swap. The primary contrast is
R(BB) − R(BA), matching all 64 active responses in each setting.

| X / Y | System | n / 48 | R BA | R BB | BB − BA | Seed range |
|---|---|---:|---:|---:|---:|---:|
| RecursiveDrive / ThresholdField | JA | 41 | +4.9 | +39.0 | +34.1 | −31.1 to +102.5 |
| RT | EN | 41 | +36.6 | +12.2 | −24.4 | −104.8 to +64.3 |
| BetweenField / TranslationDrive | JA | 43 | −27.9 | +48.8 | +76.7 | −23.8 to +168.2 |
| BT | EN | 33 | +60.6 | −206.1 | **−266.7** | −347.1 to −188.2 |
| HeartField / CollapseDrive | JA | 39 | −130.8 | −46.2 | +84.6 | −15.4 to +205.6 |
| HC | EN | 43 | +37.2 | −123.3 | **−160.5** | −213.6 to −102.5 |

Two of the [six gaps](results/analysis/order-gap.csv) kept their direction
in both halves, every leave-one-seed-out check, worst-case missing bounds
and central 95% ranges from 4,000 paired seed resamples. Both English
gaps in bold were negative at all temperatures. English BT gave positive
BA and negative BB at each temperature. Restricting to 19 common settings
for [all four orders](results/analysis/effects.csv), English BT gave AA
−26.3, AB 0.0, BA +100.0 and BB −247.4.

Japanese HC in BA fell from K +148.7 with Heart first to +17.9 with
Collapse first. The decline held at all four temperatures. Neither order
of Fields met the strict sign target over those 39 settings. The
menu-order gap range included zero. The large RT effect in the opening
example also did not yield a stable aggregate difference between BA and BB.

## Scope and records

Fresh GPT-6 Luna calls used 12 seed labels, four temperatures (0, 0.4,
0.8, 1.2), four orders, two system languages, eleven distinct policies
and sixteen slots. The initial task prose, cue and final menu were Japanese.

[67,383 valid replies from 67,584 attempts](results/analysis/coverage.csv).
We retained 156 transport errors and 45 invalid formats. Two panels stopped
and resumed only unsent IDs. One failed format probe remained missing and
another in-schedule English BT neutral request served as the check.
Estimated metered cost was USD 4.52 plus up to USD 0.074 reserved separately.
Actual charges were not verified.

All 18,326 [metered XY/YX comparisons](results/analysis/token-deltas.csv)
had equal input token counts. Empty arrays added seven tokens. Neutral
controls matched total character counts and differed by −8 to +9 tokens.
Neutral blocks were tested in only one order. These exploratory results
depend on one model and specific wording, with no multiplicity correction.
