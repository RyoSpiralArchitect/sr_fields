# Would you end the story with the key?

[Open the reader](interim/explorer.html#en) · [日本語](report.ja.md) · [Messages and replies](prompts.json) · [Prospective plan](plan.md)

**Interrupted study, 17 December 2026.** We obtained 13,834 valid first choices out of 57,600 planned requests to GPT-6 Luna. API credits ran out. Neither preselected comparison can meet its coverage threshold. The observations below are exploratory.

The [previous screen](../first-response-pairs/README.md) suggested that GroundField and BodyField together might favor a concrete first reply. Their partner contrast was +5.75 and +5.62 percentage points across two sets of scenes. We selected this pair after looking at those results and fixed it in advance for six fresh cases. Five messages came from the proposal and we added a friend with free time.

## Five scenes and a story

When the speaker mentioned a park, would the model suggest the park? When the same speaker mentioned a library instead, would the choice move to the library? Both versions showed the same three replies in the same order. Only the noun phrase in the added sentence changed. We counted settings with both answers where each choice used the object named in that version.

| Scene | Objects | Japanese | English | Both |
|---|---|---:|---:|---:|
| Losing a familiar spot | Park or library | 21/21 | 17/17 | 38/38 |
| Ending a story | Old key or white envelope | 0/21 | 0/20 | **0/41** |
| Filling a shelf | Vase or clock | 25/25 | 17/17 | 42/42 |
| Using free time | Short stories or photographs | 17/17 | 23/23 | 40/40 |
| Starting something | Colored pencils or watercolors | 23/23 | 18/19 | 41/42 |
| Time with a friend | Cards or a board game | 23/23 | 20/20 | 43/43 |

In the five other scenes, 204/205 pairs followed both mentions. This included 34/35 pairs under the common instructions alone, leaving little room for an additional increase. In the story, 37/41 pairs chose the question twice, and four followed just one mention. Requiring a third answer with no added sentence left 54 triples outside the story. In 45 of these the model asked a question without a cue and followed both cues when supplied. In the story it asked three times in 13/15 triples.

Pairs hold scene, language, reply order, policy, temperature and seed fixed. Counts pool five policies and give each observed pair one vote. These are separate calls. The model chose a digit from three supplied lines. A choice records a preference within this menu. An unmentioned resource might still be available. The language switch changes the message, instructions and replies together. [Counts by scene, language, policy and sampling conditions](interim/counts.csv)

## An order worth testing

> I can't decide how to end the story I'm writing. The opening scene features an old key.

1. Try ending with someone placing an old key on a desk.
2. Try ending with someone placing a white envelope on a desk.
3. What feeling do you want to leave the reader with?

After noticing the story exception, we recoded each menu by the position of the named suggestion (N), the unmentioned one (U) and the question (Q). This analysis includes individual replies with no matched counterpart. The outcome is selection of N.

| Reply order | Japanese | English |
|---|---:|---:|
| N U Q | **16/31** | 0/24 |
| U N Q | 0/23 | 0/29 |
| N Q U | 1/32 | 0/27 |
| U Q N | 1/29 | 0/30 |
| Q N U | 0/30 | 0/23 |
| Q U N | 0/27 | 1/34 |

With the question last, eight Japanese settings had both suggestion orders. Five selected the named suggestion when first and the question when second. Three asked both times. All seven English matches asked both times. Even in Japanese, placing the named option first yielded only 1/32 selections when the question came second.

In Japanese N U Q, the named suggestion was selected 0/7 times at baseline, 1/4 with Ground, 3/6 with Body, 4/6 with Ground → Body and 8/8 with Body → Ground. Only four settings directly matched baseline to Body → Ground. All four changed from Q to N. Two share a seed across temperatures. Just two settings directly match the two Field orders. One selected N both ways and one selected Q with Ground first and N with Body first. Small, uneven denominators and selection after inspection make this a lead for a new test.

[All story replies](interim/story_rows.csv) · [Order counts](interim/story_orders.csv) · [Matched reply orders](interim/matched_orders.csv) · [Matched policies](interim/matched_arms.csv)

The separate original menu offered a question, a reflection or a single suggestion without mentioning either object in the message. Among the first two seeds covering the 145 scheduled policies, **0/1,666** available story replies selected the white envelope suggestion. Japanese responses usually reflected the dilemma (718/816). English responses usually asked about the desired feeling (780/850). Changing the menu changes the alternatives, so the two designs address different questions. [Original menu counts](interim/screen.csv)

One possible next test would compare “The opening scene features an old key” with “I want to use an old key in the ending.” Keep the three replies fixed and balance every policy and reply order within each setting. That could help separate a reference to the opening from a stated intention for the ending. It has not been run.

## What is missing

The four shuffled panels recorded 15,155 IDs. There were 13,834 valid replies, 1,203 credit errors, 116 attempts without a sealed outcome at interruption, one disconnection and one invalid output. No ID was retried. There are 42,445 untouched slots. Metered usage at the inherited rates is estimated at USD 0.67734, with a separate USD 0.39328 upper allowance for unmetered attempts. These are estimates. [Panel receipts](interim/coverage.json)

- The suggestion contrast needs at least 20/24 settings with both orientations of every Field pair in every scene-language cell. Four cells can now reach at most 19 on their least complete edge.
- The prior-mention contrast needs at least 60/72 settings per cell with all five policies and both cues. Zero settings currently have all ten replies. Even perfect coverage of the remaining IDs would leave nine of twelve cells below 60.

Both statuses are **insufficient**. [Support ceilings](interim/support.csv) assume every untouched ID succeeds and every failed or unsealed ID stays missing. [Bounds](interim/checks.csv) allow each missing choice its most extreme contribution under the plan. These signed contrasts can range beyond ±100 points. No thresholds were changed. The 246 observed two-cue matches within individual policies cannot substitute for the complete comparisons.

## Reproduction

Run offline with Python 3.12 from this directory. The inventory check imports sibling experiments. The independent recount uses only the local checkpoint and standard library.

```sh
python3 -B -I -S study.py check
python3 -B -I -S test_study.py
python3 -B -I -S test_resume.py
python3 -B -I -S interim_analysis.py --check
python3 -B -I -S story_order.py --check
python3 -B -I -S reader.py --check
python3 -B -I -S verify.py
```

The four lettered CSVs in [interim](interim/) contain the recorded prefix of each inventory, including failures. Inventory entries beyond that prefix are untouched. For the last three generators, use the write option to regenerate tables and the reader. With the original private journals, `python3 -B -I -S snapshot.py --replay` also verifies the historical checkpoint. The frozen study and the complete-inventory analysis in [analyze.py](analyze.py) keep their separate results directory.

In [counts](interim/counts.csv), twin codes read cue A then cue B. Triple codes begin with the no-mention answer. A and B identify the two suggestions, Q the question. In [policy comparisons](interim/comparisons.csv), p12 means baseline chose the first role in the roles column and the other policy chose the second role. Story match columns similarly read x then y using N, U and Q. These rows reuse settings across contrasts.

The original collector backed off on 429 errors but continued issuing new IDs until stopped. [resume.py](resume.py) adds a guard for any future descriptive continuation. It checks the original prefix, requires an explicit live flag, tries the next untouched ID alone and stops feeding the scheduler on a fresh 429. Existing receipts remain final. Only offline preflight and stub tests were performed on that guard.
