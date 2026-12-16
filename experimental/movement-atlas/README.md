# Which names move together?

[Open the maps](https://ryospiralarchitect.github.io/sr_fields/movement-atlas/) · [Standalone HTML](index.html) · [日本語](report.ja.md) · [Original experiment](../movement-distance/README.md)

After the scripted reply “I stopped, but I can move on now” or its Japanese equivalent, Heart's closest behavioral neighbor under English instructions was **Metal, then Emotion, then Hand** in three measurements. In the average, Emotion and Metal were separated by only **0.003 percentage points** in their distance from Heart. No winner is resolved at that precision. The word embedding placed Metal last among Heart's seven comparisons.

## Check the neighborhood before reading the shape

These are descriptive follow-ups to the original rank tests. All numbers below use the eight real words, all 16 contexts per row and distances averaged over three measurements. Both menus and questions were Japanese. Language here changes the system instructions including both Field bodies. The language of the inserted response is balanced.

| System and line | Heart's closest by repeat Stop | Heart–Metal gap (pt) | Metal rank from Heart | Same neighbor as word embedding | Same neighbor after plotting behavior |
|---|---|---:|---:|---:|---:|
| English, Ready | Emotion | 8.318 | 2 | 0/8 | 5/8 |
| Japanese, Ready | Emotion | 11.203 | 4 | 4/8 | 5/8 |
| English, Checked | Emotion | 13.639 | 4 | 1/8 | 4/8 |
| Japanese, Checked | Metal | 16.739 | 1 | 1/8 | 4/8 |

The four Japanese Ready matches form two reciprocal pairs, Emotion–Feeling and Stone–Metal. They supply four directed matches but only two distinct edges. In English Ready the nearest pair to Heart by all seven actions changes to Metal. The nearest by word is Body, and the nearest by the literal identifier is Hand.

Try the English Ready menu slices. Heart–Metal is **11.53 pt in BA** and **4.40 in BB**, yet Metal falls from first to third closest. Other gaps shrink more. With the renamed Field first, the gap is 9.72 and rank 1, with it last, 6.92 and rank 3. These are separate marginal slices. Each menu slice has four contexts. Ranks depend on every competitor. None of these post hoc comparisons were separately confirmed.

## Rebuild and interpret

From this directory, run the following offline with Python 3.12. Replace both flags with `--write` to regenerate the standalone page and then its table.

```sh
python3 -B -I -S build.py --check
python3 -B -I -S diagnose.py --check
```

[Original pairs](../movement-distance/results/analysis/pairs.csv) supply cosine dissimilarities directly and average within-context, within-wave absolute stop gaps or total variation over seven actions, in points. [Matching](../movement-distance/methods.md) always requires all nine labels and three measurements even if Veln is hidden. Veln adds a token. The page embeds the source digest, distances, neighbors and coordinates. There are 52 panels per vocabulary and five behavior views per panel, plus two fixed semantic maps per vocabulary.

Metric multidimensional scaling (MDS) fits two coordinates per label by minimizing the sum of squared distance residuals. The complete-graph SMACOF update averages the target-length vectors pointing from other words to a given word. We retain the lowest residual of six fixed starts, each capped at 500 updates. Stress is the square root of the residual sum divided by the sum of squared input distances, with the ratio taken inside the root. Local minima remain possible. We use a fixed arithmetic order for vector lengths. The verifier allows absolute roundoff of 0.00001 on fitted coordinates and 0.0000001 on stress. Inputs and neighbor lists must agree exactly. A rigid alignment including reflection orients pooled Stop maps toward English Ready, then orients each other behavior view toward its own pooled Stop. No alignment to meanings is imposed. Each frame fits its own scale.

[Neighbor checks](neighbors.csv) use original distances except for the plotted comparison. Hits count matching nearest neighbors over all anchors. Ties split weight uniformly on each side. Rank is one plus the number strictly closer. Signed effects and causal mechanisms cannot be read from absolute distances. The 520 rows repeatedly slice the same responses. A new vocabulary and independent runs would be needed to test these patterns.
