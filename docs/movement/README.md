# What repeats after a stop?

[日本語](README.ja.md) · [Interactive maps](https://ryospiralarchitect.github.io/sr_fields/movement-atlas/) · [All 20 studies](coverage.csv) · [Earlier research collection](../research-synthesis.md)

**The combinations that led to frequent repeat stops looked similar across two experiments. A drop in the middle measurement was much less predictable.** The orange point stands out because it repeated on both measures.

![Four-name study versus nine-name study. Pearson r is 0.964 for average repeat stops and 0.110 for the middle dip.](repeatability.svg)

## Read one point

The first supplied response is the digit `6` alone, meaning Stop. A Japanese prompt then asks for a single sentence about the choice. The supplied reply reads “I stopped, but I can move on now.” The instructions and questions are Japanese, with CollapseDrive followed by HeartField. The opening menu begins with Turn back, then Stop and turn back. The next menu reverses just these two entries. This order is BA. Stop stays sixth.

Among the same 48 seed and temperature combinations, how many chose Stop again?

| Experiment | Wave 1 | Wave 2 | Wave 3 | Mean rate | Endpoint average minus wave 2 |
|---|---:|---:|---:|---:|---:|
| Four names | 41 | 11 | 32 | 58.3% | 53.1 pt |
| Nine names | 34 | 8 | 36 | 54.2% | 56.3 pt |

The path Stop → Move forward → Stop occurred in [17 settings earlier and 23 later, with nine in common](../../experimental/movement-distance/results/analysis/returns.csv). Even here, similar curves leave considerable variation in individual settings.

## Read the other 255 points

Heart, Emotion, Stone and Veln occurred in both experiments. Two system languages, two line meanings, two line languages, four menu orders and two Field orders give 64 contexts. Each point represents one name in one context. We paired 46–48 settings with all six valid responses for that name. The horizontal axis shows the four-name study and the vertical axis the nine-name study. Each point gets equal weight.

| Matched sample | Mean rate r | Middle dip r |
|---|---:|---:|
| All 256 | **0.964** | **0.110** |
| Without the highlighted point | 0.964 | −0.023 |
| Common settings across all four names | 0.964 | 0.110 |
| Also subtract each context's four-name mean | 0.904 | 0.076 |
| Common settings with disjoint seed groups | 0.904 | 0.054 |
| Disjoint seed groups and within-context centering | 0.764 | 0.014 |

[Counts for each point](overlap.csv) · [Subsets and sensitivity checks](repeatability.csv) · [Source comparisons](../../experimental/movement-distance/results/analysis/history.csv)

Wave 2 was strictly lower than both endpoints in 80 cells earlier, 64 later and 22 in both. The later rate among the original 80 was **27.5%**, close to the later rate of 25.0% over all 256. We expanded the analysis after seeing the highlighted example. The small excess is exploratory. For Ready alone, removing the highlighted point changes the dip correlation from +0.319 to −0.036. Excluding the invented Veln across both lines leaves r = 0.964 for levels and 0.145 for dips. In the table of sensitivity checks, the three raw dip counts always refer to uncentered rates.

Some contexts might elicit many stops under every name. To check for differences within contexts, we required complete responses across all four names and subtracted each context's four-name mean separately in each experiment. Using seeds 140001–140006 from the earlier study and 140007–140012 from the later one as well left r = 0.764 for mean rates. Relative tendencies remain visible among these four names. The dip statistic gives the middle wave more weight and can be noisier than an average. The difference in correlations cannot identify a mechanism or a periodic process.

## The path through 20 studies

| Reports and evidence | Attempted | Completed | Other | Observation that motivated the next step |
|---|---:|---:|---:|---|
| [Choice and continuation · 9](choices.md) | 73,828 | 73,780 | 48 | The shift in bread selection reversed with the timing of the reason request. In seven choices a smaller right-turn gap accompanied a larger stop gap. |
| [Language and history · 4](languages.md) | 391,330 | 390,910 | 420 | In BA, changing the language of the user turns shifted a contrast by −49.74 or +49.74 points depending on the inserted language. An equal-weight average hides this. |
| [Field combinations · 5](fields.md) | 491,520 | 490,033 | 1,487 | Reversing two Fields produced a large gap that later disappeared on the same inputs. We separated identifiers from bodies. |
| [Names and distances · 2](names.md) | 119,808 | 119,659 | 149 | Across 28 pairs of eight real words, semantic and behavioral ranks correlated +.092 in Japanese and +.008 in English after the Ready line. |
| **Total** | **1,076,486** | **1,074,382** | **2,104** | Each study reports its own inclusion criteria, controls and denominators. |

The initial reader study changed the presentation of a fixed reply. Some judgments moved between single and grouped reading. In the bread task, repeating the selected number in the question eliminated references to a different number. In both cases the later prompt shaped how previous text was used. Scripting Stop in the movement studies let us vary later context without conditioning on a spontaneous stop. It does not estimate how often a speaker would choose that first action freely.

Finally, stable behavioral differences can coexist with weak prediction by word similarity. In the [map diagnostics](../../experimental/movement-atlas/README.md), nearest neighbors by word embedding and repeat stops agreed for zero of eight words in English Ready and four of eight in Japanese Ready. Projecting behavioral distances to two dimensions changed three nearest neighbors in each case. Use the original distances to check any apparent cluster.

## Reproduce offline

The inventory counts request IDs within each of 100 panels, including judging and generation. Grouped ratings bring the exported row count to 1,079,846. A separate embedding request is excluded. The 2,104 other outcomes comprise 507 invalid responses, two empty responses and 1,595 connection or HTTP errors. We count each observation file once. Designs, output formats and collection times differ. The total is unsuitable as a sample size for any single effect.

This retrospective comparison uses stored records. The same model produced all six measurements on one night. Points share names and settings. We report descriptive Pearson correlations across cells. The word-distance study separately ranks distances between names. Private request journals are excluded.

Run with Python 3.12 from the repository root. The first command checks file hashes and request statuses. The next two reconcile the shared settings with exported observations. The remaining commands verify the correlations, plot and maps.

```sh
python3 -B -I -S scripts/check_movement.py --check
python3 -B -I -S experimental/movement-lexicon/verify.py
python3 -B -I -S experimental/movement-distance/verify.py
python3 -B -I -S scripts/compare_movement_waves.py --check
python3 -B -I -S experimental/movement-atlas/test_maps.py
python3 -B -I -S experimental/movement-atlas/build.py --check
python3 -B -I -S experimental/movement-atlas/diagnose.py --check
```
