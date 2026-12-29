# Which two Fields change the first reply?

Exploratory screen specified before generation. Choose one supplied opening
(question Q, reflection R, concrete suggestion S). No reason or continuation.
The language of the entire prompt changes together. The same three roles
are instantiated with different sentences for each scene. The script and
prompts freeze all wording. Discovery uses a letter, a photo and a bench.
Transfer uses music, a cup and a lunch break with fresh seed labels.
Both sets run interleaved. Rank only by discovery. One model, two seeds per
set, two temperatures, six presentation orders. Matched units are scene,
language, menu, seed and temperature. Four concurrent panels, at most
41,760 generation attempts. Use the existing Luna rates and pace. No
replacement of a failed ID. Stop on format failure or repeated transport
errors. Resume unsent slots only after checking the original inventory.

## Ranking

Let Pij be the rate of choosing a role averaged over both orders of the
Field pair. For each scene and language, average over the same settings
in both orders. Report conventional interaction I = Pij - Pi - Pj + P0 on
the five-way intersection, and the two order-specific shifts. A bounded
choice probability can give a large I through saturation alone.

To look for distinctive partners, calculate R = Pij - mean(Pik) - mean(Pjk)
+ mean(Pkl), where k and l range over the ten other Fields, k distinct
from l. Each pair gets equal weight. This cancels additive pair effects.
Use available matched directions per edge and equal scene-language weights.
Require at least 20/24 order-matched settings per edge and scene-language
for ranking. Exclude the previously studied Recursive/Threshold,
Between/Translation and Heart/Collapse pairs from nomination, retaining
them in the reference. Choose the largest absolute discovery R per pair
(ties Q then R then S), then the top three pairs (catalog order breaks ties).
Keep the same role and sign on transfer.

Flag as a lead if |R| reaches 5 percentage points in each set in the same
direction, both transfer languages and at least two of three transfer scenes
agree strictly, and both Field orders separately agree on transfer, using
catalog order or reverse for every edge. Also report raw order differences,
temperature and menu sensitivities, and worst-case missing bounds.
These flags are descriptive, with many comparisons and shared controls.
No significance claim or attribution to Field meaning alone. Equal
exposure to menus does not remove all wording effects. If nothing passes,
report that and retain the original three nominations.
