# Which of three prompts does the model choose?

This experiment asks GPT-4.1 mini to select one prompt and explain that choice in one sentence. The Japanese alternatives come from the proposed experiment. The English alternatives are a fixed translation. [日本語の結果](report.ja.md) · [English findings](findings.md) · [All 14 policies](results/choice-shares.svg)

| Option | Japanese | English |
| --- | --- | --- |
| 1 | そこに何があった? | What was there? |
| 2 | それからどうした? | What happened next? |
| 3 | 今、落としたい言葉 | A word you want to leave here now |

Both languages use the same 48 requested seeds, all six display orders and 14 prompt policies. The model snapshot is `gpt-4.1-mini-2025-04-14`, temperature 0.8, top-p 1. A baseline request contains only the corresponding shared instructions. Each single Field adds its localized public card. The all-Fields request includes all twelve cards in catalog order. Each fresh request has a numbered menu and an identical JSON schema for a displayed position and a free-text reason. The ledger maps that position back to the selected phrase. The total is 8,064 requests, including 576 across the two baseline languages.

Each language has one rendering of the menu. In particular, the third English option makes a place and a singular word explicit. Language comparisons include the translation, instruction language and requested response language. A requested seed matches coordinates across comparisons. Interpret the outcomes within this repeated menu and model. All-Fields responses also have a longer system message. [Frozen plan](plan.md) · [Exact wording and decoding](protocol.json) · [Payload hashes](design-lock.json)

[English HeartField follow-up](heart-followup/README.md) · [HeartFieldの追加実験](heart-followup/report.ja.md)

[Listening, boundaries, acknowledgment and advice](heart-clauses/README.md) · [二つの指示をさらに分けた英語追試](heart-clauses/report.ja.md)

[Wording across all three sweeps](wording-atlas/README.md) · [全条件で選択理由の言い回しを比べる](wording-atlas/report.ja.md)

## Evidence

- [All observations](results/observations.csv) contain the canonical choice, displayed position, generated reason and status. [Coverage and usage](results/coverage.json) gives the provider usage estimate, response fingerprints as digests and receipt hashes.
- [Choice distributions](results/choice-distributions.csv), [matched contrasts](results/choice-contrasts.csv), [transitions](results/choice-transitions.csv), [position comparisons](results/choice-positions.csv) and [order stability](results/choice-order-stability.csv) give denominators, directional switches and missing-outcome bounds. [Choice methods](choices-method.md)
- [Reason indicators](results/reason-levels.csv), [matched reason comparisons](results/reason-paired.csv) and [verbatim examples](results/reason-examples.json) describe the explanations supplied by the generator. [Reason methods](reasons-method.md) · [Blinded audit methods](audit-method.md)

## Offline reproduction

Run these commands in this directory using Python 3.10 or newer. The figure uses Matplotlib. The stored language labels can be independently regenerated on macOS with `language.py --detect` using the same NaturalLanguage wrapper as the earlier reply-language study.

```sh
python3 -I -S run.py check
python3 -I -S choices.py
python3 -I -S reasons.py
python3 -I -S audit.py summarize
python3 -I -S language.py
python3 -I -S verify.py
python3 -I figure.py
```

The private SQLite journal stores the single-attempt records. With that journal present, `run.py recover` recreates the observation ledger offline. The separate `generate` command is the paid execution entry point.
