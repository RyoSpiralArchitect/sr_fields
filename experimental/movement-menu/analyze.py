"""Matched contrasts for the menu/question factorial. Offline only."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import menu as m
from paths import paths

OUT = m.RESULTS / "analysis"
AXES = "HLMQ"
LANG = "JE"
CELLS = tuple(map("".join, product(LANG, repeat=4)))
FIELDS = tuple((x, i, t) for x in CELLS for i in LANG for t in m.LINES)
ORDERS = ("AA", "AB", "BA", "BB")
CODES = {k:v["trace"] for k,v in m.base.ITEMS.items()}


def save(name, rows):
    if not rows:
        raise ValueError("No records for " + name)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (name + ".csv")).write_bytes(m.old.readers.csv_bytes(rows))


def pp(value, n):
    return round(100 * value / n, 6) if n else ""


def make_blocks(rows):
    blocks = defaultdict(dict)
    for r in rows:
        key = r["arm"] + r["second"], r["policy"], str(r["temperature"]), int(r["seed"])
        cell = "".join(r[k][0].upper() for k in m.AXES)
        f = cell, r["insert"][0].upper(), r["condition"]
        if f in blocks[key]:
            raise ValueError(f"Duplicate {key}, {f}")
        blocks[key][f] = CODES[r["item"]] if r["status"] == "completed" else ""
    if len(blocks) != 1536 or any(set(b) != set(FIELDS) for b in blocks.values()):
        raise ValueError("Incomplete inventory")
    return dict(sorted(blocks.items()))


def edges(axes, **fixed):
    """Simultaneously change the named axes, holding all others fixed."""
    for x in CELLS:
        if any(x[AXES.index(a)] != v for a,v in fixed.items()):
            continue
        if all(x[AXES.index(a)] == "J" for a in axes):
            yield x, "".join("E" if a in axes else v for a,v in zip(AXES, x))


def switch(axes, **fixed):
    pairs = list(edges(axes, **fixed))
    return {x:sign / len(pairs) for a,b in pairs for x,sign in ((a,-1),(b,1))}


def difference(one, two):
    return {x:one.get(x,0)-two.get(x,0) for x in CELLS if one.get(x) != two.get(x)}


CONTRASTS = {a:switch(a) for a in ("HLMQ","M","Q","L","H","LM","MQ")}
for a,b in (("M","Q"),("Q","M")):
    for v in LANG:
        CONTRASTS[f"{a}_at_{b}{v}"] = switch(a, **{b:v})
CONTRASTS["M_minus_Q"] = difference(switch("M"), switch("Q"))
CONTRASTS["MxQ"] = difference(switch("M",Q="E"), switch("M",Q="J"))


def groups(blocks):
    """Primary groups use complete 64-reply blocks, tighter checks require four orders."""
    matched = {k[1:] for k in blocks if all(all(blocks[o,*k[1:]].values()) for o in ORDERS)}
    for (o,p,t,s),b in blocks.items():
        half = "first" if s <= 134024 else "last"
        labels = [("order",o),("half",o+"_"+half),("policy",o+"_"+p),
                  ("temp",o+"_"+t),("policy_temp",o+"_"+p+"_"+t)]
        if (p,t,s) in matched:
            labels.append(("matched",o))
        for group in labels:
            yield group, (s,b)


def parts(blocks):
    split = defaultdict(list)
    for o in ORDERS:
        split["matched",o] = []
    for key, value in groups(blocks):
        split[key].append(value)
    return split


def aggregate(group):
    counts = Counter()
    by_seed = defaultdict(Counter)
    size = Counter()
    blanks = Counter()
    available = Counter()
    for s,b in group:
        flags = [f for f,v in b.items() if v == "S"]
        available.update(flags)
        if all(b.values()):
            size[s] += 1
            by_seed[s].update(flags)
            counts.update(flags)
        else:
            blanks.update(f for f,v in b.items() if not v)
    return counts, by_seed, size, available, blanks


def delta(counts, weights, i, t):
    return sum(w*counts[x,i,t] for x,w in weights.items())


def contrast(counts, w, n):
    cj,rj,ce,re = (delta(counts,w,i,t) for i in LANG for t in m.LINES)
    return dict(checked_J=pp(cj,n),ready_J=pp(rj,n),checked_E=pp(ce,n),ready_E=pp(re,n),
                D_J=pp(cj-rj,n),D_E=pp(ce-re,n),R=pp(ce-re-cj+rj,n))


def reversal(counts, w):
    return sum(coef*(counts[x,"E","checked"]-counts[x,"E","ready"]
                     -counts[x,"J","checked"]+counts[x,"J","ready"]) for x,coef in w.items())


def bounds(available, blanks, w, planned):
    observed = reversal(available,w)
    low = high = 0
    for (x,i,t),count in blanks.items():
        v = count*w.get(x,0)*(1 if i=="E" else -1)*(1 if t=="checked" else -1)
        low += min(0,v)
        high += max(0,v)
    return dict(R_min=pp(observed+low,planned),R_max=pp(observed+high,planned))


def summarize(blocks):
    cells, effects, fixed, distribution, routes = [], [], [], [], []
    for (scope,name),group in sorted(parts(blocks).items()):
        counts, by_seed, size, avail, blanks = aggregate(group)
        n = sum(size.values())
        label = dict(scope=scope,group=name,planned=384 if scope=="matched" else len(group),n=n)
        for x in CELLS:
            for i in LANG:
                check, ready = [counts[x,i,t] for t in m.LINES]
                cells.append(dict(**label,cell=x,insert=i,checked_S=check,ready_S=ready,
                                  checked_pct=pp(check,n),ready_pct=pp(ready,n),gap=pp(check-ready,n)))
        for term,weights in CONTRASTS.items():
            loo = []
            if scope == "order" and n:
                total = reversal(counts,weights)
                for s,num in size.items():
                    if n > num:
                        loo.append(pp(total-reversal(by_seed[s],weights),n-num))
            effects.append(dict(**label,term=term,**contrast(counts,weights,n),
                                **(bounds(avail,blanks,weights,len(group)) if scope!="matched"
                                   else dict(R_min="",R_max="")),
                                omit_min=min(loo,default=""),omit_max=max(loo,default="")))
        if scope in ("order","matched","half","policy"):
            def raw_change(x,y):
                return contrast(counts, {x:-1,y:1}, 100)
            routes.extend(dict(**label,**row) for row in paths(AXES, raw_change, pp, n))
            for a in AXES:
                for x,y in edges(a):
                    fixed.append(dict(**label,axis=a,start=x,end=y,
                                      **contrast(counts,{x:-1,y:1},n)))
        if scope == "order":
            for f in FIELDS:
                ct = Counter(b[f] for _,b in group if b[f])
                distribution.append(dict(order=name,cell=f[0],insert=f[1],sentence=f[2],
                                         valid=sum(ct.values()),**{v:ct[v] for v in CODES.values()}))
    save("gaps",cells)
    save("effects",effects)
    save("backgrounds",fixed)
    save("actions",distribution)
    save("paths",routes)


def run(blocks):
    save("blocks",[dict(order=o,policy=p,temp=t,seed=s,complete=int(all(b.values())),
                        **{"_".join(f):b[f] for f in FIELDS}) for (o,p,t,s),b in blocks.items()])
    summarize(blocks)


def main():
    m.configure()
    receipts,rows = [],[]
    for panel in m.PANELS:
        obs,seal = m.verified(panel)
        rows.extend(obs.values())
        receipts.append(dict(panel=panel,attempted=len(obs),valid=seal["request_status"].get("completed",0),
                             invalid=seal["request_status"].get("invalid_output",0),
                             usd=seal["estimated_usd"],unmetered_cap=seal["unmetered_cap_usd"],
                             sha256=seal["observations_sha256"]))
    blocks = make_blocks(rows)
    save("coverage",receipts)
    run(blocks)
    print(Counter(r["status"] for r in rows),sum(all(b.values()) for b in blocks.values()),"complete")
    print("Metered USD",round(sum(s["usd"] for s in receipts),8),"unmetered reserve",
          round(sum(s["unmetered_cap"] for s in receipts),8))


if __name__ == "__main__":
    main()
