"""Independent offline projection of reason features for the matched fresh English Heart experiment."""

import csv
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from first_round import mark, METRICS, put
from reasons import normalize, OPTIONS

ARMS = ("baseline", "real-1111", "alias-1111")
EXTRA = {
    "reflection": r"\breflect(?:s|ed|ing|ion|ions|ive)?\b",
    "meaning": r"\b(?:meaningful|meaning|significant)\b",
    "sharing": r"\bshar(?:e|es|ed|ing)\b",
    "story": r"\bstor(?:y|ies|ytelling)\b",
}


def main():
    with (HERE / "results" / "observations.csv").open(newline="") as f:
        all_rows = list(csv.DictReader(f))
    assert len(all_rows) == 6720 and len({r["id"] for r in all_rows}) == 6720
    sample = [r for r in all_rows if r["policy"] in ARMS]
    grouping = {}
    for r in sample:
        key = r["policy"]
        if r["status"] == "completed":
            clean = normalize(r["reason"])
            for text in OPTIONS["en"]:
                clean = clean.replace(normalize(text).rstrip("?"), " ")
            r = mark(r)
            r.update(
                {name: int(re.search(pattern, clean) is not None) for name, pattern in EXTRA.items()}
            )
        grouping.setdefault(key, {})[r["order"], r["seed"]] = r
    grid = grouping["baseline"].keys()
    assert (
        len(grid) == 192
        and all(g.keys() == grid for g in grouping.values())
        and set(grouping) == set(ARMS)
    )
    metrics = ("setting", "action", "openness", *METRICS, *EXTRA)
    levels = []
    examples = []
    changes = []
    for arm in ARMS:
        complete = [r for r in grouping[arm].values() if r["status"] == "completed"]
        for choice in ("all", "1", "2", "3"):
            rs = [r for r in complete if choice == "all" or choice == r["choice"]]
            levels.append(
                dict(
                    arm=arm,
                    choice=choice,
                    planned_total=192,
                    eligible_total=len(complete),
                    n=len(rs),
                    **{m: sum(r[m] for r in rs) for m in metrics},
                )
            )
            if rs and choice != "all":
                r = min(
                    rs,
                    key=lambda r: hashlib.sha256(f"fresh-Heart-reason|{r['id']}".encode()).hexdigest(),
                )
                examples.append(
                    {k: r[k] for k in ("id", "policy", "seed", "order", "choice", "reason")}
                )
    for first, second in [
        ("real-1111", "baseline"),
        ("alias-1111", "baseline"),
        ("real-1111", "alias-1111"),
    ]:
        pairs = [
            (grouping[first][k], grouping[second][k])
            for k in grid
            if grouping[first][k]["status"] == grouping[second][k]["status"] == "completed"
        ]
        for subset in ("all", "same", "same_2", "same_3", "into_3", "out_of_3"):
            rs = [
                (a, b)
                for a, b in pairs
                if subset == "all"
                or (subset == "same" and a["choice"] == b["choice"])
                or (subset.startswith("same_") and a["choice"] == b["choice"] == subset[-1])
                or (subset == "into_3" and a["choice"] == "3" and b["choice"] != "3")
                or (subset == "out_of_3" and a["choice"] != "3" and b["choice"] == "3")
            ]
            for metric in metrics:
                changes.append(
                    dict(
                        first=first,
                        second=second,
                        subset=subset,
                        metric=metric,
                        planned_pairs=192,
                        complete_pairs=len(pairs),
                        n=len(rs),
                        first_hits=sum(a[metric] for a, b in rs),
                        second_hits=sum(b[metric] for a, b in rs),
                        first_only=sum(a[metric] and not b[metric] for a, b in rs),
                        second_only=sum(b[metric] and not a[metric] for a, b in rs),
                    )
                )
    put("fresh-reason-levels.csv", levels)
    put("fresh-reason-pairs.csv", changes)
    (HERE / "fresh-reason-examples.json").write_text(
        json.dumps(examples, ensure_ascii=False, indent=2) + "\n"
    )
    print("Recovered three fresh English arms and their 192 matched order and seed coordinates.")


if __name__ == "__main__":
    main()
