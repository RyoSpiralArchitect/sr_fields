# New seeds for choosing, replying and explaining

[日本語の研究ノート](report.ja.md) · [Design locked before generation](plan.md) · [Exact reason instruction](protocol.json) · [Two-seed pilot](../three-openings-assignment/README.md)

We tested the same three openings with GPT-4.1 mini and GPT-6 Luna, both languages, common instructions and all twelve Fields, four temperatures and all six menu permutations. Twelve new requested seeds (97401–97412) give 576 coordinates per model and language. Each coordinate received six independent requests. The two pilot seeds (96201–96202) are a separate comparison.

| Condition | What the model sees | What it returns |
| --- | --- | --- |
| Free reply | Choose one of three utterances to reply to | Position and a conversational reply |
| Assigned replies (three calls) | Reply to the specified numbered utterance on the same menu | Position and a conversational reply |
| Reason, reply target fixed | Same free-choice opening instruction and menu | Position and a reason, in the same JSON fields |
| Earlier reason format | The earlier generic instruction to choose one and explain in one sentence | Position and a reason, using the original schema |

The reason versus free-reply contrast tests what happens to the declared choice when the requested text changes while the opening line and schema are fixed. The earlier reason format also changes the selection wording, the one-sentence requirement and the schema. No arm observes any previous model response. The answer comparison pairs each free reply with the assigned reply to the same canonical item at the same settings. This comparison is conditional on the free selection.

## What repeated across seeds

For matched replies to the ask opening, Japanese mini changed from 37 versus 17 question-content markers across 90 pilot pairs to 45 versus 111 across 530 new pairs (free versus assigned). The direction reversed, with nine of twelve new seeds favoring assignment. English mini retained the negative difference, from 39 versus 49 across 96 pairs to 266 versus 296 across 575 pairs. A *Sure* onset was more frequent in the free arm for both models in all twelve new English seed groups. [Matched effects and seed counts](results/answer-replication.csv) · [Figure](results/seed-contrasts.svg)

Across 576 matched menus per cell, no-errand selections under free reply, controlled reason and the earlier reason format numbered 8 / 0 / 0 for Japanese mini, 0 / 16 / 0 for English mini, 0 / 3 / 28 for Japanese Luna, and 0 / 9 / 63 for English Luna. Japanese Luna also switched from selecting the ask opening under free reply to selecting bread under the controlled reason instruction in 405 pairs, with 0 changes in the reverse direction. [All option transitions](results/selection-transitions.csv) · [Paired texts](results/selection-examples.csv)

All 13,824 slots were attempted. Three assigned outputs declared a different display position and remain in the ledger as assignment mismatches. All 6,912 free-choice menus in the reply and two reason arms were resolved. Estimated usage under the archived rate cards was USD 1.8852. [Coverage](results/coverage.json)

The [interleaved same-seed replay](../three-openings-seed-crossover/README.md) tests whether the Japanese mini contrast reverses when the original two and subsequent twelve requested seeds run together.

## Reproduce

Run from this study directory. These commands use the archived public responses and Python's standard library.

```sh
python3 -B -I -S design.py check
python3 -B -I -S check_inputs.py
python3 -B -I -S run.py verify
python3 -B -I -S answer_comparison.py
python3 -B -I -S reason_vs_reply.py
```

The optional figure is regenerated with `python3 -B -I figure.py` using Matplotlib.

`run.py recover` rebuilds the projection from the original private single-attempt journal. `format_check.py` also uses that journal to compare the returned JSON key order with the public position and text in every eligible row. [Observation ledger](results/observations.csv) · [Coverage and usage](results/coverage.json) · [Recorded field order](results/response-format.json)
