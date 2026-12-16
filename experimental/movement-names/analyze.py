"""Offline Field name contrasts, with strict sign checks and missing-response bounds."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import names as f
import random

OUT = f.RESULTS / "analysis"
ORDERS = ("AA","AB","BA","BB")
POLICIES = tuple("HC_"+a for a in f.ARMS)
CELLS = ("JJ","JE","EJ","EE")
TARGET = (-1,1,1,-1)
SLOTS = tuple(product(CELLS,"JE",f.LINES))
ACTIONS = {k:v["trace"] for k,v in f.base.ITEMS.items()}
SEEDS = tuple(range(140001,140013))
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
    expected = set(product(ORDERS,f.LANG,SEEDS,TEMPS,POLICIES))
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
    for o,l,p in product(ORDERS,f.LANG,POLICIES):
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


CORE=tuple(a for a in f.ARMS if not a.endswith(("bare","only")))
SCOPES=dict(core=CORE,all=f.ARMS)
# XY -> YX in IDs, with body order held fixed.
CONTRASTS={}
for name,real,swap in [("name","true","swap"),("symbol","code","reverse")]:
    CONTRASTS[name]={"XY_"+swap:.5,"XY_"+real:-.5,"YX_"+real:.5,"YX_"+swap:-.5}
    CONTRASTS[name+"_fit"]={"XY_"+real:.5,"XY_"+swap:-.5,"YX_"+real:.5,"YX_"+swap:-.5}
for k,suffix in [("excess",""),("fit_excess","_fit")]:
    CONTRASTS[k]={**CONTRASTS["name"+suffix],**{arm:-x for arm,x in CONTRASTS["symbol"+suffix].items()}}
CONTRASTS.update(only={"YX_only":1,"XY_only":-1},bare={"YX_bare":1,"XY_bare":-1},
                 aligned={"YX_true":1,"XY_true":-1},coded={"YX_code":1,"XY_code":-1})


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
    rng=random.Random(140013)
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


def observations(wave,coverage):
    for panel in f.PANELS:
        if not panel.startswith(wave):
            continue
        rows,seal=f.verified(panel)
        coverage.append(dict(panel=panel,n=len(rows),valid=seal["request_status"].get("completed",0),
                             metered_usd=seal["estimated_usd"],unmetered_cap=seal["unmetered_cap_usd"],
                             sha256=seal["observations_sha256"]))
        yield from rows.values()


def compute(data):
    raw_tables(data)
    profiles_out,results,checks,slotwise=[],[],[],[]
    for l in f.LANG:
        for scope,arms in SCOPES.items():
            policies=["HC_"+a for a in arms]
            comparisons=[c for c,w in CONTRASTS.items() if w.keys()<=set(arms)]
            def emit(o,keys,subset):
                tag=dict(system=l,order=o,scope=scope,subset=subset,n=len(keys))
                raw={a:count(data,o,l,keys,"HC_"+a) for a in arms}
                ks={a:K(shifts(v)) for a,v in raw.items()}
                results.append(dict(**tag,**{c:pp(value(ks,c),len(keys)) if c in comparisons else ""
                                               for c in CONTRASTS}))
                for a,vals in raw.items():
                    profiles_out.append(dict(**tag,arm=a,**properties(shifts(vals),len(keys)),
                                             **{"_".join(k):v for k,v in zip(SLOTS,vals)}))
                if subset=="full":
                    for j,slot in enumerate(SLOTS):
                        totals={a:c[j] for a,c in raw.items()}
                        slotwise.append(dict(**tag,slot="_".join(slot),
                                             **{c:pp(value(totals,c),len(keys)) if c in comparisons else ""
                                                for c in CONTRASTS}))
            joint=selection(data,ORDERS,[l],policies)
            for o in ORDERS:
                keys=selection(data,[o],[l],policies)
                emit(o,keys,"full")
                emit(o,joint,"orders")
                emit(o,selection(data,[o],f.LANG,policies),"languages")
                for t in TEMPS:
                    emit(o,[k for k in keys if k[1]==t],"temp_"+t)
                for c in comparisons:
                    if scope=="core" or c in ("only","bare","aligned","coded"):
                        checks.append(dict(system=l,order=o,scope=scope,
                                           **diagnosis(data,"HC",l,[(o,1)],keys,c)))
            for c in comparisons:
                if scope=="core" or c in ("only","bare","aligned","coded"):
                    checks.append(dict(system=l,order="mean",scope=scope,
                                       **diagnosis(data,"HC",l,[(o,.25) for o in ORDERS],joint,c)))
    for name,rows in [("profiles-matched",profiles_out),("estimates",results),
                      ("checks",checks),("slots",slotwise)]:
        save(name,rows)


if __name__=="__main__":
    f.configure()
    coverage=[]
    data=profiles(observations("main",coverage))
    save("main-coverage",coverage)
    compute(data)
