"""Reconstruct paired order effects and matched differences from the public observations."""
from collections import Counter, defaultdict
import csv
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import factors as f

OUT = f.RESULTS / "analysis"
FACTORS = ("family", "meaning", "style", "verb", "other", "policy", "temperature", "seed")
CONTRASTS = {
    "stop_minus_without": (("meaning",), {("stop",): 1, ("without",): -1}),
    "kana_minus_compact": (("style",), {("kana",): 1, ("compact",): -1}),
    "there_minus_compact": (("style",), {("there",): 1, ("compact",): -1}),
    "same_minus_different": (("verb", "other"), {
        ("0", "0"): .5, ("1", "1"): .5, ("0", "1"): -.5, ("1", "0"): -.5}),
}


def verified(design=f):
    design.verify()
    design.configure()
    rows, seal = f.collect.public("choices")
    jobs, maps, _ = design.choices()
    if (seal["inventory_sha256"] != f.live.inventory(jobs)
            or seal["map_sha256"] != f.live.sha(f.live.packed(maps))
            or set(maps) != {r["id"] for r in rows}):
        raise ValueError("Public data and frozen schedule differ")
    for r in rows:
        if any(r[k] != str(v) for k, v in maps[r["id"]].items()):
            raise ValueError("Incorrect experimental factors")
        if r["status"] == "completed":
            if (r["position"] not in tuple("1234567") or r["text"].strip() != r["position"]
                    or r["order"][int(r["position"])-1] != r["item"]):
                raise ValueError("Choice and menu disagree")
        elif r["item"] or r["position"]:
            raise ValueError("Invalid output has been scored")
    return rows


def write(name, rows):
    with (OUT / (name+".csv")).open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def pct(n, d):
    return round(100*n/d, 5) if d else ""


def groups(rows, dims):
    result = defaultdict(list)
    for r in rows:
        result[tuple(r[k] for k in dims)].append(r)
    return result


def strata(rows, dims):
    yield "overall", "all", rows
    for name in dims:
        for (level,), subset in sorted(groups(rows, [name]).items()):
            yield name, level, subset


def pair(rows):
    output = []
    for key, cells in sorted(groups(rows, FACTORS).items()):
        items = {(r["arm"], r["copy"]): r["item"] for r in cells}
        copies = ["main"] if len(cells) == 2 else ["main", "repeat"]
        if len(items) != len(cells) or set(items) != set(product("AB", copies)):
            raise ValueError("Missing or duplicate request slot")
        a, b = (items[arm, "main"] for arm in "AB")
        diff = int(a == "1") - int(b == "1")
        output.append(dict(zip(FACTORS, key), overlap=cells[0]["overlap"], chars=cells[0]["chars"],
                           anchor=cells[0]["anchor"], A=a, B=b, A2=items.get(("A","repeat"), ""),
                           B2=items.get(("B","repeat"), ""), repeated=len(copies)==2,
                           complete=bool(a and b), delta=diff, lo=diff-int(not b), hi=diff+int(not a)))
    return output


def order_rates(group):
    valid = [r for r in group if r["complete"]]
    n = len(valid)
    counts = Counter((r["A"], r["B"]) for r in valid)
    rates = dict(planned=len(group), complete=n, missing=len(group)-n)
    for arm in "AB":
        c = Counter(r[arm] for r in valid)
        rates.update({arm+"_right": c["1"], arm+"_right_pct": pct(c["1"], n),
                      arm+"_forward": c["3"], arm+"_prefix": c["6"]+c["7"]})
    return dict(**rates, D_pp=pct(sum(r["delta"] for r in valid), n),
                lower_pp=pct(sum(r["lo"] for r in group), len(group)),
                upper_pp=pct(sum(r["hi"] for r in group), len(group)),
                right_to_forward=counts["1","3"], forward_to_right=counts["3","1"],
                changed=sum(v for (a,b),v in counts.items() if a!=b),
                outside=sum(v for (a,b),v in counts.items() if a!=b and a not in "67" and b not in "67"))


def matched(group, dims, weights):
    """Drop incomplete sets jointly and bound all planned sets using each observed arm."""
    keys = [key for key in FACTORS if key not in dims]
    blocks = groups(group, keys)
    values, lo, hi = [], 0., 0.
    for members in blocks.values():
        lookup = {tuple(r[k] for k in dims): r for r in members}
        if len(lookup) != len(members) or not weights.keys() <= lookup.keys():
            raise ValueError("Invalid contrast block")
        if all(lookup[k]["complete"] for k in weights):
            values.append(sum(w*lookup[k]["delta"] for k,w in weights.items()))
        for k,w in weights.items():
            lo += w * lookup[k]["lo" if w>0 else "hi"]
            hi += w * lookup[k]["hi" if w>0 else "lo"]
    return dict(planned=len(blocks), complete=len(values), effect_pp=pct(sum(values),len(values)),
                lower_pp=pct(lo,len(blocks)), upper_pp=pct(hi,len(blocks)))


def analyze(rows):
    pairs = pair(rows)
    main = [r for r in pairs if int(r["seed"]) in f.SEEDS[:6]]
    anchor = [r for r in pairs if r["anchor"]=="1"]
    if (len(pairs),len(main),len(anchor)) != (4752,4608,192):
        raise ValueError("Unexpected cohort sizes")
    write("pairs", pairs)
    rates, repeats = [], []
    for name, panel, seeds in (("balanced", main, f.SEEDS[:2]), ("anchor", anchor, f.SEEDS[:8])):
        dims = ["policy","temperature"]
        if name == "balanced":
            dims += ["family","meaning","style","overlap","verb","other","chars"]
        for factor, level, group in strata(panel,dims):
            rates.append(dict(panel=name, factor=factor, level=level, **order_rates(group)))
            sub = [r for r in group if int(r["seed"]) in seeds]
            for arm in "AB":
                good = [r for r in sub if r[arm] and r[arm+"2"]]
                changed = sum(r[arm]!=r[arm+"2"] for r in good)
                flipped = sum((r[arm]=="1")!=(r[arm+"2"]=="1") for r in good)
                repeats.append(dict(panel=name, factor=factor, level=level, arm=arm, planned=len(sub),
                                    complete=len(good), changed=changed, changed_pct=pct(changed,len(good)),
                                    right_flips=flipped, right_flip_pct=pct(flipped,len(good))))
    write("order-effects", rates)
    write("repeatability", repeats)
    contrasts = []
    for name, (dims, weights) in CONTRASTS.items():
        partitions = list(strata(main, ["family","policy","temperature","seed"]))
        for seed in f.SEEDS[:6]:
            partitions.append(("omit_seed",seed,[r for r in main if int(r["seed"])!=seed]))
        for factor, level, group in partitions:
            contrasts.append(dict(contrast=name, factor=factor, level=level, **matched(group,dims,weights)))
    write("factor-contrasts", contrasts)
    surfaces = []
    dims = ("family","meaning","style","verb","other")
    by_stimulus = groups(main,dims)
    for stim in f.stimuli():
        group = by_stimulus[tuple(str(stim[k]) for k in dims)]
        surfaces.append(dict(**stim, **order_rates(group)))
    write("stimuli", surfaces)
    cells = []
    for dims in [("family","style"),("verb","other"),("meaning","style","overlap")]:
        for key, group in sorted(groups(main,dims).items()):
            cells.append(dict(factors="/".join(dims), levels="/".join(key), **order_rates(group)))
    write("combinations", cells)
    for row in contrasts:
        if row["factor"]=="overall":
            print(row["contrast"], row["effect_pp"], row["complete"])


if __name__ == "__main__":
    rows = verified()
    OUT.mkdir(exist_ok=True)
    analyze(rows)
