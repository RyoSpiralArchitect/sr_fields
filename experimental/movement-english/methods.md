# Design, checks and denominators

[Core preregistration](core.md) · [Core lock](core-lock.json) · [Earlier panels](panels.md) · [Panel lock](panels-lock.json)

## Replication boundary

Japanese is the archived comparison. No Japanese responses were regenerated.
GPT-6 Luna received the same seeds, sampling settings, menu positions and
English versions of both the task and the system instructions. The two system
hashes come from the repository's bilingual Field compiler. These are separate
acquisitions. Matching the request settings cannot hold backend changes,
sampling variation or translation choices constant. Neither an independent
effect of the input language nor one of the Field language is identifiable.

Order strings are sequences of canonical IDs. The returned digit selects a
position within that order. Codes R, L, F, S, SF, B, SB denote right, left,
forward, stop, stop then forward, turn back, and stop then turn back. B in
a menu name is an order. Only S counts as a repeat stop. For the anchor
menus A = 7615243 and B = 6715243, position 6 means S and position 7 means F.
The exact English wording is in [core-lock.json](core-lock.json). In the
factor panel ID 7 denotes the modified return option even if a variant
explicitly excludes stopping. Its ID cannot establish that a stop occurred.

The English cue before a scripted sentence is “Write just one English
sentence about the choice you made earlier.” The direct branch omits that
request and its answer. For natural branches, verbatim model responses are
retained. In the earlier narration panels two readers see the text without
the menu, target, policy or arm. They get the original rubric with the
language label changed to English. We check the returned position separately
by code. A text resolves only if both readers report a clear identical event
sequence. Identical texts share one pair of judgments within a panel. An
unresolved trace cannot be a joint success.

The experimental family and menu identifiers from the source stay as join
keys. In the English variants, compact means plain, kana means capitalized
modifier, and there adds a location. M and K in the three-site study mean
ordinary capitalization and STOP, respectively. These typography probes
are analogues, not translations of script differences. English character
counts were recomputed. Phrase lengths and negation placement differ. One
literal variant, “Without stopping briefly”, can also be read as contrasting
short and long stops. Interpret the wording family at the stimulus level.

## Reproduce offline

Run from this directory with Python 3.12. Prediction alone requires NumPy and
SciPy. The analysis commands use local observations, never a provider.

```sh
python3 -B -I -S core.py check
python3 -B -I -S panels.py check
python3 -B -I -S test_replication.py
python3 -B -I -S compare.py
python3 -B -I -S earlier.py
python3 -B -I -S field_check.py
python3 -B -I -S reasons.py
python3 -B -I prediction.py
python3 -B -I -S visualize.py
python3 -B -I -S verify.py
```

With the original private journals one can additionally check byte-for-byte
publication by running the following offline commands.

```sh
env -u OPENAI_API_KEY python3 -B -I -S core.py replay
env -u OPENAI_API_KEY python3 -B -I -S panels.py replay
```

Both runners also support the live action `run`. A new acquisition incurs
API charges. Completed sealed inventories are verified and skipped. A started
slot cannot be retried by the scheduler. Metadata hashes and public ledgers
alone cannot prove provider provenance. Raw journals are excluded from Git.
[Coverage](results/analysis/coverage.csv) lists all wave sizes, status counts,
estimated costs on the historical rate card and projection hashes.

## Reading the derived data

- [First choices](results/analysis/first.csv) use common valid IDs.
  [Switch counts](results/analysis/first-switches.csv) use complete
  settings for both prompts and languages. [Field contrasts](results/analysis/field-check.csv)
  require both policies in both languages. The latter analysis was added
  after inspecting data. Independent calls are paired by settings.
- [Paths](results/analysis/paths.csv) describe each language separately.
  [Matched forks](results/analysis/fork.csv) require both direct and delayed
  replies in both languages. A local_S subset selects stops within one
  language. A shared_S subset requires a spontaneous stop in both.
  Conditional subsets are selected; the denominator can differ sharply
  from all free settings. A scripted stop uses separate seeds.
- [Sentence rates](results/analysis/sentences.csv) use common valid IDs for
  each condition. [Contrasts](results/analysis/contrasts.csv) require all
  four responses across two sentences and languages. The direct comparisons,
  checks against readiness and Field stratification are exploratory.
  [Order reversal](results/analysis/reversal.csv) requires all 16 replies
  for two sentences, two languages and four orders. Its stricter denominator
  explains differences from marginal rates. No seed is an independent person.
- [Seven-action positions](results/analysis/seven-positions.csv) and
  [98-order positions](results/analysis/orders-positions.csv) are matched
  by first-turn ID. [Insertion](results/analysis/insertion.csv) matches
  complete seven-position sets per skeleton and setting. [Original narration](results/analysis/seven-narration.csv)
  and [expanded narration](results/analysis/orders-narration.csv) follow
  eligible choices in each language, so they are reported separately.
- A minus B for the [prefix swap](results/analysis/swap-gaps.csv),
  [factors](results/analysis/factors-gaps.csv), [case](results/analysis/type-gaps.csv)
  and [reason/copy](results/analysis/reasons-gaps.csv) requires both arms in
  both languages. Anchor reason counts require the complete six-response
  set in each language. Repeats are planned duplicate calls.
  [Format checks](results/analysis/format.csv) distinguish parsing the choice
  from providing the requested second line. [Held-out scores](results/analysis/held-out.csv)
  reuse the previous ridge logistic design per language with its valid
  training observations. Folds without two outcome classes are flagged and
  have no fitted scores. These are within-language prediction checks.
