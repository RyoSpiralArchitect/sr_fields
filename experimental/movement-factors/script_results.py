"""Summarize the eight equal-length script configurations in complete blocks."""
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize as stats
import script_check

SITES = tuple("".join(bits) for bits in product("MK", repeat=3))


def difference(blocks, name, positive):
    signs = {code: 1 if positive(code) else -1 for code in SITES}
    if sum(signs.values()) != 0:
        raise ValueError("Script contrast must balance four cells per side")
    complete, low, high = [], 0, 0
    counts = {(sign, arm): 0 for sign in (-1, 1) for arm in "AB"}
    for block in blocks:
        subtotal = 0
        valid = True
        for r in block:
            sign = signs[r["sites"]]
            subtotal += sign*r["delta"]
            valid &= r["complete"]
            low += sign*r["lo" if sign==1 else "hi"]
            high += sign*r["hi" if sign==1 else "lo"]
        if valid:
            complete.append(subtotal)
            for r in block:
                for arm in "AB":
                    counts[signs[r["sites"]],arm] += int(r[arm]=="1")
    return dict(contrast=name, blocks=len(blocks), complete=len(complete),
                n_per_group=4*len(complete), positive_A=counts[1,"A"], positive_B=counts[1,"B"],
                negative_A=counts[-1,"A"], negative_B=counts[-1,"B"],
                effect_pp=stats.pct(sum(complete), 4*len(complete)),
                lower_pp=stats.pct(low, 4*len(blocks)), upper_pp=stats.pct(high, 4*len(blocks)))


def analyze(rows):
    pairs = []
    for key, group in sorted(stats.groups(rows, ("policy","temperature","seed","sites")).items()):
        arms = {r["arm"]:r["item"] for r in group}
        if len(group)!=2 or set(arms)!={"A","B"}:
            raise ValueError("Missing script slot")
        a,b = arms["A"], arms["B"]
        delta = int(a=="1")-int(b=="1")
        pairs.append(dict(policy=key[0],temperature=key[1],seed=key[2],sites=key[3],A=a,B=b,
                          complete=bool(a and b),delta=delta,lo=delta-int(not b),hi=delta+int(not a)))
    cells = [dict(sites=code, **stats.order_rates([r for r in pairs if r["sites"]==code])) for code in SITES]
    stats.write("script-cells", cells)
    contrasts = []
    strata = list(stats.strata(pairs, ["policy"]))
    for seed in script_check.SEEDS:
        strata.append(("omit_seed",seed,[r for r in pairs if int(r["seed"])!=seed]))
    for factor, level, group in strata:
        blocks = list(stats.groups(group, ("policy","temperature","seed")).values())
        if any({r["sites"] for r in block} != set(SITES) for block in blocks):
            raise ValueError("Incomplete scheduled script block")
        for name, positive in (("match4",lambda c:c[0]==c[1]), ("match6",lambda c:c[0]==c[2]),
                               ("modified_mixed",lambda c:c[0]=="M")):
            contrasts.append(dict(factor=factor, level=level, **difference(blocks,name,positive)))
    stats.write("script-contrasts", contrasts)
    for r in contrasts[:3]:
        print(r)


if __name__ == "__main__":
    rows = stats.verified(script_check)
    stats.OUT.mkdir(parents=True, exist_ok=True)
    analyze(rows)
