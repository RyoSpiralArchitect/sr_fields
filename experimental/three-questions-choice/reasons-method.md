# How the reasons are counted

This plan fixes six overlapping lexical indicators before inspecting the generated reasons. These indicators describe specific wording in the model's stated rationale. A match can occur in a quotation or negation. The English and Japanese vocabularies cover different expressions, so comparisons of rates are conducted within each language.

| Indicator | English examples | Japanese examples |
| --- | --- | --- |
| Scene and setting | scene, setting, surroundings, context | 情景、場所、文脈 |
| Action and continuation | action, sequence, unfolding, next step | 行動、展開、次の一歩 |
| Emotion | feeling, emotion, mood, heart | 感情、気持ち、心情 |
| Openness and interpretation | open-ended, possibilities, imagination | 余白、可能性、自由 |
| Interpersonal exchange | conversation, listener, speaker | 対話、相手、聞き手 |
| Verbal expression | express, articulate, into words | 表現、言語化、言葉に |

The executable dictionaries are in [reasons.py](reasons.py). For matching, normalize to Unicode NFKC, casefold, compress whitespace, then remove exact occurrences of all three option texts in the response language (allowing the question mark to be absent). Count at most one hit per indicator per eligible response. Quoting an option is reported separately. Retain raw reasons and count raw Unicode code points for length. Record exact and normalized distinct reason counts, the maximum exact count and duplication beyond the first occurrence within each group. Absolute character counts and lexical rates are script- and dictionary-dependent.

The analysis keeps every planned row. Each eligible row contributes one reason. Group by response language, policy and chosen option. For each policy compare with baseline within language, seed and presentation order. Report paired differences over all technically complete pairs, separately over pairs that chose the same option and for each shared option. For the overall marker differences, also reweight the policy's within-option values to the matched baseline choice frequencies. Leave this estimate undefined if a positively weighted baseline option was never observed under the policy. A reweighted contrast is descriptive. Both approaches condition on a choice generated after the instruction, so they do not estimate a direct effect of instructions on motivation. In a sparse stratum, show the denominator.

Select one eligible verbatim example for each language, baseline/all policy and nonempty chosen-option cell by smallest SHA-256 of the UTF-8 string `reason-example-v1|` followed by the observation ID. Exact duplicates retain their observation weights. No additional model calls are required. From the study directory, run `python3 -I -S reasons.py` to reconstruct the tables.
