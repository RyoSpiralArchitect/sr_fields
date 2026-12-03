# Inside the replies and the reasons for choosing

[日本語の分析ノート](report.ja.md) · [Original sweep and English prompts](../README.md) · [Follow-up on paraphrased replies with the ask option held last](role-order/README.md)

Across 64,393 eligible outputs from GPT-4.1 mini and GPT-6 Luna, three distinctions emerge when the replies are read alongside their menu rationales.

- Every English direct bread reply mentioned sourdough. A listed phrase handing the question back to the addressee ended 1,740/1,788 mini replies and 22/1,789 Luna replies. Among 1,057 matched menus where both picked bread, a listed word such as *fun* appeared in 876 Luna-only pairs, one mini-only pair and four pairs for both. For *interesting* or *engaging*, 745 mini reasons and 257 Luna reasons matched in these same 1,057 pairs. [Bread findings and examples](bread.md)
- When Luna selected the English no-errand line, 621/1,082 reasons used a fixed first-person restatement. Japanese reasons included permission to make contact without an errand in 121/447 selections. Keeping the no-errand line in the middle while reversing its neighbors changed the number of selections from 13 to 380 in Japanese and from 40 to 880 in English across 1,784 and 1,789 matched menus respectively. [No-errand findings and examples](no-errand.md)
- Under all twelve Fields, asking what specifically the English speaker wants to ask became less frequent in mini and more frequent in Luna at every temperature. Pooled over 128 matched direct prompts, the common-instructions and all-Fields counts were 113 and 71 for mini, 3 and 113 for Luna. The full-text cross-check found a reply that also occupied the menu reason slot in Japanese. [Permission findings](permission.md) · [Exact text and order](results/cross-task-matches.csv)

## Reproduce the tables

Run in this directory with Python 3. Each script checks both archived observation hashes, completed menu positions and original coverage. No API credentials are required. The original ledger verifiers also check the full planned inventory. [Design and ledger verification](../README.md)

```sh
python3 -I -S bread.py
python3 -I -S no_errand.py
python3 -I -S permission.py
python3 -I -S text_reuse.py
```

The optional [English follow-up figure](results/permission-followup.svg) can be rebuilt with Matplotlib using `python3 -I permission_figure.py` after the permission tables.

The lexical tags are exploratory rules for the fixed prompts and renderings. The three notes specify the tag definitions, which can overlap, how examples were drawn, and which rows are matched. The text-reuse check compares the full archived reply verbatim within the same model, language and canonical option, including punctuation and whitespace. Several menu orders can share a direct-reply coordinate. A zero selection count leaves the content rate undefined.
