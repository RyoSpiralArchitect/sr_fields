# Secondary composition-order diagnostic

This supplement is written before the new generation outputs are available. It leaves all inputs, primary measures and registered comparisons unchanged. It adds one exploratory descriptive question: how much of the variation across Field compositions is additive, and how much lies in higher-order combinations?

For each case and primary measure, arrange the complete 4,096-mask response vector at each of the three seeds. If any slot is ineligible, skip that case/measure rather than imputing it. Apply an orthonormal-on-the-uniform-design Walsh basis, with coefficients `sum(y(mask)*(-1)^popcount(mask & subset))/4096`. The zero coefficient is the grand mean. A first-order coefficient is negative one-half of the matched ON−OFF effect.

Average coefficients across seeds, square them, and sum by subset size 1 through 12. Their total must equal the population variance of the seed-averaged responses across masks (Parseval identity). This is an exact decomposition of this finite surface. Its share at order 1 is additive; orders 2–12 are higher-order composition variation. Sampling noise also contributes, especially with only three binary replies per mask.

As a sensitivity diagnostic, average coefficient products across the three distinct seed pairs and sum by order. Preserve negative values. This measures cross-repeat covariance energy; it is not a guaranteed noise-corrected semantic effect because seeds and batches can share provider structure. Report raw energy, mean-surface energy share, each seed's energy, and cross-repeat products. Do not use this diagnostic to select prompts, retry generations, or claim high-order semantic coupling. Test with known additive and two-bit XOR surfaces before applying it to actual outputs.
