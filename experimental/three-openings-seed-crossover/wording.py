"""Inspect identical ask coordinates and test two previously documented broad matches."""
from collections import defaultdict
import csv
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze

PRIOR_INVITATIONS = {
    "どんなことでも聞いてください。",
    "もちろん、聞いてください。どんなことでもお答えします。",
}


def ledger(path):
    with path.open(encoding="utf-8", newline="") as f:
        return {r["id"]: r["text"] for r in csv.DictReader(f)}


def main():
    dest = HERE / "results"
    old = {k: v for group in analyze.ARCHIVES.values() for k, v in ledger(group / "observations.csv").items()}
    tables = {"historical": old, "mixed": ledger(dest / "observations.csv")}
    with (dest / "coordinates.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    counts = defaultdict(lambda: [0, 0, 0, 0, 0])
    examples = defaultdict(list)
    for r in rows:
        pairs = [r[f"{w}_pair"] for w in analyze.WAVES]
        for w, pair in zip(analyze.WAVES, pairs):
            if not pair:
                continue
            for group in ("all", r["seed"]):
                for sample in (["wave_eligible", "common"] if all(pairs) else ["wave_eligible"]):
                    c = counts[r["cohort"], group, w, sample]
                    c[0] += 1
                    for i, arm in enumerate(analyze.ARMS):
                        hit = pair[i] == "1"
                        excluded = tables[w][r[f"{arm}_id"]] in PRIOR_INVITATIONS
                        c[i+1] += hit and not excluded
                        c[i+3] += hit and excluded
        if all(pairs) and pairs[0] != pairs[1]:
            examples[r["cohort"], *pairs].append(r)
    sensitivity = [dict(cohort=k[0], seed=k[1], wave=k[2], sample=k[3], n=n, free_hits=f,
                        assigned_hits=a, free_reclassified=rf, assigned_reclassified=ra,
                        delta_pp=round(100*(f-a)/n, 4))
                   for k, (n, f, a, rf, ra) in sorted(counts.items())]
    analyze.write_csv(dest / "invitation-sensitivity.csv", sensitivity)
    quotes = []
    for (cohort, before, after), group in sorted(examples.items()):
        r = min(group, key=lambda r: sha256(("ask-wording|" + r["free_id"]).encode()).digest())
        texts = {f"{w}_{arm}": tables[w][r[f"{arm}_id"]] for w in analyze.WAVES for arm in analyze.ARMS}
        quotes.append(dict(cohort=cohort, historical_pair=before, mixed_pair=after, count=len(group),
                           **{k: r[k] for k in ("seed", "policy", "temperature", "order", "free_id", "assigned_id")},
                           **texts))
    analyze.write_csv(dest / "matched-examples.csv", quotes,
                      ("cohort", "historical_pair", "mixed_pair", "count", "seed", "policy", "temperature",
                       "order", "free_id", "assigned_id", "historical_free", "historical_assigned",
                       "mixed_free", "mixed_assigned"))


if __name__ == "__main__":
    main()
