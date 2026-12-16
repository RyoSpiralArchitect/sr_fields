"""Reconstruct the fresh and archived choice tables and the matched follow-up scores offline."""
import argparse
from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study
previous = import_module("seven-movements.analyze")

write, pct = previous.write, previous.pct
ITEMS = study.base.ITEMS


def choice_tables(panels):
    counts, transitions, paired = [], [], []
    for panel, rows in panels.items():
        for item, entry in ITEMS.items():
            strata = list(previous.groups(rows, ("policy", "temperature")))
            for pos in range(7):
                strata.append(("position", pos + 1, [r for r in rows if r["order"][pos] == item]))
            for dim, level, group in strata:
                valid = sum(r["status"] == "completed" for r in group)
                hits = sum(r["item"] == item for r in group)
                counts.append(dict(panel=panel, item=item, action=entry["text"], factor=dim, level=level,
                                   planned=len(group), valid=valid, selected=hits, percent=pct(hits, valid)))
        pairs = defaultdict(dict)
        for r in rows:
            pairs[r["order"], r["temperature"], r["seed"]][r["policy"]] = r["item"] or "missing"
        for temp in ["all", *sorted({r["temperature"] for r in rows})]:
            cells = Counter((v["baseline"], v["all"]) for (_, t, _), v in pairs.items()
                            if temp == "all" or temp == t)
            transitions.extend(dict(panel=panel, temperature=temp, baseline=a, all_fields=b, count=n)
                               for (a, b), n in sorted(cells.items()))
            valid = {(a, b): n for (a, b), n in cells.items() if "missing" not in (a, b)}
            for item in ITEMS:
                lost = sum(n for (a, b), n in valid.items() if a == item != b)
                gained = sum(n for (a, b), n in valid.items() if a != item == b)
                paired.append(dict(panel=panel, temperature=temp, item=item, planned=sum(cells.values()),
                                   pairs=sum(valid.values()), stayed=valid.get((item, item), 0),
                                   lost=lost, gained=gained, delta_pp=pct(gained-lost, sum(valid.values()))))
    write("choice-counts", counts)
    write("field-transitions", transitions)
    write("field-changes", paired)


def order_tables(panels):
    """Exploratory checks of repeatability and variation within a displayed position."""
    totals, ranks = [], {}
    for panel, rows in panels.items():
        by_order = defaultdict(Counter)
        for r in rows:
            by_order[r["order"]][r["item"]] += 1
        rates = {}
        for order, counts in sorted(by_order.items()):
            valid = sum(counts[i] for i in ITEMS)
            rates[order] = pct(counts["3"], valid)
            totals.append(dict(panel=panel, order=order, forward_slot=order.index("3")+1,
                               return_slot=order.index("7")+1, valid=valid, invalid=counts[""],
                               **{entry["trace"]: counts[i] for i, entry in ITEMS.items()},
                               forward_pct=rates[order]))
        if panel != "insert":
            ranks[panel] = rates
    write("by-order", totals)
    paired = []
    for order, old in sorted(ranks["archive"].items(), key=lambda pair: pair[1]):
        current = ranks["repeat"][order]
        paired.append(dict(order=order, archive_pct=old, repeat_pct=current,
                           change_pp=round(current-old, 4),
                           wording=" → ".join(ITEMS[i]["text"] for i in order)))
    write("repeated-orders", paired)


def matched(rows):
    blocks = defaultdict(dict)
    for r in rows:
        key = tuple(r[k] for k in ("skeleton", "policy", "temperature", "seed"))
        blocks[key][int(r["slot"])] = r["item"]
    if len(blocks) != 1152 or any(set(v) != set(range(1, 8)) for v in blocks.values()):
        raise ValueError("Expected seven insertions per matched block")
    grid = []
    for (skeleton, policy, temp, seed), slots in sorted(blocks.items()):
        grid.append(dict(skeleton=skeleton, policy=policy, temperature=temp, seed=seed,
                         choices="".join(slots[i] or "-" for i in range(1, 8)),
                         complete=all(slots.values()), first=int(slots[1] == "7"),
                         other=sum(slots[p] == "7" for p in range(2, 8))))
    write("matched-blocks", grid)
    strata = list(previous.groups(grid, ("skeleton", "policy", "temperature")))
    for s in study.skeletons():
        strata.append(("omit", s, [r for r in grid if r["skeleton"] != s]))
    contrasts = []
    for dim, level, group in strata:
        good = [r for r in group if r["complete"]]
        n = len(good)
        first = sum(r["first"] for r in good)
        other = sum(r["other"] for r in good)
        contrasts.append(dict(factor=dim, level=level, planned=len(group), complete=n,
                              first=first, first_n=n, other=other, other_n=6*n,
                              delta_pp=pct(6*first-other, 6*n),
                              positive=sum(6*r["first"] > r["other"] for r in good),
                              negative=sum(6*r["first"] < r["other"] for r in good)))
    write("matched-contrast", contrasts)
    # The first two insertions exchange exactly the top two labels.
    swaps = Counter((s, v[1] or "-", v[2] or "-") for (s, _, _, _), v in blocks.items())
    write("top-two-swap", [dict(skeleton=s, target_first=a, target_second=b, n=n)
                           for (s, a, b), n in sorted(swaps.items())])
    cells = []
    for dim, level, group in previous.groups(rows, ("policy", "temperature", "skeleton")):
        for p in "1234567":
            subset = [r for r in group if r["slot"] == p]
            valid = sum(r["status"] == "completed" for r in subset)
            hits = sum(r["item"] == "7" for r in subset)
            cells.append(dict(factor=dim, level=level, position=p, planned=len(subset),
                              valid=valid, selected=hits, percent=pct(hits, valid)))
    write("stop-return-by-slot", cells)
    print(contrasts[0])


def followups():
    rows = previous.verify("narrations")
    votes = previous.verify("readings")
    scored = previous.score(rows, votes)
    groups = defaultdict(list)
    for r in scored:
        groups[r["target"], r["arm"]].append(r)
    totals = []
    for item in "567":
        for arm in study.base.ARMS:
            group = groups[item, arm]
            totals.append(dict(item=item, arm=arm, parents=len(group),
                               number_ok=sum(r["num_ok"] == "yes" for r in group),
                               exact=sum(r["exact"] == "yes" for r in group),
                               different=sum(r["exact"] == "no" for r in group),
                               unresolved=sum(r["exact"] == "" for r in group),
                               both_ok=sum(r["joint"] == "yes" for r in group),
                               extra_stop=sum(r["consensus"] == "S" + ITEMS[item]["trace"] for r in group)))
    write("natural-continuations", totals)
    print(len(rows), "narrations,", len(votes), "reader calls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--choices-only", action="store_true")
    args = parser.parse_args()
    study.verify()
    archived = previous.verify("choices")
    study.configure()
    previous.OUT = study.RESULTS / "analysis"
    previous.OUT.mkdir(exist_ok=True, parents=True)
    rows = previous.verify("choices")
    panels = {"archive": archived, "repeat": [], "insert": []}
    for row in rows:
        panels[row["panel"]].append(row)
    choice_tables(panels)
    order_tables(panels)
    matched(panels["insert"])
    if not args.choices_only:
        followups()
