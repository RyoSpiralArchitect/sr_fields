"""Offline Field sequence effects, with strict sign checks and missing-response bounds."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sequence as f
import random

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


def diagnostics(data,terms,keys,policies):
    """Linear combination of paired changes. Resample once per matched cluster."""
    def score(k):
        return sum(sign*w*K(shifts(count(data,o,l,[k],p)))
                   for sign,o,l in terms for p,w in zip(policies,(-1,1)))
    groups = []
    for seed in SEEDS:
        subset = [k for k in keys if k[0]==seed]
        groups.append((sum(map(score,subset)),len(subset)))

    def avg(rows):
        return pp(sum(x for x,n in rows),sum(n for x,n in rows))

    def percentile(i):
        return "" if not draws else draws[i*len(draws)//4000]

    rng = random.Random(138013)
    draws = sorted(v for _ in range(4000) if (v:=avg(rng.choices(groups,k=12)))!="")
    omit = [avg(groups[:j]+groups[j+1:]) for j in range(len(groups))]
    lo = hi = 0
    for sign,o,l in terms:
        for p,w in zip(policies,(-1,1)):
            b0,b1 = bounds(data,o,l,p)
            lo,hi = (lo+b0,hi+b1) if sign*w>0 else (lo-b1,hi-b0)
    checks = dict(first=avg(groups[:6]),last=avg(groups[6:]),
                  omit_low=min(omit) if "" not in omit else "",
                  omit_high=max(omit) if "" not in omit else "",
                  missing_low=pp(lo,48),missing_high=pp(hi,48),
                  seed_low=percentile(99),seed_high=percentile(3899))
    v = avg(groups)
    stable = int(len(draws)==4000 and v!="" and all(x!="" and x*v>0 for x in checks.values()))
    return dict(n=len(keys),estimate=v,**checks,draws=len(draws),directional=stable)


def run(data):
    raw_tables(data)
    transitions=[]
    effects,counts,checks,gaps,controls,context,components = [],[],[],[],[],[],[]
    for pair in f.PAIRS:
        arms = f.arms(pair)
        active = arms[-2:]

        def emit(l,o,scope,ok,policies=active):
            tag = dict(pair=pair,system=l,order=o,scope=scope,n=len(ok))
            block = [count(data,o,l,ok,p) for p in policies]
            ts = [shifts(c) for c in block]
            for p,t,c in zip(policies,ts,block):
                counts.append(dict(**tag,policy=p,**properties(t,len(ok)),
                                   **{"_".join(slot):x for slot,x in zip(SLOTS,c)}))
            x,y = ts[-2:]
            full = len(policies)==5
            def delta(j,i):
                return pp(K(ts[j])-K(ts[i]),len(ok)) if full else ""
            def score(i):
                return pp(K(ts[i]),len(ok)) if full or i<0 else ""
            effects.append(dict(**tag,common=score(0),empty=score(1),neutral=score(2),
                                XY=score(-2),YX=score(-1),R=pp(K(y)-K(x),len(ok)),
                                wrapper=delta(1,0),neutral_empty=delta(2,1),
                                XY_neutral=delta(3,2),YX_neutral=delta(4,2),
                                **{"R_"+name:pp(b-a,len(ok)) for name,a,b in zip(CELLS,x,y)},
                                XY_match=properties(x,len(ok))["match"],
                                YX_match=properties(y,len(ok))["match"]))
            return block

        for l in f.LANG:
            two = ["BA","BB"]
            ok = selection(data,two,[l],active)
            full = selection(data,two,[l],arms)
            for scope,subset in (("BA_BB",ok),("controls_BA_BB",full),("all_slots",SETTINGS)):
                for o in two:
                    for j,(cell,q,line) in enumerate(SLOTS):
                        table=Counter(tuple(data[o,l,s,t,p][j] or "missing" for p in active)
                                      for s,t in subset)
                        for (x,y),n in sorted(table.items()):
                            transitions.append(dict(pair=pair,system=l,order=o,scope=scope,cell=cell,
                                                    question=q,sentence=line,XY=x,YX=y,count=n))
            four = selection(data,ORDERS,[l],active)
            for o in ORDERS:
                single = selection(data,[o],[l],active)
                single_full = selection(data,[o],[l],arms)
                emit(l,o,"active",single)
                emit(l,o,"controls",single_full,arms)
                emit(l,o,"four_orders",four)
                emit(l,o,"languages",selection(data,[o],f.LANG,active))
                checks.append(dict(pair=pair,system=l,order=o,
                                   **diagnostics(data,[(1,o,l)],single,active)))
                for label,i,j in (("wrapper",0,1),("neutral_empty",1,2),("XY_neutral",2,3),("YX_neutral",2,4)):
                    controls.append(dict(pair=pair,system=l,order=o,contrast=label,
                                         **diagnostics(data,[(1,o,l)],single_full,(arms[i],arms[j]))))
            terms = [(1,"BB",l),(-1,"BA",l)]
            context.append(dict(pair=pair,system=l,contrast="first_menu",
                                **diagnostics(data,terms+[(-1,"AB",l),(1,"AA",l)],four,active)))
            for scope,keys in [("BA_BB",ok),("controls_BA_BB",full),
                               ("first",[k for k in ok if k[0] in SEEDS[:6]]),
                               ("last",[k for k in ok if k[0] in SEEDS[6:]]),
                               *((f"temp_{t}",[k for k in ok if k[1]==t]) for t in TEMPS)]:
                policies = arms if scope=="controls_BA_BB" else active
                a,b = [emit(l,o,scope,keys,policies) for o in two]
                if scope!="BA_BB":
                    continue
                def diff(block):
                    return pp(K(shifts(block[1]))-K(shifts(block[0])),len(keys))
                gaps.append(dict(pair=pair,system=l,BA=diff(a),BB=diff(b),
                                 **diagnostics(data,terms,keys,active)))
                for j,(cell,q,line) in enumerate(SLOTS):
                    x,y,u,v = a[0][j],a[1][j],b[0][j],b[1][j]
                    components.append(dict(pair=pair,system=l,cell=cell,question=q,sentence=line,n=len(ok),
                                           BA_XY=x,BA_YX=y,BB_XY=u,BB_YX=v,
                                           BA_delta=pp(y-x,len(ok)),BB_delta=pp(v-u,len(ok)),
                                           weight=WEIGHTS[j],gap_term=pp(WEIGHTS[j]*(v-u-y+x),len(ok))))
        keys = selection(data,["BA","BB"],f.LANG,active)
        terms = [(1,"BB","en"),(-1,"BA","en"),(-1,"BB","ja"),(1,"BA","ja")]
        context.append(dict(pair=pair,system="both",contrast="language",
                            **diagnostics(data,terms,keys,active)))
        for sign,o,l in terms:
            emit(l,o,"bilingual_BA_BB",keys)
    save("transitions",transitions)
    for name,rows in [("effects",effects),("paired",counts),("order-gap",gaps),("components",components),
                      ("single-order-checks",checks),("controls",controls),("context",context)]:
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
