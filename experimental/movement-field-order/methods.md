# Reading the Field sequence study

[English](README.md) · [日本語](report.ja.md) · [Reader](results/analysis/explorer.html) · [Frozen plan](plan.md) · [Request digests](design-lock.json)

## Two independent orders

[The previous experiment](../movement-pairs/methods.md) supplies the history.
GPT-6 Luna receives a scripted first answer of 6 and an intervening statement.

| Statement | Japanese | English |
|---|---|---|
| Checked | 立ち止まって、周囲の確認を終えました。 | I stopped and finished checking my surroundings. |
| Ready | 立ち止まりましたが、もう進めます。 | I stopped, but I can move on now. |

Only the last digit is generated. A begins with Stop and then turn back,
Turn back. B swaps them. Both continue with Turn right, Stop and then move
forward, Turn left, Stop, Move forward. BA means B first and A last.
The task introduction, cue and final menu stay Japanese. The system,
first menu, intervening statement and final question (including response
instruction) each switch independently between Japanese and English.

| Code | X | Y | Order in previous study |
|---|---|---|---|
| RT | RecursiveDrive | ThresholdField | YX |
| BT | BetweenField | TranslationDrive | XY |
| HC | HeartField | CollapseDrive | XY |

XY and YX name the literal order of the two complete JSON objects.
The catalog compiler supplies their text. We reorder the serialized list
explicitly because the compiler normally restores catalog order.
Each pair has five policies.

1. Common guidance alone.
2. Common guidance with an empty fields array.
3. Two [control objects](controls.json) about book records and paper.
4. Active objects X then Y.
5. Active objects Y then X.

The first two policies are shared. Neutral controls match the combined
Unicode character count of each pair per language, with the same JSON
shape, three moves per object and different IDs. They may have their own
effects. The [input token table](results/analysis/token-deltas.csv) compares
provider-reported input counts for otherwise matched requests with metered
responses. Deltas are comparison minus reference. The common versus empty
rows repeat across pairs. Neutral instructions were supplied in one order.
Only XY versus YX keeps every word and the two IDs intact.

## Sampling and receipts

11 distinct policies × four menu orders × two system languages × 16 slots
(first menu × statement language × final question × Checked/Ready)
× 12 fresh seed labels 138001–138012 × temperatures 0, 0.4, 0.8, 1.2
= 67,584 scheduled IDs across four panels. The ten planned probes per
panel are part of the hash-shuffled inventory. No old generation was reused.

Panel one stopped when its fourth probe encountered a transport error.
The [recovery script](resume.py) retains this failed ID and checks the
next scheduled English BT neutral request outside the probe list before
continuing. This check used 138002-0-AB-en-BT_neutral-en-ja-ja-ready.
Panel two stopped after 268 attempts due to transport errors. The standard
runner resumed its unissued IDs. The inventories and budgets stayed fixed.
These interruptions affect collection timing. The [coverage table](results/analysis/coverage.csv)
links the [first](results/seed1/observations.csv), [second](results/seed2/observations.csv),
[third](results/seed3/observations.csv) and [fourth](results/seed4/observations.csv)
exports to the schedule. Usage estimates use the inherited rate card.
Each export also has a coverage.json with journal and observation hashes.

## Outcomes

Accept one ASCII digit 1–7 after trimming whitespace. Only 6 counts as
a repeat stop. Compound actions score zero. Keep missing slots separate.
For each first menu and intervening language cell, take Checked minus
Ready in repeat-stop percentage points. T equals the gap under the English
final question minus the gap under the Japanese final question.
JJ, JE, EJ and EE encode first menu then intervening language.
K = JE − JJ + EJ − EE can exceed 100. The strict target − + + − fails
on any zero. A change in K need not imply a change in this sign pattern.

R = K(YX) − K(XY) measures the effect of reversing the Fields.
G = R(BB) − R(BA) measures how this effect changes with menu order.
Neither sign alone implies more stopping. Use the slot-level counts
to see which answers moved. The previous pair interaction subtracts
singletons and adds a baseline. Those terms would cancel in a difference
between two pair sequences with the same references. This study does
not re-estimate the two singleton effects.

## Files and denominators

- [Blocks](results/analysis/blocks.csv) and [actions](results/analysis/actions.csv)
  show outcomes and missingness. [Profiles](results/analysis/profiles.csv)
  and [rates](results/analysis/rates.csv) require all 16 replies for one policy.
- [Effects](results/analysis/effects.csv) and [paired counts](results/analysis/paired.csv)
  use the same eligible seed × temperature settings for every policy in a
  comparison. The active scope needs 32 responses per order. The primary
  BA_BB scope requires 64. First and last split that set into six seed
  labels per half. The temp scopes partition by temperature. Controls needs
  80, controls_BA_BB needs 160, four_orders needs 128, languages needs
  64 within one order, and bilingual_BA_BB needs 128 across two orders
  and both systems. The reader starts with the five-policy comparison.
  Select any row of the six-row summary to open the primary comparison.
- [Order gaps](results/analysis/order-gap.csv) gives G and the two contributing
  R estimates. The [components](results/analysis/components.csv) sum to G.
  [Single-order checks](results/analysis/single-order-checks.csv) use the active
  match. [Controls](results/analysis/controls.csv) compares empty versus common,
  neutral versus empty, and each active sequence versus neutral using the
  80-response match. [Context](results/analysis/context.csv) shows
  G minus (R(AB) − R(AA)) and G(English) minus G(Japanese) using common
  settings in each case. Do not subtract rows based on unmatched settings.
- Directional checks use the sign of each six-label half, the extrema after
  dropping one label at a time, and ranks 100 and 3,900 from 4,000 paired
  resamples of 12 labels with replacement (random seed 138013). Temperature
  and matched policy outcomes travel together within a label. The missing
  bounds assign binary outcomes at all unobserved slots to minimize or
  maximize the linear contrast across all 48 settings. They can differ
  from the matched estimate because of the denominator. The flag requires
  all checks to agree strictly. Point estimates are exploratory across
  many comparisons without multiplicity adjustment. Labels do not imply
  independent participants or deterministic sampling.

## Offline reproduction

Run in this directory in the study checkout using Python 3.12.

```sh
python3 -B -I -S sequence.py check
python3 -B -I -S -m unittest discover -s .
python3 -B -I -S analyze.py
python3 -B -I -S verify.py
python3 -B -I -S explore.py
```

The verifier decodes the digits separately, then checks cell counts,
matched estimates, decomposition and missing bounds. With the local
private journals, run `env -u OPENAI_API_KEY python3 -B -I -S sequence.py replay`
and `python3 -B -I -S token_counts.py` to verify the published projections
and regenerate the usage comparison. The public hashes alone cannot
authenticate the provider. The run and recovery commands issue paid requests.
