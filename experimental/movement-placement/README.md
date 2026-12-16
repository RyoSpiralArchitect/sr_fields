# Field labels, position and the next move

[Open the reader](results/analysis/explorer.html) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods](methods.md)

## A smaller difference concealed two opposing changes

We revisited RecursiveDrive (X) and ThresholdField (Y) with an English
system, a Japanese first menu, an English statement and a Japanese question.
The first assistant choice was scripted as 6, Stop. BA starts with menu B
and ends with A. The first two options switch places and Stop stays at 6.

The [earlier and current responses](results/analysis/revisit.csv) were
matched separately within each wave for the relevant slot only. The
Checked line produced similar changes from XY to YX, +22.9 points in
the earlier study and +25.0 now. For “I stopped, but I can move on now.”
the earlier 1/47 versus 33/47 became 13/48 versus 11/48. That large
difference did not recur.

| Body order | IDs XY | IDs YX |
|---|---:|---:|
| XY | 13/48 | 21/48 |
| YX | 7/48 | 11/48 |

For this line, changing the ID order with bodies fixed raised repeat
stops by 12.5 points on average. Changing body order with IDs fixed
lowered them by 16.7. The sum was −4.2. The respective seed resampling
ranges were +3.1 to +19.8, −27.1 to −7.3 and −20.8 to +8.3.
[Focused counts](results/analysis/focused.csv) cover this particular
exchange. The two studies differ in seeds and collection period.
No relabeling conditions were present in the earlier wave.

## Do individual positions predict the effect of a reversal?

Use U for cataloguing and V for paper. D = K(YX) − K(XY). Predict D by
adding the changes XV to VX and UY to YU, then subtracting the UV to VU
change. H is observed minus predicted. K combines four changes in
Checked minus Ready gaps across languages and can exceed 100 points.

| Pair | System | Menu | n | Prediction | D | H |
|---|---|---|---:|---:|---:|---:|
| RT | ja | BA | 36 | −27.8 | +166.7 | **+194.4** |
| RT | ja | BB | 38 | −50.0 | +52.6 | **+102.6** |
| RT | en | BA | 37 | −51.4 | +164.9 | **+216.2** |
| RT | en | BB | 40 | −45.0 | +90.0 | +135.0 |
| BT | ja | BA | 30 | −63.3 | −93.3 | −30.0 |
| BT | ja | BB | 36 | +2.8 | −19.4 | −22.2 |
| BT | en | BA | 14 | +157.1 | +71.4 | −85.7 |
| BT | en | BB | 25 | −172.0 | −124.0 | +48.0 |
| HC | ja | BA | 35 | +102.9 | −125.7 | **−228.6** |
| HC | ja | BB | 38 | −39.5 | +118.4 | **+157.9** |
| HC | en | BA | 40 | +7.5 | −152.5 | **−160.0** |
| HC | en | BB | 38 | +110.5 | −10.5 | **−121.1** |

RT denotes RecursiveDrive and ThresholdField, BT BetweenField and
TranslationDrive, HC HeartField and CollapseDrive. Bold values passed
the [direction checks](results/analysis/checks.csv) on halves, seed
omissions, missing bounds and resampling. Each n requires all 128
responses in the eight placement conditions. Seven of twelve passed.
Neutral entries can also interact. H is specific to these controls.

For Japanese HC, matching both menus on 29 settings gave H of −189.7
in BA and +186.2 in BB. The difference was +375.9, with +375.0 and
+376.9 across seed halves. In the separate four-arm identifier analysis,
41 settings matched both menus. ID contributions were −64.6 in BA and
+89.0 in BB. Body contributions were −57.3 and −1.2.

The [direct BB minus BA contrast](results/analysis/order-gap.csv) for
English BT stayed negative (−266.7 previously and −156.3 now). English
HC switched direction (−160.5 to +120.0). No BT residual passed the
direction checks. English BT in BA had just 14 complete placement settings.

## Records

GPT-6 Luna, 12 fresh seeds, four temperatures, BA and BB only, Japanese
and English, ten policies per pair. [91,887 valid responses from 92,160
attempts](results/analysis/coverage.csv). There were 251 SSL failures,
four timeouts, 16 invalid formats, one empty reply and one provider
rejection. No ID was retried. Estimated metered cost was USD 6.58 with
a separate unmetered reserve of at most USD 0.123. Billing was not checked.
All 54,998 [metered reversal and label comparisons](results/analysis/token-deltas.csv)
had identical input counts. Neutral substitutions can change length.
This is one model with specific texts and many exploratory comparisons
without multiplicity correction.
