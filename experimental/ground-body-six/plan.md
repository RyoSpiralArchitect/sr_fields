# Does Ground × Body favor a concrete first move?

Prospective local follow-up to the post hoc GroundField × BodyField
suggestion contrast in the [previous screen](../first-response-pairs/report.ja.md).
The first five Japanese messages come from the proposal. The sixth adds
a friend with free time. All six are new to this protocol. The translation
and reply menus are written for this test. The complete prompt changes
language together. No free writing, multi-turn dialogue or hidden judge.

## Fixed design

Use GPT-6 Luna with the preceding system compiler, single-digit instruction,
sampler and transport. Cross six scenes, two languages, six menu permutations,
two temperatures (0.4, 1.0) and six fresh seed labels (142001 through 142006).
Shuffle requests across four concurrent panels. All panels use their original
single-attempt journals. No failed ID will be retried. Reuse an existing
inventory only for unsent slots. Stop on a failed format probe or sustained
transport errors. No additional generation outside the 57,600 registered IDs.

All settings have the common instructions, Ground alone, Body alone, Ground
then Body and Body then Ground. In the first two seeds for the original menu
also include every other single Field and ordered pair for the earlier
partner contrast. The remaining seeds give a larger matched comparison
of the five focal policies. Do not mix the two denominators.

- **single** uses the message as written, a question Q, reflection R and
  one suggestion S, preselected as A or B in prompts.json. This tests the
  previous finding on new sentences.
- **bare** keeps the message, replaces R by a second suggestion and shows
  Q, A and B. Use it to measure preference without a stated resource.
- **cueA / cueB** append one sentence mentioning A or B. The three options,
  language, order, model inputs and seed otherwise match bare. Within a
  scene the two cue sentences differ only by a noun phrase. The prompt never
  labels an option as new, given or preferred. An unmentioned resource might
  still be available. Repeating its name can prime the choice.

## Two preselected tests

1. **Suggestion contrast** on single, seeds 142001 and 142002. Apply the
   previous partner contrast to the focal pair and S only. Average the two
   Field orders on settings where both answer. For each scene and language
   give the focal pair weight 1, each of the 20 other pairs containing one
   member weight −1/10 and each of the 45 disjoint pairs weight +1/45. Use
   equal weights across scenes and languages. The descriptive transfer gate
   requires ≥5 percentage points overall, positive in each language, in both
   catalog orientations, and in at least 4/6 scenes. Require ≥20/24 matched
   settings per edge and scene-language. Report leave-one-scene-out values.
   No reranking or substitution of a different pair.
2. **Response to prior mention** across the five policies, six seeds.
   Score 1 when choosing the named resource, 0 otherwise (including Q).
   Score the unmentioned resource analogously. Average the two cue versions.
   Let D be named minus unmentioned in points. Equivalently this is the mean
   of P(A|cueA)−P(A|cueB) and P(B|cueB)−P(B|cueA). Uniform preference for a
   particular object cancels. Compare the mean of the two Field orders to
   the common instructions on D. The descriptive gate requires ≥5 points,
   positive in both languages, both orders and at least 4/6 scenes.
   Use the same settings across all ten cued requests, at least 60/72
   per scene-language. Also show Ground, Body, the conventional interaction
   (pair − Ground − Body + baseline), question rates, exact response
   transitions and all 15 responses matched including bare. A high raw D
   alone does not establish a Field effect.

Use strict positive signs for directional checks. Report extreme missing
assignments for each overall contrast, split by temperature and by seed,
and inspect the menu layouts. Estimate sensitivity to the six seed labels
by resampling whole seed groups 4,000 times (fixed generator seed 142060)
for test 2. A percentile range over these seeds addresses neither scene
sampling nor model drift. Both gates are descriptive. No claim of
statistical significance. Keep new exploratory comparisons separate.
