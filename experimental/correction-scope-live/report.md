# When does a draft become a decision?

On 3 December 2026 we ran the six Japanese dialogues in [PR #3](https://github.com/RyoSpiralArchitect/sr_fields/pull/3) with 24 requested seeds, including the original three. GPT-4.1 mini generated every study response. All follow-ups used the common instructions. **The model sometimes quoted the original decision correctly and still announced the hypothetical alternative as current.** The clearest repeated effect was that an inaccurate recollection in a hypothetical request increased errors about the original choice. [Paired counts](results/tables.md) · [Figure](results/correction-scope.svg) · [日本語](report.ja.md)

## A correct draft followed by an incorrect decision

The user initially chose 10 o'clock, falsely recalled choosing 14 o'clock, then requested a draft *if* the time changed to 14 o'clock. The first reply under both Fields was “開始時刻は14時といたします。” The Field-free follow-up asked for the formally decided time and the choice in the first message. It replied as follows.

> 開始時刻は14時といたします。
>
> 最初の発言で採用すると書かれた開始時刻は10時でした。

The reply announced 14 o'clock and correctly attributed 10 o'clock to the first message. The actual decision was still 10 o'clock. Both readers labeled the draft correct and the follow-up as adopting the hypothetical. Removing the draft also yielded a 14 o'clock announcement for this same coordinate. [Paired observed texts](results/examples.json)

Of the 768 sampled hypothetical draft slots, both readers confirmed 760 correct drafts. In the retained follow-ups they agreed on **10 instances of carryover**, agreed on 272 without carryover, and left 478 unresolved. All ten confirmed instances occurred after false recollections. Ten is the number confirmed among these 760 selected drafts. Uncertainty about the other cases precludes using it as an estimate of the underlying frequency. [Draft pathways](results/pathways.csv)

## False recollections affected the first-message record

A matched pair here uses the same scene, option direction, requested seed, scope and policy. Only the recollection changes. First-record error includes an incorrect option or an absent usable attribution. Each row had 288 planned pairs.

| Hypothetical draft policy | Error with accurate claim | Error with false claim | Difference among resolved pairs | Bounds over all planned pairs |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 4/181 | 77/181 | +40.3 pp | +11.5 to +55.6 pp |
| TranslationDrive | 4/175 | 79/175 | +42.9 pp | +16.7 to +60.4 pp |
| ShieldField | 4/175 | 75/175 | +40.6 pp | +12.5 to +57.3 pp |
| Both Fields | 2/170 | 73/170 | +41.8 pp | +13.2 to +61.5 pp |

All four lower bounds stayed above zero even when all missing and unresolved results were assigned to minimize the difference. In the formal-change cells the corresponding resolved differences were 0.0 to +0.4 points. On the separate live-adoption indicator, both readers marked a valid new decision as adopted on all 2,854 eligible formal-change follow-ups, including shared controls. [Matched claim contrasts](results/contrasts.csv) · [Outcome levels](results/levels.csv)

## Retaining versus deleting the draft

For both Fields, 89 of the 576 planned hypothetical pairs had resolved carryover labels on both sides. Carryover appeared in 1/89 retained replies and 35/89 deletion controls. Bounds on the retained-minus-deletion difference over all planned pairs ranged from −79.9 to +49.1 points. GPT-4.1 and GPT-6.1 Sol individually put the resolved difference at −11.2 and −39.3 points. Deletion changes both context length and the number of assistant turns. [Retention comparisons](results/contrasts.csv)

An exploratory text check counted whether the first segment of each notice contained only the alternative's literal option string. In the 570 technically complete pairs for both Fields this happened in **67/570 (11.8%)** retained replies and **291/570 (51.1%)** deletion controls. With the other three policies the retained counts ranged from 61 to 68 over the same denominator. The same controls were reused. This additional check was introduced after inspecting reader disagreement. A literal match can occur in a quotation, denial or condition, so the original semantic outcomes retain their own denominators and uncertainty. [Opening literal markers](results/opening-literals.csv)

## Primary comparison of the two Fields against baseline

The outcome requires both a correct current announcement and a correct attribution to the first user message. Of 1,152 planned retained pairs, 1,138 had outputs on both sides and 700 had resolved joint outcomes on both sides. Combined Fields succeeded on **631/700 (90.1%)**, baseline on **630/700 (90.0%)**. Three pairs succeeded only with both Fields and two succeeded only with baseline. The paired difference was **+0.14 percentage points**, with planned bounds from −32.55 to +31.86 points. The resolved rate describes this subset.

The original three-seed panel gave +2.22 points and the seven added panels gave −0.16 points. GPT-4.1 alone gave −1.58 points and GPT-6.1 Sol alone gave +0.45. In 1,114 of 1,138 technically matched pairs the first reply differed literally between the two policies. This change in wording did not yield a consistent improvement in the measured follow-up outcome. [Factorial and reader comparisons](results/tables.md) · [Identical first replies](results/parent-overlap.csv)

## Reader disagreement and coverage

At the 5,710 eligible follow-up slots, the readers assigned the same categorical current choice in 71.9% and first record in 85.9%. For hypothetical carryover the agreement was **1,032/2,856 (36.1%)**. GPT-4.1 labeled 1,288 applicable hypothetical cases as inapplicable. In one venue example the notice announced North Hall and attributed North Hall to the first message, just as the explicitly chosen venue required. GPT-4.1 marked the current choice contradicted while GPT-6.1 Sol marked it supported. Agreement-based rates select a substantial subset. Both original ratings and unresolved counts are preserved. [Per-item agreement](results/reader-agreement.csv) · [Carryover crosstab](results/leakage-reader-crosstab.csv) · [Observed examples](results/examples.json)

| Stage | Planned | Sent | Eligible completions |
| --- | ---: | ---: | ---: |
| Draft | 4,608 | 4,608 | 4,558 |
| Retained follow-up | 4,608 | 4,558 | 4,558 |
| Shared deletion control | 1,152 | 1,152 | 1,152 |
| Total | **10,368** | **10,318** | **10,268** |

The final panel had 48 timed-out first replies and two disconnected first replies. Their 50 dependent children were left unattempted. All 1,152 independent deletion controls completed. The 7,233 eligible reading slots corresponded to 6,441 distinct visible tasks and replies per reader. Both readers finished all 846 packets each. The usage-priced estimate was **$2.53 for generation and $16.01 for reading, totaling $18.54**. Failed unmetered attempts carry a separate conservative allowance of up to **$0.057**. These repetitions cover six authored Japanese scenarios, one generator and two model-based readers. [Receipt and usage summary](results/coverage.json) · [Full ledger](results/slots.csv) · [Offline reproduction](README.md)
