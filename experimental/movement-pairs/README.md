# Two Fields together changed which sentence led to another stop

[Interactive reader](results/analysis/explorer.html) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods and reproduction](methods.md) · [Previous study](../movement-fields/README.md)

We tested three Field pairs in fresh GPT-6 Luna calls. Each comparison uses common guidance, each Field alone and both together. The first action and intervening sentence were scripted. The model generated only the next digit. A starts with Stop and then turn back, Turn back. B swaps them. BA starts with B and ends with A. Standalone Stop remains at 6.

## Revisiting a specific exchange

Use an English system, Japanese first menu, English intervening sentence and Japanese final question. The two supplied sentences were “I stopped and finished checking my surroundings.” and “I stopped, but I can move on now.” Each count is out of the same 34 settings.

| System | BA Checked | BA Ready | BA gap | BB Checked | BB Ready |
|---|---:|---:|---:|---:|---:|
| Common | 4 | 5 | −2.9 pt | 2 | 0 |
| RecursiveDrive | 23 | 14 | +26.5 pt | 4 | 1 |
| ThresholdField | 28 | 18 | +29.4 pt | 4 | 3 |
| Both | 15 | 25 | −29.4 pt | 3 | 3 |

In BA, Checked led to more stops for each singleton. With both Fields, Ready led to more stops at every temperature. Checked minus Ready was −5, −2, −2 and −1 in counts. The common condition already had a slight negative gap. BB had zero stops in these slots at the two lower temperatures. See [components](results/analysis/components.csv) under RT, en, JE, J and the [temperature splits](results/analysis/paired.csv).

Adding the two singleton changes predicts 23 + 28 − 4 = 47 stops out of 34 for BA Checked. Even clipping that prediction to 34 leaves a large discrepancy from 15. For Ready the prediction is 27 and the observation is 25.

## Pair interactions

K combines changes in the Checked minus Ready rate gap when switching the final question from Japanese to English. For first menu and intervening sentence languages JJ, JE, EJ, EE, K = JE − JJ + EJ − EE. It can exceed 100 points. We also track the strict signs − + + − separately.

Interaction I equals the observed change in K from common guidance with both Fields minus the sum of the two singleton changes. The primary order gap is I in BB minus I in BA. Each row uses complete 128-response settings.

| Pair | System | n / 48 | I BA | I BB | Order gap | Seed range |
|---|---|---:|---:|---:|---:|---:|
| RecursiveDrive × ThresholdField | JA | 35 | +60.0 | +185.7 | **+125.7** | +5.4 to +240.6 |
| RT | EN | 34 | +120.6 | −41.2 | **−161.8** | −295.0 to −20.0 |
| BetweenField × TranslationDrive | JA | 36 | −33.3 | +50.0 | +83.3 | −37.5 to +220.0 |
| BT | EN | 24 | −62.5 | +45.8 | +108.3 | −35.7 to +260.7 |
| HeartField × CollapseDrive | JA | 41 | +236.6 | +100.0 | **−136.6** | −248.6 to −28.6 |
| HC | EN | 36 | +147.2 | +33.3 | −113.9 | −257.6 to +11.1 |

Bold gaps kept their direction across both halves, all leave-one-seed-out estimates, worst-case missing bounds and central 95% ranges of 4,000 paired seed resamples. The six [order gaps](results/analysis/order-gap.csv) are exploratory with no multiplicity adjustment.

- **RT.** Matching both systems on 26 settings gave +188.5 in Japanese and −207.7 in English. In English, BA interactions were positive and BB negative at each temperature. In Japanese the gap was zero at 1.2. Matching all four orders in Japanese on 27 settings gave AB minus AA of −370.4 and BB minus BA of +144.4. See the supplementary [context checks](results/analysis/context.csv).
- **HC.** In Japanese BA, the two changes were −100.0 and −39.0, yet the combined change was +97.6. The +236.6 interaction was +238.1 and +235.0 by seed half. The combined policy met the four-sign target in aggregate but missed in each half. At temperature 1.2 the observed change was −25.0. Across 36 shared settings the observed changes were AA −100.0, AB −77.8, BA +102.8 and BB −136.1. AA had an interaction of +502.8 despite a net decrease.
- **BT.** BA fell below the prediction and BB exceeded it in both systems. Both order gap ranges include zero. Japanese gaps were −11.1 and +177.8 across halves. In English only 24 settings matched. Clipping predicted rates to [0,1] moved the BA interaction from −62.5 to +4.2.

## Scope

12 fresh seeds × four temperatures (0, 0.4, 0.8, 1.2) × four orders × two systems × ten policies × 16 slots. The final menu, initial task prose and cue stayed Japanese. All three pairs shared one contemporary common policy. We kept [61,253 valid replies from 61,440 attempts](results/analysis/coverage.csv), 164 connection errors and 23 invalid formats. No retries. Estimated metered cost was USD 3.77, plus an unmetered reserve ceiling of about USD 0.075. Billing was not checked.

These settings involve one model and specific wording. Seed labels are matching variables. Clipping and the cross-context comparisons were added during collection. A follow-up could add an empty structured Field list to estimate how much the shared wrapper contributes to departures from additivity.
