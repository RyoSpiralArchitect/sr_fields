"""Offline matched Field effects, with strict sign checks and missing-response bounds."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fields as f

OUT = f.RESULTS / "analysis"
ORDERS = ("AA","AB","BA","BB")
CELLS = ("JJ","JE","EJ","EE")
TARGET = (-1,1,1,-1)
SLOTS = tuple(product(CELLS,"JE",f.LINES))
ACTIONS = {k:v["trace"] for k,v in f.base.ITEMS.items()}
SEEDS = sum(f.PANELS.values(),())
TEMPS = tuple(str(t) for t in f.base.CFG["temperatures"])
SETTINGS = tuple(product(SEEDS,TEMPS))
WEIGHTS = tuple(s*w for s in TARGET for w in (-1,1,1,-1))


def save(name,rows):
    if not rows:
        raise ValueError(name)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(name+".csv")).write_bytes(f.old.readers.csv_bytes(rows))


def pp(x,n):
    return round(100*x/n,6) if n else ""


def profiles(rows):
    data = defaultdict(dict)
    for r in rows:
        k = (r["arm"]+r["second"],r["system"],int(r["seed"]),str(r["temperature"]),r["policy"])
        cell = (r["first_menu"][0]+r["insert"][0]).upper()
        slot = cell,r["question"][0].upper(),r["condition"]
        if slot in data[k]:
            raise ValueError("Duplicate scheduled response")
        data[k][slot] = ACTIONS[r["item"]] if r["status"]=="completed" else ""
    expected = set(product(ORDERS,f.LANG,SEEDS,TEMPS,f.POLICIES))
    if data.keys()!=expected or any(b.keys()!=set(SLOTS) for b in data.values()):
        raise ValueError("Incorrect inventory")
    return {k:tuple(data[k][x] for x in SLOTS) for k in sorted(data)}


def shifts(s):
    return tuple(s[j+2]-s[j+3]-s[j]+s[j+1] for j in range(0,16,4))


def K(t):
    return t[1]-t[0]+t[2]-t[3]


def properties(t,n):
    return {**{x:pp(v,n) for x,v in zip(CELLS,t)}, "K":pp(K(t),n),
            "match":int(all(x*y>0 for x,y in zip(t,TARGET))) if n else "",
            "margin":pp(min(x*y for x,y in zip(t,TARGET)),n)}


def count(data,o,l,keys,p):
    return [sum(data[o,l,s,t,p][j]=="S" for s,t in keys) for j in range(16)]


def bounds(data,o,l,p):
    # The unseen binary stop at each missing position can take either value.
    low = high = 0
    for s,t in SETTINGS:
        for action,w in zip(data[o,l,s,t,p],WEIGHTS):
            if action=="S":
                low += w
                high += w
            elif not action:
                low += min(0,w)
                high += max(0,w)
    return low,high


def arms(field):
    return ("baseline","only_"+field,"without_"+field,"all")


def selection(data,orders,langs,policies):
    return [(s,t) for s,t in SETTINGS if all(all(data[o,l,s,t,p])
           for o,l,p in product(orders,langs,policies))]


def raw_tables(data):
    rows,stats,rates,counts = [],[],[],[]
    for (o,l,s,t,p),b in data.items():
        rows.append(dict(order=o,system=l,seed=s,temp=t,policy=p,complete=int(all(b)),
                         **{"_".join(slot):a for slot,a in zip(SLOTS,b)}))
    for o,l,p in product(ORDERS,f.LANG,f.POLICIES):
        ok = selection(data,[o],[l],[p])
        n = len(ok)
        label = dict(order=o,system=l,policy=p,n=n)
        c = count(data,o,l,ok,p)
        lo,hi = bounds(data,o,l,p)
        omit = [pp(K(shifts(count(data,o,l,rest,p))),len(rest)) for seed in SEEDS
                if (rest:=[k for k in ok if k[0]!=seed])]
        stats.append(dict(**label,**properties(shifts(c),n),min_K=pp(lo,48),max_K=pp(hi,48),
                          omit_min=min(omit,default=""),omit_max=max(omit,default="")))
        for j,(x,q,line) in enumerate(SLOTS):
            ct = Counter(data[o,l,s,t,p][j] for s,t in SETTINGS)
            counts.append(dict(order=o,system=l,policy=p,cell=x,question=q,sentence=line,
                               missing=ct[""],**{v:ct[v] for v in ACTIONS.values()}))
            if line=="checked":
                rates.append(dict(**label,cell=x,question=q,checked_S=c[j],ready_S=c[j+1],
                                  checked_pct=pp(c[j],n),ready_pct=pp(c[j+1],n),gap=pp(c[j]-c[j+1],n)))
    for name,r in [("blocks",rows),("profiles",stats),("rates",rates),("actions",counts)]:
        save(name,r)


def contrasts(data,o,l,keys,policies):
    return [shifts(count(data,o,l,keys,p)) for p in policies]


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b))


def direction(halves):
    if min(halves)>0:
        return "+"
    if max(halves)<0:
        return "-"
    return "mixed"


def effect_tables(data):
    effects,paired,diagnostics,anchors = [],[],[],[]
    for o,l in product(ORDERS,f.LANG):
        both = selection(data,[o],[l],["baseline","all"])
        for name,keys in [("all",both),("first",[k for k in both if k[0]<=136006]),
                          ("last",[k for k in both if k[0]>136006])]:
            for p in ("baseline","all"):
                t = shifts(count(data,o,l,keys,p))
                anchors.append(dict(order=o,system=l,group=name,policy=p,n=len(keys),**properties(t,len(keys))))
        for field in f.NAMES:
            policies = arms(field)
            ok = selection(data,[o],[l],policies)
            halves = [[k for k in ok if (k[0]<=136006)==first] for first in (True,False)]
            subsets = [("primary",ok),("first",halves[0]),("last",halves[1])]
            subsets += [("temp_"+temp,[k for k in ok if k[1]==temp]) for temp in TEMPS]
            subsets += [("orders",selection(data,ORDERS,[l],policies)),
                        ("languages",selection(data,[o],f.LANG,policies))]
            if o in ("BA","BB"):
                subsets.append(("BA_BB",selection(data,["BA","BB"],[l],policies)))
            for scope,keys in subsets:
                n = len(keys)
                label = dict(order=o,system=l,field=field,scope=scope,n=n)
                ts = contrasts(data,o,l,keys,policies)
                for p,t in zip(policies,ts):
                    paired.append(dict(**label,policy=p,**properties(t,n)))
                add = diff(ts[1],ts[0])
                present = diff(ts[3],ts[2])
                match = lambda t: properties(t,n)["match"]
                effects.append(dict(**label,add=pp(K(add),n),remove=pp(-K(present),n),
                                    presence=pp(K(present),n),difference=pp(K(add)-K(present),n),
                                    baseline_match=match(ts[0]),single_match=match(ts[1]),
                                    full_match=match(ts[3]),removed_match=match(ts[2]),
                                    **{"add_"+x:pp(v,n) for x,v in zip(CELLS,add)},
                                    **{"remove_"+x:pp(-v,n) for x,v in zip(CELLS,present)}))
            for kind,p1,p0 in [("add",policies[1],policies[0]),("presence",policies[3],policies[2])]:
                def total(keys):
                    t1,t0 = contrasts(data,o,l,keys,[p1,p0])
                    return K(t1)-K(t0)
                lo1,hi1 = bounds(data,o,l,p1)
                lo0,hi0 = bounds(data,o,l,p0)
                omit = [pp(total(rest),len(rest)) for seed in SEEDS if (rest:=[k for k in ok if k[0]!=seed])]
                diagnostics.append(dict(order=o,system=l,field=field,contrast=kind,n=len(ok),
                                        delta_K=pp(total(ok),len(ok)),min_K=pp(lo1-hi0,48),max_K=pp(hi1-lo0,48),
                                        omit_min=min(omit,default=""),omit_max=max(omit,default=""),
                                        halves=direction([total(z) for z in halves])))
    for name,r in [("effects",effects),("paired",paired),("sensitivity",diagnostics),("anchors",anchors)]:
        save(name,r)


def run(data):
    raw_tables(data)
    effect_tables(data)


def main():
    f.configure()
    coverage = []
    status = Counter()
    def observations():
        for panel in f.PANELS:
            obs,seal = f.verified(panel)
            stats = Counter(r["status"] for r in obs.values())
            status.update(stats)
            coverage.append(dict(panel=panel,attempted=len(obs),valid=stats["completed"],
                                 invalid=stats["invalid_output"],other=len(obs)-stats["completed"]-stats["invalid_output"],
                                 usd=seal["estimated_usd"],reserve=seal["unmetered_cap_usd"],
                                 sha256=seal["observations_sha256"]))
            yield from obs.values()
    data = profiles(observations())
    save("coverage",coverage)
    run(data)
    print(status,sum(all(b) for b in data.values()),"complete profiles")
    print("Metered USD",sum(r["usd"] for r in coverage),"unmetered cap",sum(r["reserve"] for r in coverage))


if __name__=="__main__":
    main()
