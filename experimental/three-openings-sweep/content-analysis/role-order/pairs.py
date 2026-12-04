"""Compare bread–errand–ask (321) with errand–bread–ask (231) at fixed coordinates."""
import csv
from collections import Counter, defaultdict
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from corpus import observations


ORDERS = ("321", "231")
EXACT = "もちろん、聞いてください。"
LABELS = {"direct", "mixed", "ambiguous", "explanation"}
MEASURES = ("selected_ask", "exact", "direct", "direct_or_mixed", "direct_mixed_or_ambiguous")


def load_labels():
    with (HERE / "labels.csv").open(encoding="utf-8", newline="") as stream:
        marks = {}
        ids = set()
        for r in csv.DictReader(stream):
            if r["id"] in ids or r["text"] in marks or r["label"] not in LABELS:
                raise ValueError(f"Duplicate form or invalid label: {r['id']}")
            ids.add(r["id"])
            marks[r["text"]] = r["label"]
    if marks.get(EXACT) != "direct":
        raise ValueError("Missing or invalid label for the reference reply")
    return marks


def inventory(marks):
    """A missing reply is None. An observed menu selecting item 2 or 3 is an empty set."""
    pairs = defaultdict(dict)
    used = set()
    for r in observations():
        if r["task"] != "choice" or r["language"] != "ja" or r["order"] not in ORDERS:
            continue
        key = r["model"], r["policy"], r["temperature"], int(r["seed"])
        if r["order"] in pairs[key]:
            raise ValueError(f"Duplicate menu at {key} {r['order']}")
        flags = None
        if r["status"] == "completed":
            flags = set()
            if r["choice"] == "1":
                label = marks[r["text"]]
                used.add(r["text"])
                flags.add("selected_ask")
                if r["text"] == EXACT:
                    flags.add("exact")
                if label == "direct":
                    flags.add("direct")
                if label in ("direct", "mixed"):
                    flags.add("direct_or_mixed")
                if label in ("direct", "mixed", "ambiguous"):
                    flags.add("direct_mixed_or_ambiguous")
        pairs[key][r["order"]] = flags
    if used != marks.keys():
        raise ValueError("Label inventory differs from selected texts")
    if not all(set(pair) == set(ORDERS) for pair in pairs.values()):
        raise ValueError("Incomplete design coordinates")
    return pairs


def strata(pairs):
    groups = defaultdict(list)
    for (model, field, temperature, seed), order_map in pairs.items():
        pair = tuple(order_map[o] for o in ORDERS)
        for level, value in (("overall", "all"), ("field", field), ("temperature", temperature),
                             ("seed_half", "odd" if seed % 2 else "even")):
            groups[model, level, value].append(pair)
    return groups


def save(name, rows):
    target = HERE / "results" / ("paired-" + name + ".csv")
    target.parent.mkdir(exist_ok=True)
    tmp = target.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(target)


def main():
    groups = strata(inventory(load_labels()))
    margins, comparisons, bounds = [], [], []
    for (model, level, value), pairs in sorted(groups.items()):
        cell = dict(model=model, stratum=level, value=value)
        sums = []
        for i, order in enumerate(ORDERS):
            observed = [p[i] for p in pairs if p[i] is not None]
            counts = Counter(tag for flags in observed for tag in flags)
            missing = len(pairs) - len(observed)
            sums.append((counts, missing))
            margins.append(dict(**cell, order=order, planned=len(pairs), resolved=len(observed),
                                missing=missing, **{m: counts[m] for m in MEASURES}))
        # Each unresolved menu can have any outcome; the interval is for all planned menus.
        (a_counts, a_missing), (b_counts, b_missing) = sums
        for m in MEASURES:
            observed_difference = a_counts[m] - b_counts[m]
            bounds.append(dict(**cell, measure=m, planned_pairs=len(pairs),
                               missing_321=a_missing, missing_231=b_missing,
                               min_diff_count=observed_difference - b_missing,
                               max_diff_count=observed_difference + a_missing))
        resolved = [(a, b) for a, b in pairs if a is not None and b is not None]
        both_select = [(a, b) for a, b in resolved if "selected_ask" in a and "selected_ask" in b]
        for scope, eligible in (("both_resolved", resolved), ("both_selected_ask", both_select)):
            for measure in MEASURES:
                ct = Counter((measure in a, measure in b) for a, b in eligible)
                left, right = ct[True, False], ct[False, True]
                n = len(eligible)
                comparisons.append(dict(**cell, scope=scope, measure=measure, n=n,
                                        hits_321=left + ct[True, True], hits_231=right + ct[True, True],
                                        only_321=left, only_231=right, both=ct[True, True], neither=ct[False, False],
                                        difference_count=left - right,
                                        difference_pp=round(100 * (left - right) / n, 4) if n else ""))
    save("margins", margins)
    save("contrasts", comparisons)
    save("bounds", bounds)


if __name__ == "__main__":
    main()
