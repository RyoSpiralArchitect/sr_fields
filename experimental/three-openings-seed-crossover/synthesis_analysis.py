"""Compare same-seed reply repetition with other seeds at the same archived settings."""
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze
from wording import ledger


def read_common():
    results = HERE / "results"
    historical, texts = {}, {}
    for cohort, archive in analyze.ARCHIVES.items():
        historical.update(analyze.load(archive, analyze.SEEDS[cohort], archive=True))
        texts.update(ledger(archive / "observations.csv"))
    all_seeds = (*analyze.SEEDS["pilot"], *analyze.SEEDS["replication"])
    mixed = analyze.load(results, all_seeds, archive=False)
    repeat_text = ledger(results / "observations.csv")
    rows = analyze.merged_coordinates(historical, mixed)
    cells = defaultdict(dict)
    for r in rows:
        if not r["historical_pair"] or not r["mixed_pair"]:
            continue
        cell = (r["cohort"], r["policy"], r["temperature"], r["order"])
        for i, arm in enumerate(analyze.ARMS):
            k = r[f"{arm}_id"]
            cells[(*cell, arm, "verbatim")][r["seed"]] = texts[k], repeat_text[k]
            cells[(*cell, arm, "question_content_marker")][r["seed"]] = r["historical_pair"][i], r["mixed_pair"][i]
    return cells


def matched_extremes(cells):
    selected = {}
    for key, seeds in cells.items():
        cohort, policy, temp, order, arm, measure = key
        if (cohort, measure) != ("replication", "verbatim") or temp not in ("0", "1.2"):
            continue
        other_temp = "1.2" if temp == "0" else "0"
        others = cells.get((cohort, policy, other_temp, order, arm, measure), {})
        shared = {s: v for s, v in seeds.items() if s in others}
        if shared:
            selected[key] = shared
    return selected


def summarize(cells):
    totals = defaultdict(Counter)
    for (cohort, _, temp, _, arm, measure), seeds in cells.items():
        responses = seeds.values()
        size = len(responses)
        historical = Counter(old for old, _ in responses)
        self_hits = sum(old == new for old, new in responses)
        # For each repeat answer, compare against every other eligible historical
        # seed. Divide by cell size minus one so every repeat answer weighs one.
        cross_hits = sum(historical[new] for _, new in responses) - self_hits
        counts = Counter(common_coordinates=size, common_same_seed_matches=self_hits)
        if size > 1:
            counts.update(eligible_coordinates=size, eligible_same_seed_matches=self_hits,
                          different_seed_comparisons=size * (size - 1),
                          different_seed_matches=cross_hits,
                          other_matches_weighted=Fraction(cross_hits, size - 1))
        for t in ("all", temp):
            totals[cohort, arm, measure, t].update(counts)
    table = []
    for (cohort, arm, measure, temp), c in sorted(totals.items()):
        n = c["eligible_coordinates"]
        alternate = c["other_matches_weighted"]
        same = c["eligible_same_seed_matches"]
        table.append(dict(cohort=cohort, arm=arm, measure=measure, temperature=temp,
                          common_coordinates=c["common_coordinates"],
                          common_same_seed_matches=c["common_same_seed_matches"],
                          eligible_coordinates=n, eligible_same_seed_matches=same,
                          different_seed_comparisons=c["different_seed_comparisons"],
                          different_seed_matches=c["different_seed_matches"],
                          other_matches_weighted=str(alternate),
                          same_seed_agreement_pct=analyze.pp(same, n),
                          different_seed_agreement_pct=analyze.pp(float(alternate), n),
                          difference_pp=analyze.pp(float(same - alternate), n)))
    return table


if __name__ == "__main__":
    cells = read_common()
    analyze.write_csv(HERE / "results" / "synthesis-seed-wording.csv", summarize(cells))
    endpoints = [r for r in summarize(matched_extremes(cells)) if r["temperature"] != "all"]
    analyze.write_csv(HERE / "results" / "synthesis-matched-temperatures.csv", endpoints)
