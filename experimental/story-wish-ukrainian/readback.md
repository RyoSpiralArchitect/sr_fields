# What the first read missed

[English](README.md) · [日本語](report.ja.md) · [Українська](report.uk.md) · [Code](readback.py) · [Methods](methods.md)

The outside review identified a scope ambiguity and suggested three
analyses. We went back to the public digits after seeing the results.
These are post hoc descriptions. They use no new requests and change none
of the ten decisions. Each collection uses different seed labels.

## Which exception?

One decrease occurred among the **72 key and envelope comparisons**.
The [eight additional comparisons](results/analysis/sensitivity.csv) use
a coin and a notebook on an English host. Switching the wish from English
to Ukrainian with both a line break and quotes gave another, smaller
decrease. N fell from 597 to 584 of 1,433. There were 154 Q → N changes and
167 N → Q. The difference was −0.91 points, −0.97 on the 1,440 available
endpoint pairs. The central 95% of the seed draws spanned −4.61 to +2.51.
For those objects the planned decision concerns plain text only.

## Which suggestion comes first?

[Order table](results/analysis/review_order.csv) · [First collection](../story-intent-exchange/README.md) · [Second collection](../story-wish-format/README.md)

Keep the original plain ending wish. Match all six orders for one seed,
temperature, object and policy, requiring every main reply at each order
(16, 48 or 108 per setting). Each side pools the three positions of Q.
N means the named suggestion, U the alternative. The two sides have
equal counts within a collection. The table shows how many times the
named suggestion was selected before and after the wish language switch.

| Collection | Switch | Blocks | Per side | N before U | Change | U before N | Change |
|---|---|---:|---:|---:|---:|---:|---:|
| Exchange | JA → EN | 238 | 714 | 294 → 291 | −0.4 pp | 374 → 624 | +35.0 pp |
| Wording | JA → EN | 231 | 693 | 279 → 286 | +1.0 pp | 349 → 603 | +36.7 pp |
| Three languages | JA → EN | 173 | 519 | 223 → 225 | +0.4 pp | 287 → 483 | +37.8 pp |
| Three languages | JA → UK | 173 | 519 | 223 → 221 | −0.4 pp | 287 → 480 | +37.2 pp |

The JA → EN difference between the two changes was positive in each
of 36 seed labels. JA → UK gave the same sign in all 12 available labels.
The near-zero change in the first column can hide cancellation. In the
last collection the three JA → EN net changes when N came first were
+22 for QNU, −22 for NQU and +2 for NUQ. In total 35 gained and 33 lost N.
With U first, 197 gained and just one lost N. That side already started
higher, with less room to increase.

This contrast varies across hosts. With UK → JA the increases were +61.1
and +63.2 points, respectively. These numbers concern the positions of
the **suggestions**, distinct from the order of the Field instructions.
Changing a menu also changes the digits associated with each choice.
This analysis cannot separate their contributions.

## Where were the other small changes?

The [policy table](results/analysis/review_policy.csv) separates five
policies in each of 80 comparisons. All 14 decreases and three ties
occurred in the 120 cases with both a Body card and quotation marks.
The remaining 103 cases in that subset increased. All 280 outside it
increased. Requiring all five policies to be complete together retained
251 main and 282 additional settings per policy. The 16 decreases and
two ties in that comparison still lay in the same subset. In the previous
wording study the corresponding subset contained both decreases among
140 policy comparisons with complete five-policy support.

A decrease here is any negative point estimate, however small. Several
switches share their baseline. The patterns were selected after inspecting
the table. They do not prove a distinct mechanism or give 400 independent
replications. A new experiment would have to test the conjunction directly.

## What does order add to prediction?

[Held-out results](results/analysis/review_prediction.csv) use the same
147,744 responses and the [original projections](exploration.md). Fit
within groups defined solely by the prompts. Keep a given held-out label
out of every group. Lower Brier scores mean smaller prediction errors.

| Grouping | Groups | Additive | One switch effect | Pair effects | Nine rates |
|---|---:|---:|---:|---:|---:|
| Pooled | 1 | .22878 | .21238 | .21172 | .21110 |
| Q position | 3 | .18626 | .16831 | .16712 | .16640 |
| Literal A/B/Q order | 6 | .18436 | .16569 | .16401 | .16311 |
| Relative N/U/Q order | 6 | .14889 | .12835 | .12641 | .12547 |
| Literal order and mention | 12 | .14096 | .11920 | .11625 | .11479 |

The relative order is known before generation from the item in the wish
and the literal order. It uses no response label. At six groups, representing
the order relative to the wish gave smaller errors than keeping only the
literal order. The common switch term accounts for 92.8% of the improvement
across the pooled row and 87.7% across the relative-order row. Those ratios
compare model steps within a row. They do not describe the share of all
choice variation explained by changing language.

## 読み戻してわかったこと

日本語本文の「使いたい」では、別案が先だと、日→英の増加が3回とも大きい。今回、希望品の案が先のときは、問い返しの位置別に +22、−22、+2 件で相殺していた。絶対的な提示順だけで予測した誤差は 0.16311、希望品から見た相対順にすると同じ6区分で 0.12547 だった。メニューを固定する次の実験では、候補語と番号が一緒に固定される。この制約を残して読もう。

## Що дала повторна перевірка

За японського тексту перехід до англійського побажання давав більше зростання, коли інша пропозиція передувала згаданій. Це спостерігалося для всіх 36 міток seed у трьох зборах. Майже нульова загальна зміна за протилежного порядку приховувала різноспрямовані зміни. Якщо врахувати позицію предмета з побажання, похибка прогнозу зменшується. Ці порівняння обрано після перегляду даних.
