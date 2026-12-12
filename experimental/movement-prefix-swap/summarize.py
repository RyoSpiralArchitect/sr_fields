"""Rebuild all contrasts from sealed public choice data without provider access."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import swap

OUT = swap.RESULTS / "analysis"


def write(name, rows):
    with (OUT / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def verified(compile_choices):
    rows, seal = swap.collect.public("choices")
    jobs, maps, _ = compile_choices()
    if (seal["inventory_sha256"] != swap.live.inventory(jobs)
            or seal["map_sha256"] != swap.live.sha(swap.live.packed(maps))
            or set(maps) != {r["id"] for r in rows}):
        raise ValueError("Inventory differs from the sealed public wave")
    for r in rows:
        if any(r[k] != str(v) for k, v in maps[r["id"]].items()):
            raise ValueError("Scheduled factors differ")
        if r["status"] == "completed":
            if (r["position"] not in tuple("1234567") or r["position"] != r["text"].strip()
                    or r["item"] != r["order"][int(r["position"]) - 1]):
                raise ValueError("Response and menu disagree")
        elif r["item"]:
            raise ValueError("Unresolved response counted as a choice")
    return rows


def pair_rows(rows, historical=False):
    keys = defaultdict(dict)
    for r in rows:
        head, tail = r["order"][:2], r["order"][2:]
        if historical and r["order"] not in ("7615243", "6715243"):
            continue
        key = tail, r["policy"], r["temperature"], int(r["seed"])
        code = ("A" if head == "76" else "B") + ("2" if r.get("copy") == "repeat" else "")
        if code in keys[key]:
            raise ValueError("Duplicate paired setting")
        keys[key][code] = r["item"]
    out = []
    for (tail, policy, temp, seed), arms in sorted(keys.items()):
        control = not historical and tail == swap.ORIGINAL and seed in swap.SEEDS[:12]
        expected = {"A", "B", "A2", "B2"} if control else {"A", "B"}
        if set(arms) != expected:
            raise ValueError("Incomplete scheduled block")
        out.append(dict(tail=tail, side=tail[0], forward_slot=tail.index("3")+3, policy=policy,
                        temperature=temp, seed=seed, A=arms["A"], B=arms["B"],
                        A2=arms.get("A2", ""), B2=arms.get("B2", ""), control=control))
    return out


def pct(n, d):
    return round(n * 100 / d, 4) if d else ""


def contrast(group, a="A", b="B"):
    pairs = [(r[a], r[b], r["side"]) for r in group if r[a] and r[b]]
    n = len(pairs)
    first = sum(x == side for x, _, side in pairs)
    second = sum(y == side for _, y, side in pairs)
    # Each missing arm can contribute zero or one third-slot choice.
    valid_a = sum(bool(r[a]) for r in group)
    valid_b = sum(bool(r[b]) for r in group)
    third_a = sum(r[a] == r["side"] for r in group)
    third_b = sum(r[b] == r["side"] for r in group)
    return dict(planned=len(group), complete=n, third_a=first, third_b=second,
                delta_pp=pct(first-second, n),
                all_valid_a=valid_a, all_valid_b=valid_b, all_third_a=third_a, all_third_b=third_b,
                lower_pp=pct(third_a-third_b-(len(group)-valid_b), len(group)),
                upper_pp=pct(third_a-third_b+(len(group)-valid_a), len(group)),
                third_to_forward=sum(x == side and y == "3" for x, y, side in pairs),
                forward_to_third=sum(y == side and x == "3" for x, y, side in pairs),
                forward_a=sum(x == "3" for x, _, _ in pairs), forward_b=sum(y == "3" for _, y, _ in pairs),
                prefix_a=sum(x in "67" for x, _, _ in pairs), prefix_b=sum(y in "67" for _, y, _ in pairs),
                changed=sum(x != y for x, y, _ in pairs),
                changed_outside=sum(x != y and x not in "67" and y not in "67" for x, y, _ in pairs))


def summarize(archive, pairs):
    primary = [r for r in pairs if r["tail"] == swap.ORIGINAL]
    controls = [r for r in primary if r["control"]]
    common = [r for r in pairs if r["seed"] in swap.SEEDS[:6]]
    if (len(archive), len(primary), len(controls), len(common)) != (96, 384, 96, 2304):
        raise ValueError("Unexpected cohort sizes")
    panels = {"discovery": archive, "primary": primary}
    tails = []
    for side, name in (("1", "right"), ("2", "left")):
        focus = [r for r in common if r["side"] == side]
        index = swap.ORIGINAL if side == "1" else "25143"
        panels[name + "_index"] = [r for r in focus if r["tail"] == index]
        panels[name + "_other"] = [r for r in focus if r["tail"] != index]
        panels[name + "_all"] = focus
        for tail in sorted({r["tail"] for r in focus}):
            group = [r for r in focus if r["tail"] == tail]
            tails.append(dict(side=name, tail=tail, index=tail == index, forward_slot=group[0]["forward_slot"],
                              **contrast(group)))
    write("by-tail", tails)
    summary, transitions = [], []
    for name, group in panels.items():
        subgroups = [("all", "all", group)]
        for factor in ("policy", "temperature", "forward_slot"):
            for value in sorted({r[factor] for r in group}):
                subgroups.append((factor, value, [r for r in group if r[factor] == value]))
        for factor, value, subset in subgroups:
            summary.append(dict(panel=name, factor=factor, value=value, **contrast(subset)))
        flows = Counter((r["A"] or "-", r["B"] or "-") for r in group)
        transitions.extend(dict(panel=name, A=a, B=b, count=n) for (a, b), n in sorted(flows.items()))
    write("contrasts", summary)
    write("transitions", transitions)
    repeat = []
    for a, b in (("A", "A2"), ("B", "B2"), ("A", "B"), ("A2", "B2")):
        repeat.append(dict(first=a, second=b, temperature="all", **contrast(controls, a, b)))
        for temp in sorted({r["temperature"] for r in controls}):
            subset = [r for r in controls if r["temperature"] == temp]
            repeat.append(dict(first=a, second=b, temperature=temp, **contrast(subset, a, b)))
    write("identical-request-control", repeat)
    write("paired-choices", pairs)
    for row in summary:
        if row["factor"] == "all":
            print(row["panel"], row["complete"], row["third_a"], row["third_b"], row["delta_pp"])


if __name__ == "__main__":
    swap.verify()
    swap.prior.configure()
    archive = pair_rows(verified(swap.prior.choices), historical=True)
    swap.configure()
    fresh = pair_rows(verified(swap.choices))
    OUT.mkdir(exist_ok=True)
    summarize(archive, fresh)
