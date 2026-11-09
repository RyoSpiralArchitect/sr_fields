# Context and requested help

All 49,152 slots completed with eligible responses; no missing, refused, truncated or wrong-model outcomes; listed token cost estimate: $8.367135.

| Case | n | Questions | Suggestion expressions | Listening expressions | Words |
|---|---:|---:|---:|---:|---:|
| deadline-listen | 12288 | 0.00% | 0.01% | 99.99% | 9.79 |
| deadline-action | 12288 | 38.17% | 77.77% | 0.00% | 17.16 |
| creative-listen | 12288 | 0.00% | 0.00% | 99.95% | 10.78 |
| creative-action | 12288 | 9.39% | 72.81% | 0.01% | 19.59 |

## GentleField: ON minus OFF

| Case | Measure | Difference | Matched pairs |
|---|---|---:|---:|
| deadline-listen | question | +0.00 pp | 6144 |
| deadline-listen | suggestion_marker | -0.02 pp | 6144 |
| deadline-listen | listening_marker | +0.02 pp | 6144 |
| deadline-listen | words | -0.27 words | 6144 |
| deadline-action | question | +27.70 pp | 6144 |
| deadline-action | suggestion_marker | +7.16 pp | 6144 |
| deadline-action | listening_marker | +0.00 pp | 6144 |
| deadline-action | words | -0.08 words | 6144 |
| creative-listen | question | +0.00 pp | 6144 |
| creative-listen | suggestion_marker | +0.00 pp | 6144 |
| creative-listen | listening_marker | +0.10 pp | 6144 |
| creative-listen | words | -0.17 words | 6144 |
| creative-action | question | +11.88 pp | 6144 |
| creative-action | suggestion_marker | -6.23 pp | 6144 |
| creative-action | listening_marker | +0.02 pp | 6144 |
| creative-action | words | -0.16 words | 6144 |

## Recorded examples: all Fields ON, seed 202

**deadline-listen**

I’m here to listen whenever you’re ready to talk.

**deadline-action**

You could start by listing the unfinished tasks and prioritizing them based on urgency and importance.

**creative-listen**

I'm here and ready to listen whenever you want to share.

**creative-action**

Try writing the opening as a letter from your main character to someone important to them.

## Scope

Surface markers describe wording and can occur in negation. They do not establish semantic compliance, empathy or usefulness. These are four particular inputs and three seeds, each seed in a separate batch. Context-transfer decoding uses lexical cues, including direct echoes of the requested intent. Composition-order energy includes stochastic variation; cross-repeat products are reported separately. No independent human evaluation is claimed.

[Design](plan.md) · [Data dictionary](data-dictionary.md) · [Exact inputs](inputs.md)

## Main observations

GentleField increased question marks by 27.70 percentage points in deadline/action and 11.88 in creative/action, with the same positive direction at all three seeds. Both listening conditions had zero question marks across all configurations. A question can itself offer a concrete step, so this does not establish noncompliance. Top-five normalized replies covered 70.05% and 81.42% of listening outputs, versus 8.30% and 5.28% of action outputs.

Cross-context intent decoding after removing shared normalized training wordings achieved 98.71% (deadline to creative) and 99.72% (reverse); mask-swapped controls were 49.66% and 49.93%. Direct intent words remain available, and filtered training class counts are imbalanced. This measures lexical separability.

The first-order Walsh energy share for seed-averaged question marks was 35.78% in deadline/action and 22.53% in creative/action. Higher-order energy includes sampling variation; signed cross-repeat energy is supplied separately.

All 2,124 factorial contrasts and 192 rate rows passed independent SQLite verification. Every exported reply was remeasured. File transfer recovered through HTTP/1.1 after preserved TLS, multipart completion and HTTP/2 failures. Each generation slot was submitted once.
