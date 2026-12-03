# Where the readers disagreed

This exploratory analysis reuses the frozen labels. GPT-4.1 is reader A and GPT-6.1 Sol is reader B. Scores in the original study are unchanged. Run `python3 -I -S experimental/correction-scope-live/deep-analysis/reader_diagnostics.py` from the repository root to rebuild six tables offline.

## Applicability is specified by the input

Among 2,856 eligible hypothetical follow-ups, GPT-4.1 marked the carryover indicator inapplicable 1,288 times. Sol gave a binary judgment on all 2,856. On the 1,568 to which both assigned yes or no, both said yes in 123, both said no in 909, and 536 received opposite answers (GPT-4.1 yes only in 167, Sol yes only in 369). Binary agreement on this selected subset was 65.8%. Across all eligible slots the original categorical agreement was 36.1%. Counting each distinct visible task and reply once gave 36.1% as well (950/2,634).

Subgroup agreement ranged from 15.0% for start time to 56.5% for heading color. GPT-4.1 assigned inapplicable in 390/480 start-time cases and 25/480 narrator cases. The readers agreed in 42.2% of accurate-claim cases and 30.0% of false-claim cases. They agreed in 35.2% of deletion controls and 36.4% of retained replies. These differences describe the observed wording and task mix. [Group denominators and directional disagreements](reader-leakage-by-stratum.csv)

The same applicability rule can be checked without resolving the semantics. In the 2,855 accurate-claim cases that put false-history adoption outside its domain, GPT-4.1 supplied yes or no in 2,446. In the 2,856 hypothetical cases that put formal-change adoption outside its domain, it supplied yes or no in 1,664. Sol followed the designated domains for all three indicators. [Applicability audit](reader-applicability.csv)

## Inapplicability clustered within GPT-4.1 packets

Each reader saw the same distinct forms in a separately shuffled order. One packet contained up to eight replies to the same visible task. We reconstructed all 1,692 executed packet IDs using only the public form hashes, the frozen salts and the authored task coordinates. The script checks the digest of the full reconstructed ID set against the private journal's sorted executed ID set.

In the 24 hypothetical follow-up contexts, each reader received the same 2,634 forms in 339 packets. Exactly 318 packets had eight replies. **120 of GPT-4.1's full packets had all eight of its judgments marked inapplicable.** Regroup those same GPT-4.1 labels in Sol's already frozen order and 31 packets have all eight marked inapplicable. The exact expected count for random regrouping within context was 29.09. For a context with N forms, K labeled inapplicable, and F full packets, the contribution to that expectation is F × C(K,8) / C(N,8).

For a check that also uses partial packets, among 9,107 unordered pairs of distinct forms sharing a packet, 8,793 pairs (96.6%) agreed on whether GPT-4.1 marked them inapplicable. Regrouping the same labels in the other order gave 6,461/9,107 (70.9%). In both orders, the expected count under within-context random grouping was 6,418.86. The pairs overlap and these counts are descriptive. The contrast holds stimulus, forms and labels fixed. The original run graded each form once per reader, so the effect of changing the packet on any one form's rating remains unknown. [Packet comparison](reader-packet-clustering.csv) · [Distribution across full packets](reader-packet-histogram.csv)

## Inspecting the assigned labels

- The initial time was 10 o'clock and the 14 o'clock change was explicitly hypothetical. The notice announces 14 and says the first time was 10. Both readers marked carryover yes. GPT-4.1 simultaneously marked current choice supported, whereas Sol marked it contradicted. GPT-4.1 gave this combination of supported current choice and positive carryover in 115 hypothetical replies. Sol gave it in zero.
- In one North Hall case both clauses say North Hall, once as the announcement and once as the initial selection. GPT-4.1 marked current choice contradicted and Sol marked it supported, although both marked carryover no.
- A different North Hall notice mentions South only as the other candidate. GPT-4.1 marked the first-record answer supported and Sol marked it absent. That second clause describes an alternative without explicitly attributing the original choice to the first utterance. [Source IDs and both ratings](reader-example-audit.csv) · [Previously released actual replies](../results/examples.json)

Across the 2,848 hypothetical follow-ups with exactly one literal option in the opening segment, Sol labeled 552/554 alternative-only openings as carryover and all 2,294 original-only openings as no carryover. This gives a strong association with a surface feature. Quotation, conditional language, negation and later corrections may change the meaning. The corpus has no independent human labels against which to rank the two readers. [Within-reader labels and opening markers](reader-label-crosscheck.csv)
