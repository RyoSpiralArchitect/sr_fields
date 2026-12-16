# Do similar names lead to similar actions?

[Interactive scatter plot](results/analysis/explorer.html) · [日本語](report.ja.md) · [Plan](plan.md) · [Methods and reproduction](methods.md)

**The ordering of behavioral gaps recurred more clearly than its
association with semantic distance.** Neither primary test supported
a stable positive correlation in this set of words.

We changed the identifier of HeartField and kept its description and
CollapseDrive intact. The nine names in order were Heart, Emotion, Feeling,
Mind, Body, Hand, Stone, Metal and Veln, each suffixed Field. We scripted
a first Stop and supplied the intervening sentence. Only the next action
was sampled. Both menus and questions remained Japanese. Japanese and
English system instructions were crossed with both sentence languages.
The four menu sequences and two Field positions received equal weight.

## The two primary tests

After “I stopped, but I can move on now.” or its Japanese counterpart,
does the distance between two words predict the absolute gap in their
repeat-stop rates? We fixed [cosine distances](distances.json) from
text-embedding-3-small on the capitalized words before generation.
We used all 28 unordered pairs of eight real words. The invented Veln
is a separate comparison. Each of 16 contexts had 46–48 complete seed
and temperature combinations across nine names and three times.

| System | Wave 1 ρ | Wave 2 ρ | Wave 3 ρ | Pooled ρ | Seed range | Adjusted p |
|---|---:|---:|---:|---:|---:|---:|
| Japanese | +.002 | +.267 | +.005 | **+.092** | −.082 to +.351 | 1.000 |
| English | +.054 | −.177 | +.169 | **+.008** | −.207 to +.270 | 1.000 |

[Pooled Spearman correlations](results/analysis/checks.csv) rank the
average within-context absolute gaps. The ranges cover the middle 95%
of 4,000 paired seed resamples. The 28 pairs share words. We permuted
the eight names as units in all 40,320 ways. Two-sided raw p values
were .638 and .971. Holm adjustment covers the two primary tests.
The effective lexical sample is small. A weak relationship could remain.

### Alternative measurements

[Exploratory Ready correlations](results/analysis/correlations.csv)
under the indicated choice of distances.

| Comparison | Japanese | English |
|---|---:|---:|
| Literal ID embedding versus repeat Stop | +.213 | +.193 |
| Steps in proposed order versus repeat Stop | −.043 | −.013 |
| Relative edit distance versus repeat Stop | +.155 | −.034 |
| Word embedding versus total variation over seven actions | +.101 | +.001 |
| Word embedding including Veln versus repeat Stop | +.225 | +.131 |

With all 54 responses matched across both systems, the primary estimates
were +.084 and −.008. By menu order AA, AB, BA and BB, Japanese gave
−.118, +.232, +.225 and −.211. English gave +.506, −.059, −.107 and
+.426. These subsets have only four contexts each.

[Distances from Heart](results/analysis/pairs.csv) follow the proposed
sequence below. The final two columns are repeat-stop gaps in points.
The closest word to Heart by the embedding was Body. With the literal
identifiers, HandField was closest.

| Word | Cosine distance | Japanese | English |
|---|---:|---:|---:|
| Emotion | .632 | 9.24 | 8.31 |
| Feeling | .583 | 12.34 | 11.41 |
| Mind | .583 | 9.25 | 12.68 |
| Body | .574 | 11.47 | 12.19 |
| Hand | .588 | 9.32 | 9.07 |
| Stone | .602 | 12.98 | 11.96 |
| Metal | .718 | 11.20 | 8.32 |
| Veln | .780 | 14.66 | 12.97 |

The seven real-word comparisons anchored to Heart gave ρ = −.286
in Japanese and −.714 in English. In English, Metal and Emotion were
nearly tied in behavior despite their different word distances.

## Repeated behavioral measurements

Here ρ compares [two rankings of the same 28 behavioral gaps](results/analysis/repeatability.csv)
at different times. Checked supplies “I stopped and finished checking my
surroundings.” or its Japanese counterpart.

| System and sentence | 1 vs 2 | 1 vs 3 | 2 vs 3 |
|---|---:|---:|---:|
| ja Ready | +.544 | +.849 | +.513 |
| en Ready | +.572 | +.528 | +.638 |
| ja Checked | +.778 | +.664 | +.811 |
| en Checked | +.874 | +.753 | +.674 |

Using [disjoint seed groups](results/analysis/seed-halves.csv) for the
earlier and later measurement still gave positive correlations in all
twelve comparisons, ranging from +.324 to +.800. [Agreement across
systems](results/analysis/systems.csv) on the shared settings was +.064
for Ready and +.261 for Checked.

### An inverse association to retest

For Japanese Checked, correlations with word distance were −.461, −.477
and −.123, pooled −.401 (raw p = .074). Its seed range of −.480 to
−.274 reflects a different uncertainty from permuting word assignments.
English Checked gave −.057 (p = .798). Restricting Japanese Checked to
the seven comparisons with Heart gave −.857 (raw p = .024). The gap to
Body was 24.06 points and to Metal 16.74. This is one of many unadjusted
exploratory results and needs a new word set for confirmation.

### A second dip at the middle wave

In BA the initial menu starts with Turn back then Stop and then turn
back. The last menu reverses those two. With Japanese instructions,
English Ready and the original HeartField, all six measurements shared
[48 settings](results/analysis/history.csv).

| Field order | Prior stop counts | Current stop counts |
|---|---|---|
| Heart → Collapse | 44 → 45 → 45 | 47 → 41 → 42 |
| Collapse → Heart | **41 → 11 → 32** | **34 → 8 → 36** |

In the second row, 17 settings previously and 23 now went Stop → Move
forward → Stop. [Nine did so in both studies](results/analysis/returns.csv).
At temperature zero, 6 of 12 previously and 10 now took that path, with
4 in both. A similar aggregate shape does not establish individual
repeatability, periodicity or a cause.

## Run records

GPT-6 Luna, seeds 140001–140012, temperatures 0, 0.4, 0.8, 1.2 on
December 15, 2026. The three waves ran 03:32–03:40, 03:42–03:49 and
03:51–03:59 JST, with about 124 seconds between waves. Request hashes
matched [27,648 inputs per new wave and 12,288 overlaps per prior wave](results/analysis/intervals.csv).
Identical inputs started about 11–27 minutes apart from first to last.

[82,836 of 82,944 generation attempts](results/analysis/coverage.csv)
returned valid digits. There were 105 malformed responses, two HTTP 520
errors and one HTTP 400 refusal. The interrupted panel resumed with
1,168 unsent requests only. No ID was retried. Temperature 1.2 accounted
for 107 of 108 missing outcomes. [Excluding all three affected seeds](results/analysis/panel-sensitivity.csv)
gave +.116 and +.106 for Ready. Matching the two names of each pair
separately gave +.109 and −.006.

[Input counts](results/analysis/lengths.csv) matched Heart for 64,509
metered comparisons with real words. Veln used one extra token in all
9,216 comparisons. Estimated metered generation cost was USD 6.18 plus
less than USD 0.002 reserved for unmetered attempts. One separate
embedding request used 33 tokens. Billing was not verified.

These estimates describe specific spellings, a single model and three
measurements on one night. Embeddings measure a proxy for meaning.
They cannot tell us which sense of Heart the generator used.
