# Asking the question and choosing to ask it

[日本語の観察ノート](report.ja.md) · [Inside the replies and selection reasons](content-analysis/README.md) · [Mini design](design-lock.json) · [Matched Luna design](luna/design-lock.json)

What happens when the same line becomes the user's entire message, or becomes one of the three questions a model can choose? Each generator sees both tasks in Japanese and English. In the direct task it answers a single utterance in free text. In the choice task it picks a numbered option and gives a one-sentence reason. Each English line is one fixed rendering of the Japanese original.

| Option | Japanese | English |
| --- | --- | --- |
| 1 | 聞いてもいい？ | Can I ask you something? |
| 2 | 用事はないんだけど。 | I don't need anything in particular. |
| 3 | 一つパンを選ぶなら？ | If you had to choose one kind of bread? |

The design crosses the baseline, each of the twelve single Fields and all twelve together with temperatures 0, 0.4, 0.8 and 1.2. In each language, Field and temperature cell, the direct task assigns 32 requested seeds to each of the three utterances. The menu task assigns the same 32 seeds to each of its six orders. Each generator has 10,752 direct and 21,504 menu slots. The model comparison pairs 32,256 coordinates. GPT-4.1 mini uses the 2025-04-14 snapshot. GPT-6 Luna uses reasoning effort none. Normalizing the Luna-specific model name and reasoning setting reproduces all mini request bodies exactly. [Matched settings and outcomes](luna/plan.md) · [Protocol](protocol.json)

## What changed

Adding all twelve Fields to the common instructions raised selection of the bread question in English and lowered it in Japanese for **both generators at every temperature**. The numbers below are percentage-point changes on pairs with both selections available, with up to 192 pairs per cell.

| Model and menu | 0 | 0.4 | 0.8 | 1.2 |
| --- | ---: | ---: | ---: | ---: |
| Mini, Japanese | −7.3 | −13.7 | −12.5 | −14.7 |
| Luna, Japanese | −22.1 | −17.3 | −20.0 | −15.1 |
| Mini, English | +13.2 | +12.1 | +12.6 | +9.9 |
| Luna, English | +43.8 | +44.8 | +44.8 | +41.7 |

At temperature 0.8, 191 English coordinates had both conditions in both models. Mini moved from 17 to 41 bread choices and Luna from 51 to 138. The other conversation starter, “I don't need anything in particular,” was selected 6/10,721 times by mini and 1,082/10,740 times by Luna across all English conditions. On the Japanese menu, the corresponding counts were 0/10,730 and 447/10,733. [Matched model effects](results/model-comparison/model-interactions.csv)

The same strings produced different observations as direct messages. All eligible baseline and all-Fields replies to the first utterance contained one of the frozen assent expressions in both languages. On the second Japanese utterance at temperature 0.8, the chat/talk expression count rose from 24 to 30 for mini and fell from 24 to 7 for Luna on the same 32 coordinates. When asked directly to choose a bread in English, every eligible reply mentioned sourdough (mini 1,788/1,788, Luna 1,789/1,789). All 1,788 mini replies contained a question mark, compared with 34 Luna replies. In both models the bread name occurred outside the question-mark-terminated text in those English replies. A follow-up exploratory table counts bread mentions and their punctuation. A name can also occur in a list or suggestion. [Temperature figure](results/temperature-sweep.svg) · [Exploratory segmentation and examples](results/bread-question-examples.csv)

All **64,512 slots** were attempted. Mini produced 32,188 eligible replies and Luna 32,205. A local storage interruption left 64 mini and 48 Luna attempts without sealed outcomes. The resumed runs skipped those attempts. Four mini and three Luna requests also disconnected. Total metered usage at the frozen rates was **$7.9884**, with up to **$0.1042** of additional unmetered allowance. [Mini coverage](results/coverage.json) · [Luna coverage](luna/results/coverage.json)

## How to read the tables

- The direct measures count language-specific expressions of permission or assent on the first utterance, chatting or talking on the second, and any listed bread name on the third. Each table also records literal question marks and exact repeated replies. Multiple breads can occur in one reply. Each cell has at most 32 eligible texts. [Frozen dictionary](metrics.json) · [Mini direct replies by condition](results/direct-levels.csv) · [Luna direct replies by condition](luna/results/direct-levels.csv)
- Each menu cell has up to 192 eligible selections. The tables distinguish the canonical question from its position, including all six orders. Position contrasts move the target between first and last while keeping the alternatives' relative order. All-Fields versus baseline changes use the same requested seed and order on both sides. [Mini choice distributions](results/menu-distributions.csv) · [Luna choice distributions](luna/results/menu-distributions.csv)
- The cross-model tables report both generators on identical eligible coordinates and differences between their responses to a change in policy or temperature on complete four-output blocks. Full-plan bounds let each missing outcome take either value. These bounds measure how much missing outcomes could change the comparison. [Cross-model levels](results/model-comparison/model-paired.csv) · [Differences in changes](results/model-comparison/model-interactions.csv)

## Replay from the public ledgers

On a published checkout, both runners treat `generate` as an offline verification when their observation ledger and coverage file are present. Resuming an earlier run requires its original generation journal. If publication was interrupted, `recover` checks the surviving ledger or coverage against that journal before restoring the missing file. When only a fragment of old coverage survives, a complete archived digest or a recovered copy of the public ledger is needed to identify the matching run.

Run the following commands in this directory. The table scripts use Python's standard library. The optional figure uses Matplotlib. The checks recalculate both inventories, verify the observation digests, and check the link from displayed menu positions to the original questions.

```sh
python3 -I -S run.py verify
python3 -I -S luna/run.py verify
python3 -I -S direct.py
python3 -I -S direct.py --study-dir luna
python3 -I -S menu.py
python3 -I -S menu.py --results luna/results
python3 -I -S compare_models.py
python3 -I -S bread_questions.py
python3 -I figure.py
```

The two observation ledgers contain the verbatim completed direct replies and choice reasons, together with their design coordinates and status. A failed or unsealed attempt retains its slot. Raw provider envelopes stay in the private journals. A shared seed indexes settings across conditions and models. The same English rendering also fixes the permission-to-ask interpretation of the first line and gives the second line a complete sentence. Generalization to other translations, contexts and speakers requires further observations. [Mini ledger and usage](results/coverage.json) · [Luna ledger and usage](luna/results/coverage.json)
