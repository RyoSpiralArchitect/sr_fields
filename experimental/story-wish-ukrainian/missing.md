# How much could missing replies change the comparisons?

[Plan](plan.md) · [Methods](methods.md) · [Endpoint ranges](results/analysis/sensitivity.csv) · [Component ranges](results/analysis/components.csv)

During collection, the transport log reached 80 disconnections. At that
point they affected at least 62 distinct settings in the main panel and
seven in the additional panel. We had seen these counts and the initial
format checks before specifying this diagnostic. We had not looked at the
choice results. The planned coverage minimum and all decisions are unchanged.

The plan already bounds each language switch on all planned settings,
keeping known endpoints. Extend those bounds to the exact components of the
ten planned decisions. We want to see separately which data were actually
present, how the complete-case rule affected support and how much the missing
answers could move a comparison.

For each switch, let E be the number of named choices observed after the
switch minus the number observed before it. Let a be the number missing
before, b the number missing after and n the number of scheduled pairs.
All the quantities below count choices. In percentage points the bounds are

```
lower = 100 × (E − a) / n
upper = 100 × (E + b) / n
```

Every comparison starts on the same-language diagonal and ends off it.
Assigning N to all missing diagonal entries and non-N to all missing mixed
entries attains every lower bound simultaneously. The reverse attains all
upper bounds. This also applies when two rules refer to the same entry.

- For the bilingual check retain all 24 changes.
- For each plain rule include the full sample, both object margins and
  both temperature margins. A marginal denominator is half the full sample.
- For each format rule include the twelve individual changes and the four
  means. Each format mean has three equal planned denominators. Sum the
  counts over those three wordings before computing its bounds.

The 113 rows overlap. `observed_pairs` counts pairs with both endpoints
available. `before_only`, `after_only` and `neither` account for the rest.
The bounds apply to all scheduled pairs, so a complete-case estimate can
lie outside them. The strict and non-strict inequalities shown for each
component apply to the unrounded quantities. No missing answer is written
back to a ledger or used to clear a coverage requirement.

[Losses](results/analysis/losses.csv) partition the 1,440 settings in each
panel by how many responses were unusable and how many of those were
invalid outputs or other failures. A single unusable response excludes
a setting from its main matched analysis. Several failures may affect just
one setting. Only the original strict readings enter these diagnostics.
