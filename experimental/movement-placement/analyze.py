"""Offline Field placement and label effects, with strict sign checks and missing-response bounds."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import placement as f
import random

OUT = f.RESULTS / "analysis"
ORDERS = ("BA","BB")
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


# Coefficients are written for the literal order in f.ARMS.
SCOPES = {"direct":f.ARMS[:2], "position":f.ARMS[:8],
          "names":f.ARMS[:2]+f.ARMS[-2:], "joint":f.ARMS}
CONTRASTS = dict(
    D={"YX":1,"XY":-1},
    Xshift={"VX":1,"XV":-1}, Yshift={"YU":1,"UY":-1},
    N={"VU":1,"UV":-1},
    prediction={"VX":1,"XV":-1,"YU":1,"UY":-1,"VU":-1,"UV":1},
    H={"YX":1,"XY":-1,"VX":-1,"XV":1,"YU":-1,"UY":1,"VU":1,"UV":-1},
    F={"XYswap":1,"XY":-1}, G={"YXswap":1,"YX":-1},
    identifier={"XYswap":.5,"XY":-.5,"YXswap":-.5,"YX":.5},
    body={"YX":.5,"XY":-.5,"XYswap":-.5,"YXswap":.5},
    mismatch={"XYswap":.5,"XY":-.5,"YXswap":.5,"YX":-.5})
CHECKS = {"direct":["D"],"position":["H","Xshift","Yshift","N"],
          "names":["F","G","identifier","body","mismatch"]}


def value(vals,contrast):
    return sum(vals[k]*w for k,w in CONTRASTS[contrast].items())


def diagnosis(data,pair,l,orders,ok,contrast,slot=None):
    pol=CONTRASTS[contrast]
    terms=[(o,pair+"_"+arm,w*sign) for o,sign in orders for arm,w in pol.items()]
    def score(k):
        if slot is not None:
            return sum(w*(data[o,l,*k,p][slot]=="S") for o,p,w in terms)
        return sum(w*K(shifts(count(data,o,l,[k],p))) for o,p,w in terms)
    groups=[]
    for seed in SEEDS:
        keys=[k for k in ok if k[0]==seed]
        groups.append((sum(map(score,keys)),len(keys)))
    def avg(rows):
        return pp(sum(r[0] for r in rows),sum(r[1] for r in rows))
    rng=random.Random(139013)
    draws=sorted(x for _ in range(4000) if (x:=avg(rng.choices(groups,k=12)))!="")
    omit=[avg(groups[:j]+groups[j+1:]) for j in range(len(groups))]
    lo=hi=0
    for o,p,w in terms:
        if slot is None:
            b0,b1=bounds(data,o,l,p)
        else:
            observed=[data[o,l,*k,p][slot] for k in SETTINGS]
            b0=observed.count("S")
            b1=b0+observed.count("")
        lo+=min(w*b0,w*b1)
        hi+=max(w*b0,w*b1)
    checks=dict(first=avg(groups[:6]),last=avg(groups[6:]),
                omit_low=min(omit) if "" not in omit else "",omit_high=max(omit) if "" not in omit else "",
                missing_low=pp(lo,len(SETTINGS)),missing_high=pp(hi,len(SETTINGS)),
                seed_low=draws[99] if len(draws)==4000 else "",
                seed_high=draws[3899] if len(draws)==4000 else "")
    v=avg(groups)
    stable=int(v!="" and all(x!="" and x*v>0 for x in checks.values()))
    return dict(contrast=contrast,n=len(ok),estimate=v,**checks,draws=len(draws),directional=stable)


def run(data):
    raw_tables(data)
    profiles,results,checks,slots,orders=[],[],[],[],[]
    for pair,l in product(f.PAIRS,f.LANG):
        for scope,arms in SCOPES.items():
            policies=[pair+"_"+a for a in arms]
            def emit(o,keys,label,subset):
                n=len(keys)
                tag=dict(pair=pair,system=l,order=o,scope=label,subset=subset,n=n)
                counts={k:count(data,o,l,keys,p) for k,p in zip(arms,policies)}
                values={k:K(shifts(c)) for k,c in counts.items()}
                results.append(dict(**tag,**{name:pp(value(values,name),n) if pol.keys()<=values.keys()
                                             else "" for name,pol in CONTRASTS.items()}))
                for k,c in counts.items():
                    profiles.append(dict(**tag,arm=k,**properties(shifts(c),n),
                                         **{"_".join(slot):x for slot,x in zip(SLOTS,c)}))
                if subset=="all" and label==scope:
                    for j,slot in enumerate(SLOTS):
                        raw={arm:c[j] for arm,c in counts.items()}
                        slots.append(dict(**tag,slot="_".join(slot),
                                          **{a:raw.get(a,"") for a in f.ARMS},
                                          **{"delta_"+name:pp(value(raw,name),n) if pol.keys()<=raw.keys()
                                             else "" for name,pol in CONTRASTS.items()}))
                return values
            for o in ORDERS:
                ok=selection(data,[o],[l],policies)
                for subset,keys in [("all",ok),("first",[k for k in ok if k[0] in SEEDS[:6]]),
                                     ("last",[k for k in ok if k[0] in SEEDS[6:]]),
                                     *((f"temp_{t}",[k for k in ok if k[1]==t]) for t in TEMPS)]:
                    emit(o,keys,scope,subset)
                for name in CHECKS.get(scope,[]):
                    checks.append(dict(pair=pair,system=l,order=o,scope=scope,
                                       **diagnosis(data,pair,l,[(o,1)],ok,name)))
            common=selection(data,ORDERS,[l],policies)
            vals=[emit(o,common,"paired_"+scope,"all") for o in ORDERS]
            for name in CHECKS.get(scope,[]):
                orders.append(dict(pair=pair,system=l,scope=scope,
                                   BA=pp(value(vals[0],name),len(common)),
                                   BB=pp(value(vals[1],name),len(common)),
                                   **diagnosis(data,pair,l,[("BB",1),("BA",-1)],common,name)))
    for name,rows in [("paired",profiles),("estimates",results),("checks",checks),
                      ("slot-effects",slots),("order-gap",orders)]:
        save(name,rows)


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
