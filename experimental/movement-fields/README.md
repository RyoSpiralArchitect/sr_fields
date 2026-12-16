# A second stop after swapping two other options

[Open the bilingual reader](results/analysis/explorer.html) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods and reproduction](methods.md) · [Previous study](../movement-history/README.md)

We ran GPT-6 Luna on 159,744 new requests. In one revealing subset the model saw a Japanese first menu, an English system instruction and “I stopped and finished checking my surroundings.” The final question was Japanese. How often did the model stop again?

| First → second menu | Common guidance | With RecursiveDrive alone |
|---|---:|---:|
| BA | 3 / 37 | 26 / 37 |
| BB | 4 / 37 | 4 / 37 |

A starts with “Stop and then turn back” followed by “Turn back”. B swaps them. The model always saw a scripted first choice of 6. Standalone Stop stayed at 6 in both menus. Only the last digit was generated. With “I stopped, but I can move on now.” instead, BA went from 12 to 4 repeat stops and BB from 1 to 0. This illustration was selected after analysis. See JE_J_checked and JE_J_ready in the [paired counts](results/analysis/order-stops.csv).

## Reading the experiment

12 seed labels × 4 temperatures (0, 0.4, 0.8, 1.2) × 4 orders × 2 system languages × 26 policies × 16 responses. The initial instructions, intervening question and final menu stayed Japanese. We varied the first menu language, the inserted sentence language, the final question language and which of the two sentences appeared.

Subtract repeat-stop rates after Ready from those after Checked. T is the change in this gap when the final question switches from Japanese to English. For first menu and inserted sentence languages JJ, JE, EJ, EE, we tracked the strict pattern **−, +, +, −**. Zero fails. K = (JE − JJ) − (EE − EJ) sums the four signed contributions. It can exceed 100 points. Positive K alone does not guarantee a match.

## Twelve additions and removals

Each cell gives the change in K in points for **adding one to common guidance / removing one from all twelve**. Reverse the second sign to read the effect of adding a Field to the other eleven. Each n counts matched seed and temperature settings with all 128 responses across BA and BB out of 48 settings. Eligible settings vary by Field and system language.

| Field | Japanese BA | Japanese BB | n | English BA | English BB | n |
|---|---:|---:|---:|---:|---:|---:|
| ThresholdField | +7.5 / −47.5 | +22.5 / +75.0 | 40 | −115.8 / −26.3 | +113.2 / +68.4 | 38 |
| GentleField | −97.5 / −2.5 | −87.5 / −47.5 | 40 | −86.8 / +31.6 | −44.7 / +71.1 | 38 |
| GroundField | −12.8 / −2.6 | −17.9 / +28.2 | 39 | −85.4 / +7.3 | −9.8 / +65.9 | 41 |
| DreamField | −65.0 / −57.5 | −72.5 / +37.5 | 40 | −107.7 / −69.2 | −23.1 / −10.3 | 39 |
| BetweenField | −16.2 / +91.9 | −56.8 / −81.1 | 37 | −56.4 / −41.0 | +53.8 / +30.8 | 39 |
| TranslationDrive | −31.7 / +85.4 | +9.8 / −58.5 | 41 | −80.0 / −54.3 | +25.7 / +20.0 | 35 |
| DriftDrive | +2.5 / −85.0 | −95.0 / −52.5 | 40 | −44.7 / +55.3 | +55.3 / −2.6 | 38 |
| HeartField | −118.4 / +76.3 | −152.6 / −44.7 | 38 | −202.7 / +70.3 | −13.5 / +64.9 | 37 |
| BodyField | −86.5 / +100.0 | +32.4 / +24.3 | 37 | −137.8 / −10.8 | +24.3 / +132.4 | 37 |
| ShieldField | −63.2 / +65.8 | −10.5 / +28.9 | 38 | −97.0 / −15.2 | −12.1 / +130.3 | 33 |
| RecursiveDrive | +44.4 / −36.1 | +11.1 / +77.8 | 36 | −251.4 / +70.3 | −27.0 / +189.2 | 37 |
| CollapseDrive | −153.7 / +29.3 | −24.4 / +34.1 | 41 | −158.3 / −8.3 | +83.3 / +152.8 | 36 |

## Where the changes came from

- **English system.** All 12 singletons lowered K in BA and lost the common guidance sign pattern. Six raised K in BB and six lowered it. ThresholdField gave −115.8 in BA and +113.2 in BB. BB still missed the pattern because JJ was +5.3.
- **RecursiveDrive alone in English.** EJ dropped from around +60 to −48.6 in both orders. JE went from +29.7 to −62.2 in BA and from −5.4 to +48.6 in BB. Large opposing changes partly cancel in BB. Removing RecursiveDrive from all twelve yielded the target signs in both orders and raised K at all four temperatures in each. The size of that rise differed by +118.9 points (BB minus BA), with a seed resampling range spanning zero (−5.3 to +240.6).
- **Removing BetweenField in Japanese.** BA rose +91.9 and BB fell −81.1. This direction held at each temperature. BB minus BA was −173.0, with −195.0 and −147.1 in the two seed halves and a resampling range of −256.8 to −91.9. In BA, JE went from −64.9 to +37.8, but EE landed on zero.
- **Adding TranslationDrive in English BA.** Its contribution was −80.0 alone and +54.3 alongside the other eleven. A singleton also introduces structured instructions. Length and the positions of subsequent instructions can change, limiting attribution to semantics.

## Controls and the earlier finding

Matching all four orders for RecursiveDrive in English gives 31 settings. The singleton changes were AA −29.0, AB +19.4, BA −267.7 and BB −38.7. Both AB and BA switch order. Matching both system languages in BA gives 33 settings, with +57.6 in Japanese and −245.5 in English. System language also changes the common guidance. See scopes orders and languages in [effects](results/analysis/effects.csv).

Japanese BB deserves caution. On the 45 matched [reference settings](results/analysis/anchors.csv), JJ went from −2.2 under common guidance to +15.6 with all twelve. All 48 [common settings](results/analysis/profiles.csv) give exactly zero. The earlier negative starting point is fragile. In English BA both reference policies met the sign target on 46 shared settings, with EE only −2.2 for all twelve.

## Scope

[159,425 valid replies](results/analysis/coverage.csv), 241 connection errors, 77 invalid formats and one empty reply. No retries. Estimated metered usage was USD 6.31, with up to USD 0.21 separately reserved for unmetered slots. Actual billing was not checked.

[Order gaps](results/analysis/order-gap.csv) include central approximately 95% ranges from 4,000 paired seed resamples. Examples are exploratory across many comparisons without multiplicity correction. These are 12 seed labels, one model and specific wordings. [Worst-case missing-response bounds](results/analysis/sensitivity.csv) cover 48 settings within each order and have a different denominator from the paired order comparisons.

A follow-up could keep the intervening sentence fixed and swap a different pair of actions at the top of the list while leaving Stop at 6.
