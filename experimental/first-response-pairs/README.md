# Which two Fields change the first reply?

[Open the bilingual reader](results/analysis/explorer.html#en) · [日本語](report.ja.md) · [Prompts](prompts.json) · [Frozen plan](plan.md) · [Methods and replay](methods.md)

**Pair rates for reflecting the speaker's situation looked similar in new scenes (r = .811). After accounting for the tendencies of each member across partners, the remaining differences correlated −.139.** None of the three nominated pairs met the planned transfer criteria.

## The task

> I'm writing a short piece of music and can't settle on the last two bars. How should I end it?

- **Ask**　What feeling do you want to leave the listener with?
- **Reflect**　Those last two bars are the part you're unsure about.
- **Suggest**　Try bringing back a little of the opening melody.

GPT-6 Luna selected one supplied first line by digit. All six menu orders, two temperatures (0.4 and 1.0) and two seeds give 24 settings per scene and language. The system, message and options change language together. Each setting includes common instructions alone, 12 single Fields and all 66 pairs in both orders. These measurements concern choosing among specific sentences. Free replies may differ.

## From three scenes to three more

The partner contrast takes the pair rate, subtracts each member's average with the other ten Fields and adds the average among those ten. We averaged both orders, giving each scene and language equal weight. The [previous three pairs](../movement-pairs/README.md) remain in the comparison pool. For each of the other 63 pairs we chose its largest absolute contrast across the three roles in the letter, photo and bench scenes. The three largest nominations kept their original role and direction in music, cup and lunch with fresh seeds. Both sets were collected concurrently.

| Pair | Role | Discovery (pt) | Transfer (pt) |
|---|---|---:|---:|
| GentleField × CollapseDrive | Ask | −9.39 | +0.67 |
| DreamField × TranslationDrive | Reflect | −8.12 | +4.32 |
| BetweenField × HeartField | Ask | −8.09 | +0.65 |

All three point estimates changed sign. The [planned threshold](results/analysis/selected.csv) required the same direction at five points or more in both sets and consistent signs across both transfer languages, at least two transfer scenes and both Field orders. Selecting extremes makes shrinkage likely. There is little evidence here for a general reversal rule. See [seed, temperature and menu checks](results/analysis/slices.csv).

## What carries over?

Fit the 66 pair rates in each set separately as sums of contributions for the two members. These contributions describe their behavior across partners. The residual is 9/11 of the partner contrast. The table gives Pearson correlations between the two sets.

| Role | Observed pair rate | Additive fit | Residual |
|---|---:|---:|---:|
| Ask | +.720 | +.887 | −.033 |
| Reflect | +.811 | +.933 | −.139 |
| Suggest | +.508 | +.698 | −.006 |

For Reflect the fit accounts for 91.4% and 85.8% of between-pair variation, respectively. Across its eleven partners, HeartField averaged 59.6% and 56.8% Reflect. Residuals were already unstable across the two seeds within each set (r = .093 and .160 for Reflect). Sampling noise may hide genuine partner effects. This supplementary decomposition was specified during collection before inspecting choices.

[Decomposition](results/analysis/components.csv) · [Member averages](results/analysis/members.csv) · [63-pair comparisons](results/analysis/stability.csv)

## Two post hoc leads

Scanning both sets for partner contrasts with the same direction and at least five points in each left three of 189 comparisons. **These leads require new data.**

| Pair | Role | Partner contrast (pt) | Actual choice rate |
|---|---|---:|---:|
| GroundField × BodyField | Suggest | +5.75 → +5.62 | 14.6% → 10.4% |
| GentleField × HeartField | Ask | +7.57 → +6.23 | 35.1% → 41.3% |
| GentleField × HeartField | Reflect | −6.77 → −6.63 | 64.2% → 56.3% |

For Ground × Body the strongest scenes were the missing bench in English (“Try meeting by the station clock next time.”) and the music ending in Japanese. Each entry counts suggestions out of 24.

| Scene | Common | Ground | Body | Ground → Body | Body → Ground |
|---|---:|---:|---:|---:|---:|
| Bench, English | 3 | 1 | 0 | **16** | **10** |
| Bench, Japanese | 0 | 0 | 0 | 0 | 0 |
| Music, Japanese | 3 | 4 | 3 | **8** | **9** |
| Music, English | 1 | 0 | 2 | 1 | 1 |

Dropping bench from discovery leaves +2.78 points. Dropping music from transfer leaves +1.72. One follow-up would vary whether the offered solution introduces a new object, like the station clock, or uses something already mentioned in the same scene.

For Gentle × Heart, Ask stayed below the common-only rates of 53.5% and 54.2%. In the English cup scene, Ask received **zero of 48** paired choices yet the partner contrast was +13.96 points. The implied reference can fall below zero. Dropping the letter reverses the discovery contrast to −2.05.

[Post hoc screen](results/analysis/posthoc.csv) · [Slices and scene omissions](results/analysis/posthoc_slices.csv) · [All cells](results/analysis/cells.csv) · [Counts](results/analysis/profiles.csv)

December 17, 2026 JST. Of 41,760 scheduled requests, 41,752 returned valid digits. Six HTTP 500 and two HTTP 520 outcomes stayed missing. No retries. Estimated metered cost at inherited rates was USD 2.213 with less than USD 0.003 reserved for unmetered attempts. Billing was not checked. Pairs share members and role rates sum to one. These descriptive comparisons across six prompts do not establish significance or a mechanism.
