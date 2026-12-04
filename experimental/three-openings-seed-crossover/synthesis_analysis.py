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


def marker_agreement(cells, summary):
    """Cross historical and repeat marker states on the exact seed-comparable set."""
    totals = defaultdict(Counter)
    for (cohort, _, temp, _, arm, measure), seeds in cells.items():
        if measure != "question_content_marker":
            continue
        for t in (temp, "all"):
            counts = totals[cohort, arm, t]
            if len(seeds) < 2:
                continue
            for seed, (old, repeat) in seeds.items():
                counts["same", old, repeat] += 1
                # Each repeat contributes one unit across its eligible historical peers.
                weight = Fraction(1, len(seeds) - 1)
                for peer, (peer_old, _) in seeds.items():
                    if peer != seed:
                        counts["other", peer_old, repeat] += weight
    table = []
    for r in summary:
        if r["measure"] != "question_content_marker":
            continue
        cohort, arm, temp = r["cohort"], r["arm"], r["temperature"]
        c = totals[cohort, arm, temp]
        n = r["eligible_coordinates"]
        historical_positive = c["same", "1", "0"] + c["same", "1", "1"]
        repeat_positive = c["same", "0", "1"] + c["same", "1", "1"]
        row = dict(cohort=cohort, arm=arm, temperature=temp, eligible_coordinates=n,
                   historical_positive=historical_positive, repeat_positive=repeat_positive)
        for k, expected in (("same", r["eligible_same_seed_matches"]),
                            ("other", Fraction(r["other_matches_weighted"]))):
            states = {(h, m): c[k, h, m] for h in ("0", "1") for m in ("0", "1")}
            if (sum(states.values()) != n or states["1", "1"] + states["0", "0"] != expected or
                    states["1", "0"] + states["1", "1"] != historical_positive or
                    states["0", "1"] + states["1", "1"] != repeat_positive):
                raise ValueError(f"Marker margins disagree with the paired table at {cohort}, {arm}, {temp}")
            for (h, m), count in states.items():
                field = "same_count" if k == "same" else "other_weighted"
                row[f"{field}_historical{h}_repeat{m}"] = str(count)
        table.append(row)
    return table


if __name__ == "__main__":
    cells = read_common()
    summary = summarize(cells)
    analyze.write_csv(HERE / "results" / "synthesis-seed-wording.csv", summary)
    analyze.write_csv(HERE / "results" / "synthesis-marker-agreement.csv", marker_agreement(cells, summary))
    endpoints = [r for r in summarize(matched_extremes(cells)) if r["temperature"] != "all"]
    analyze.write_csv(HERE / "results" / "synthesis-matched-temperatures.csv", endpoints)
