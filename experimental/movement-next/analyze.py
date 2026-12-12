"""Recompute paired contrasts and transition matrices from the three public waves."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as s

OUT = s.HERE / "results" / "analysis"
ACTIONS = {k:v["trace"] for k,v in s.base.ITEMS.items()}
PATHS = ["direct","delayed","announced","digit_reason","reason_digit"]


def save(name, rows):
    OUT.mkdir(exist_ok=True)
    (OUT / (name + ".csv")).write_bytes(s.old.readers.csv_bytes(rows))


def block(r):
    return (r["policy"], r["temperature"], r["seed"])


def completed(wave):
    rows, seal = s.checked(wave)
    print(wave, seal["request_status"], seal["estimated_usd"], len(seal["blocked_free_parents"]))
    valid = []
    for r in rows.values():
        if r["status"] == "completed":
            if wave != "why" and r["order"][int(r["position"])-1] != r["item"]:
                raise ValueError("Menu decoding mismatch")
            valid.append(r)
    return valid


def counts(items):
    tally = Counter(items)
    if set(tally) - ACTIONS.keys():
        raise ValueError("Unknown action")
    return dict(n=sum(tally.values()), **{label:tally[k] for k,label in ACTIONS.items()})


def first_summary(first):
    by_setting = defaultdict(dict)
    for r in first:
        by_setting[block(r)][r["task"],r["arm"]] = r["item"]
    full = [d for d in by_setting.values() if len(d)==2*len(s.TASKS)]
    rows = []
    for task in s.TASKS:
        for arm in "AB":
            rows.append(dict(task=task, arm=arm, **counts(d[task,arm] for d in full)))
    save("first", rows)
    strata = defaultdict(list)
    for r in first:
        for temp in ("all", r["temperature"]):
            strata[r["task"],r["policy"],temp].append(r["item"])
    save("first-strata",[dict(task=t,policy=p,temperature=temp,**counts(v))
                         for (t,p,temp),v in sorted(strata.items())])


def cohort(r):
    return "scripted" if r["task"]=="fixed" else "free"


def matrices(data):
    groups = defaultdict(list)
    for r in data:
        for a,b in [(r["arm"],r["second"]), ("both","same" if r["arm"]==r["second"] else "swap")]:
            for initial in (ACTIONS[r["initial"]], "any"):
                groups[cohort(r),r["path"],a,b,initial].append(r["item"])
    save("transitions", [dict(sample=c,path=p,arm=a,second=b,initial=i,**counts(items))
                         for (c,p,a,b,i),items in sorted(groups.items())])


def compare(pairs):
    n = len(pairs)
    gain = sum(a!="3" and b=="3" for a,b in pairs)
    loss = sum(a=="3" and b!="3" for a,b in pairs)
    return dict(n=n, forward_before=sum(a=="3" for a,b in pairs),
                forward_after=sum(b=="3" for a,b in pairs), gain=gain, loss=loss,
                delta_pp=round(100*(gain-loss)/n,3) if n else "",
                changed=sum(a!=b for a,b in pairs))


def paired(data):
    forks = defaultdict(dict)
    for r in data:
        if r["path"] in ("direct","delayed"):
            forks[r["parent"],r["second"]][r["path"]] = r
    subsets = defaultdict(list)
    detail, shifts = [], Counter()
    for key, d in sorted(forks.items()):
        if len(d)!=2:
            continue
        x, y = d["direct"], d["delayed"]
        if x["initial"]!=y["initial"] or x["reason_id"] or not y["reason_id"]:
            raise ValueError("Invalid fork")
        i, a, b = x["initial"], x["item"], y["item"]
        kind = "same" if x["arm"]==x["second"] else "swap"
        sample = cohort(x)
        detail.append(dict(sample=sample, parent=x["parent"], order=kind, arm=x["arm"],
                           second=x["second"], initial=ACTIONS[i], direct=ACTIONS[a], delayed=ACTIONS[b],
                           policy=x["policy"], temperature=x["temperature"], seed=x["seed"]))
        shifts[sample,kind,ACTIONS[i],ACTIONS[a],ACTIONS[b]] += 1
        for factor, group in [("total","all"), ("initial", ACTIONS[i]), ("policy", x["policy"]),
                              ("temperature",x["temperature"]), ("arm",x["arm"]), ("seed",x["seed"])]:
            subsets[sample,kind,factor,group].append((a,b,x["seed"]))
            if factor in ("policy","temperature","arm"):
                subsets[sample,kind,ACTIONS[i]+"_"+factor,group].append((a,b,x["seed"]))
    save("pairs", detail)
    save("rerouting",[dict(sample=c, order=o, initial=i, direct=a, delayed=b,n=n)
                      for (c,o,i,a,b),n in sorted(shifts.items())])
    results = []
    for (c,o,f,g), rows in sorted(subsets.items()):
        stats = compare([(a,b) for a,b,_ in rows])
        lo, hi = "", ""
        if f=="total":
            drop = [compare([(a,b) for a,b,z in rows if z!=t])["delta_pp"]
                    for t in sorted(set(z for _,_,z in rows))]
            lo, hi = min(drop), max(drop)
        results.append(dict(sample=c,order=o,factor=f,group=g,**stats,omit_seed_min=lo,omit_seed_max=hi))
    save("paired", results)


def order_comparison(data):
    groups = defaultdict(lambda:defaultdict(dict))
    for r in data:
        groups[cohort(r),r["path"]][block(r)][r["arm"]+r["second"]] = r["item"]
    results = []
    for (sample,path), g in sorted(groups.items()):
        full = [d for d in g.values() if len(d)==4]
        for which, left,right in [("first","AA","BA"),("first","AB","BB"),
                                 ("second","AA","AB"),("second","BA","BB")]:
            pairs = [(d[left],d[right]) for d in full]
            results.append(dict(sample=sample,path=path,vary=which,before=left,after=right,
                                **compare(pairs)))
    save("orders",results)


def paths(data):
    # Use complete five-way sets within each initial menu. One observation per path per set.
    groups = defaultdict(dict)
    for r in data:
        if cohort(r)=="free":
            kind = "same" if r["arm"]==r["second"] else "swap"
            groups[kind,block(r),r["arm"]][r["path"]] = r
    stats = []
    for kind in ["same","swap"]:
        sets = [d for (o,_,_),d in groups.items() if o==kind and set(d)==set(PATHS)]
        for path in PATHS:
            rows = [d[path] for d in sets]
            for turn in ["initial","item"]:
                stats.append(dict(order=kind,path=path,turn=turn,**counts(r[turn] for r in rows)))
    save("paths",stats)


if __name__=="__main__":
    s.configure()
    first = completed("first")
    first_summary(first)
    completed("why")
    data = completed("next")
    matrices(data)
    paired(data)
    order_comparison(data)
    paths(data)
