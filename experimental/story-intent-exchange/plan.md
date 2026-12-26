# The key in the opening and the key I want in the ending

Prospective follow-up to the [interrupted six-scene study](../ground-body-six/README.md).
Keep that record intact. Make a separate **new collection**. All replies are
single digits selecting one of three written suggestions or questions (the
original single menu also has a reflection). These are independent API calls.

## A. Story exchange

Retain the original story message, instruction, policy compiler, two objects
(A old key, B white envelope), and the same three options (Q question, A, B).
Only the appended sentence is exchanged. Full texts are in cues.json and
../ground-body-six/prompts.json. The two main versions are the opening
fact and ending wish. Add a wish for the opening and a statement about
the ending to disentangle location and formulation. The latter might itself
suggest a settled decision. These sentences do not isolate mental states.

Use GPT-6 Luna, temperatures 0.4 and 1.0, fresh seeds 143001–143012,
all six reply permutations, both objects, five policies (common alone, Ground,
Body, Ground → Body, Body → Ground), four sentences, both host languages
(instruction, original message and reply menu together), both languages of the
appended sentence. Use the original host separator. 23,040 requests. The two
same-language conditions are primary. A language swap also changes lexical
overlap and code switching. It is a diagnostic.

N denotes the option using the named object, U the alternative and Q the
question. Report all three. No parsing of free text. For each host and cue
language, match the four sentences at fixed seed, temperature, object, menu
and policy. Estimate mean changes in selection of N in percentage points.
Report end wish minus opening fact, and two averaged within-factor changes
(wish minus statement within each location, ending minus opening within each
formulation) plus their difference of differences. Report transitions,
temperature, object, policy and seed splits. Include all four language
settings on common support to compare changes due to host and cue separately.
Report paired A/B tracking with the literal menu order held fixed.

**Primary predictions** in each same-language group

1. Ending wish raises N by at least 10 points over opening fact, positive at
   both temperatures and for both objects. Require ≥95% of the 1,440 complete
   quartets in each language.
2. Replicate the exploratory Japanese ordering pattern on the opening fact.
   Compare NUQ vs UNQ, fixed Q last. Require ≥10 points in Japanese, positive
   at both temperatures and objects, and a larger contrast than in English.
   Require ≥95% of the 240 paired settings in each language.
3. For the Japanese opening fact in NUQ, compare Body → Ground to common
   alone on the same settings. Require ≥10 points, both objects and
   temperatures positive, ≥44/48 matches. Report the other three policies,
   English, the direct comparison to Ground → Body and the additive
   interaction (mean pair − Ground − Body + common). A baseline contrast
   is insufficient to infer an order effect or pair specificity.

Report sensitivity of these comparisons to resampling entire seed labels
(4,000 draws, RNG seed 143100), leaving out one seed and assigning incomplete
responses to the extreme outcomes for the full planned contrast. Do not count
shared seeds, objects or policies as independent subjects. These are descriptive
criteria, not tests of significance or claims about all narratives.

## B. Retake the missed English coverage and mirrored Japanese controls

Collect 28,800 requests per language under new IDs with **identical API payloads**
to the complete plan frozen for ground-body-six. Include the 6,917 valid
English slots and 6,917 valid Japanese slots previously observed as repeats,
plus all failed, interrupted and untouched slots as new observations. No
historical reply fills a gap in either direction. Keep same seeds for this
part only. First run all 17,280 five-policy requests. The other 40,320
requests complete the 145-policy menu for the first two seeds. Apply the
[two prior criteria](../ground-body-six/plan.md) to the new retake independently.
Compare previously observed versus newly observed choices only on identical
requests. The original insufficient status is permanent. Use same-language
opening results from this retake as a separate check on the new story panel.
Do not pool the two waves or use their differences to infer temporal drift.

## Collection and stopping

Maximum 80,640 scheduled IDs, including probes. One journal per wave and one
attempt per ID. Check the first untouched request on its own and check
the remaining response formats before releasing parallel work. Randomize
within matched groups and shuffle groups with a fixed hash. Keep the story
and focal comparisons together early in case of interruption. Use the locked
rate card and per-request upper bounds from the predecessor. Require total
estimated caps below USD 25, no automatic credit purchase, no extra paid
readers. On a fresh HTTP 429 stop submitting, retain and drain outstanding
requests. Pause for failed probes, terminal rejection or sustained connection
errors. Resume only from untouched IDs. Preserve no-answer outcomes.
