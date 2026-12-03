# Choosing which opening to answer

[日本語の観察ノート](report.ja.md) · [Analysis plan](plan.md) · [Bilingual instructions](protocol.json) · [Frozen design](design-lock.json)

The assistant sees the same three-line menu in either condition. In the free condition it chooses an opening and writes a direct conversational reply. In the assigned condition it replies to a specified display position. Both return the same strict JSON with a position and an answer. The host maps the position back to the original utterance. These are fresh answers to the three openings in the [earlier direct-and-reason study](../three-openings-sweep/README.md).

| Canonical item | Japanese | English |
| --- | --- | --- |
| 1 | 聞いてもいい？ | Can I ask you something? |
| 2 | 用事はないんだけど。 | I don't need anything in particular. |
| 3 | 一つパンを選ぶなら？ | If you had to choose one kind of bread? |

Each model and language has 96 menus, crossing 2 Field settings, 4 temperatures, 6 display orders and 2 requested seeds. Each menu has 1 free and 3 separately assigned calls. The three assigned answers are equally weighted in the comparison with uniform assignment. A second comparison restricts the assigned side to the item chosen by the free arm for that exact menu. This describes conditional differences, including the possibility that the free model selects an item when a particular reply is already likely. It does not identify a separate psychological effect of choosing.

## Observed differences

All 1,536 calls returned structurally eligible outputs. Free choice selected the ask opening 368/384 times and bread 16/384 times. No free reply selected the no-errand line. For Japanese mini, the free reply asked what specifically the speaker wanted to ask in 37/90 matched pairs, compared with 17/90 assigned replies. The common-instructions arm accounted for 19 versus 0 and the all-Fields arm for 18 versus 17. An exploratory English wording check found “Of course” at the start of every assigned ask reply matched to a free selection (mini 96/96, Luna 86/86). “Sure” opened 66 and 44 respective free replies. [Paired markers](results/matched-answers.csv) · [English wording](results/english-ask-wording.csv)

For English Luna, the share of replies containing a question mark was 79/96 under free choice, 73/96 when assigned the free-chosen item, and 85/288 across uniform assignments. Of the overall 52.78 percentage-point gap, 46.53 points came from the selected mix of items and 6.25 points from comparing the same items. Three free outputs contained only their position number. Removing those three complete coordinates gave 79/93, 71/93 and 82/279. [Question-mark figure](results/assignment-questions.svg) · [Verbatim examples](results/matched-examples.csv) · [Answer-format sensitivity](results/semantic-check.json)

## Reproduce locally

Run from this directory. The following commands use Python's standard library and the deposited ledgers. `verify` checks the digest, frozen schedule, displayed and canonical positions, and coverage. `analyze.py` rebuilds the four analysis tables. The optional figure uses Matplotlib and can be redrawn with `python3 -B -I figure.py`.

```sh
python3 -B -I -S design.py check
python3 -B -I -S live.py verify
python3 -B -I -S analyze.py
python3 -B -I -S semantic_check.py
```

The live runner reserves each slot before the HTTP request in a private SQLite journal. With a new journal and an unsealed results destination, `live.py generate` uses an existing `OPENAI_API_KEY` and includes the two canaries in the finite schedule. A sealed study replays verification. The public projection contains the response text and decoded choice for eligible replies. Its coverage records provider-reported tokens, the historical rate-card estimate and unresolved items. [Coverage](results/coverage.json) · [Observation ledger](results/observations.csv)
