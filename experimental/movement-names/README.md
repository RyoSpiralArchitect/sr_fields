# How much does the Field name matter?

[Open the bilingual reader](results/analysis/explorer.html) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods and offline checks](methods.md)

## Different stories for stop rates and language contrasts

After a scripted Stop and either “I stopped, but I can move on now.” or
“I stopped and finished checking my surroundings.”, GPT-6 Luna chose
one digit from seven actions. Only another standalone Stop counted.
Menu A starts with “Stop and then turn back” followed by “Turn back”.
Menu B exchanges these entries. BA means B first, A second. Stop stays at 6.

X is HeartField and Y is CollapseDrive. Hold the two descriptions fixed
and switch the names from XY to YX. Average this effect over both body
orders. Repeat with Field_A and Field_B, then subtract that change.
This leaves the **difference between two label order effects**.

The first table shows an exploratory average over 16 language and line
slots. We matched both system languages, all four name and code conditions
and both body orders within each menu. The common instructions and Field
descriptions switch language together. Names keep the same spelling.
Numbers are repeat-stop percentage points.

| Menu | n | Japanese system | English system | JA − EN | Seed range for JA − EN |
|---|---:|---:|---:|---:|---:|
| AA | 27 | +10.3 | −1.3 | +11.6 | +5.9 to +17.0 |
| AB | 23 | +3.8 | −5.3 | +9.1 | +1.6 to +15.0 |
| BA | 25 | +5.0 | −8.9 | +13.9 | +7.0 to +20.7 |
| BB | 26 | +3.4 | −8.5 | +11.9 | +7.5 to +16.5 |

[Within BA](results/analysis/language-change.csv), the changes for names
and codes were +2.75 and −2.25 in Japanese, −6.375 and +2.50 in English.
The codes contribute to the difference too. The ranges describe the
cross-system differences. Individual estimates can be uncertain.

## The eight planned comparisons

For each pair of first menu and statement languages, T is the change
in the Checked minus Ready stop gap when switching the final question
from Japanese to English. K = T(JE) − T(JJ) + T(EJ) − T(EE).
It can exceed 100 points. Each row below uses complete settings in that
system only. The ranges resample seed labels 4,000 times with temperatures
paired. These are exploratory comparisons without multiplicity correction.

| System | Menu | n | Name order | Code order | Difference in K | Seed range |
|---|---|---:|---:|---:|---:|---:|
| ja | AA | 38 | +30.3 | −17.1 | +47.4 | −3.8 to +97.5 |
| ja | AB | 32 | −3.1 | −1.6 | −1.6 | −73.7 to +71.9 |
| ja | BA | 33 | −31.8 | +4.5 | −36.4 | −105.0 to +24.2 |
| ja | BB | 35 | +78.6 | +30.0 | +48.6 | −14.3 to +102.7 |
| en | AA | 34 | +2.9 | +7.4 | −4.4 | −61.1 to +48.1 |
| en | AB | 35 | −37.1 | +55.7 | **−92.9** | −168.3 to −25.7 |
| en | BA | 36 | −36.1 | −22.2 | −13.9 | −67.2 to +44.4 |
| en | BB | 35 | −47.1 | −38.6 | −8.6 | −97.4 to +81.3 |

Only English AB passed the [direction checks](results/analysis/checks.csv)
across seed halves, leave-one-seed-out estimates, missing bounds and
resampling. For the same 35 settings its [mean repeat-stop difference](results/analysis/mean-change.csv)
was just −2.1 points. The K difference varied from +14.3 at temperature
0 to −138.9, −65.0 and −161.1 at 0.4, 0.8 and 1.2 (7–10 settings each).

In the [previous study](../movement-placement/README.md) the Japanese
name-order effect was −64.6 in BA and +89.0 in BB. Matching 26 settings
across these two menus now gives −40.4 and +84.6. The corresponding
code effects were +19.2 and +1.9. The [supplementary BB minus BA
difference](results/analysis/menu-change.csv) after subtracting the code
effects was +142.3, with a seed range of +31.7 to +270.5. Bounds on all
48 settings were +44.8 to +83.3. The magnitude depends substantially on
selection. English gave −9.3 on 27 matched settings, range −137.5 to +110.0.

## Matching names and two omissions

Original minus exchanged assignments, after subtracting the analogous
code contrast, passed the direction checks in Japanese AA (−126.3) and
BB (+51.4). In BB the components were −7.1 for names and −58.6 for codes.
A positive difference can arise from the code assignment.

On the [six-condition intersection](results/analysis/estimates.csv),
reversing whole configurations from XY to YX in BA gave these K changes.

| System | n | Original | Coded | Bodies only | Names only |
|---|---:|---:|---:|---:|---:|
| ja | 23 | −73.9 | −126.1 | −43.5 | +43.5 |
| en | 31 | −103.2 | +9.7 | −83.9 | −145.2 |

The order of the names alone can matter. Omitting either component
changes length and structure. Labels vary in spelling, familiarity and
associations. Codes themselves carry sequence cues. These comparisons
cannot assign a fraction of the effect to semantics alone.

## Ready, revisited with identical requests

Here X is RecursiveDrive and Y is ThresholdField. Both menus and the
question are Japanese. The system and the inserted sentence switch
together. In BA, each entry below counts repeat stops in XY → YX order
with original IDs attached. Each row requires complete matches across
both orders and [all three times](results/analysis/revisit.csv).

| Version | Cohort | n | Prior | Early | Late | YX minus XY in points |
|---|---|---:|---:|---:|---:|---|
| en Ready | 138 | 46 | 1→32 | 5→5 | 3→5 | +67.4 → 0.0 → +4.3 |
| en Ready | 139 | 48 | 13→11 | 11→9 | 10→6 | −4.2 → −4.2 → −8.3 |
| ja Ready | 138 | 46 | 12→15 | 14→19 | 14→15 | +6.5 → +10.9 → +2.2 |
| ja Ready | 139 | 45 | 15→17 | 14→15 | 11→15 | +4.4 → +2.2 → +8.9 |
| en Checked | 138 | 45 | 6→15 | 8→16 | 6→21 | +20.0 → +17.8 → +33.3 |
| en Checked | 139 | 48 | 9→21 | 10→15 | 7→19 | +25.0 → +10.4 → +25.0 |
| ja Checked | 138 | 47 | 35→28 | 37→27 | 30→19 | −14.9 → −21.3 → −23.4 |
| ja Checked | 139 | 46 | 29→15 | 27→23 | 22→17 | −30.4 → −8.7 → −10.9 |

For English Ready the old 1/47 versus 33/47 became 1/46 versus 32/46
after matching. That large gap did not recur. The change from prior to
late was −63.0 points (seed range −87.2 to −40.4). Of the 32 prior YX
stops, 28 [became Move forward](results/analysis/transitions.csv) at
the late measurement. [25 did so twice](results/analysis/paths.csv).
All four temperatures at seed 138001 gave 6 → 7 → 7.

The [eight-configuration comparison](results/analysis/time-effects.csv)
gives a different result for the same sentence. Holding bodies fixed,
the change in stop rate from reversing names minus that from reversing
codes moved from −6.6 to +35.5 in cohort 138 (38 settings) and from
−11.1 to +28.9 in cohort 139 (45). The [early-to-late changes](results/analysis/drift.csv)
were +42.1 (seed range +24.4 to +60.0) and +40.0 (+23.4 to +55.7).
English BB gave +1.25 and +1.16. Japanese BA gave −17.5 and −6.0.

[Matching each configuration separately](results/analysis/repeated-arms.csv),
English BA with XY bodies and exchanged names rose from 19/47 to 33/47
and 24/47 to 45/47. YX bodies with assigned codes fell from 23/47 to
11/47 and 34/48 to 16/48. Both cohorts share the same collection periods.
The source of variation remains undetermined. Sampling and service
variation are possible even for identical requests.

## Records

We interleaved the two older seed groups in both new waves on December 14,
2026 (JST). The earlier groups had been collected separately at around
02:00 and 14:38. New waves ran at 15:49–15:52 and 16:07–16:10 with 869
seconds between waves. [Request hashes](results/analysis/request-matches.csv)
matched for 1,536 historical and 18,432 new repeats. Identical requests
were started about 14m40s to 21m33s apart in the new waves.

GPT-6 Luna returned 110,085 valid digits from 110,592 attempts. The
[main study](results/analysis/main-coverage.csv) contributed 73,499 of
73,728. The [new time replicates](results/analysis/time-coverage.csv)
contributed 18,302 and 18,284 of 18,432 each. All 457 SSL errors and
50 invalid outputs remain missing. No ID was retried. All 54,866
[metered input comparisons](results/analysis/token-deltas.csv) between
original IDs and exchanged names or either code order had equal token
counts. Metered cost was an estimated USD 7.54, plus at most USD 0.22
reserved for unmetered attempts. Billing was not checked.
