"""Offline paired Field interactions, with strict sign checks and missing-response bounds."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pairs as f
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


SIGNS = (1,-1,-1,1)


def interaction(v):
    common,x,y,both = v
    return (both-x)-(y-common)


def diagnostics(data,terms,keys,policies):
    """Linear combination of interactions. Resample once per matched cluster."""
    def score(k):
        return sum(sign*interaction([K(shifts(count(data,o,l,[k],p))) for p in policies])
                   for sign,o,l in terms)
    groups = []
    for seed in SEEDS:
        subset = [k for k in keys if k[0]==seed]
        groups.append((sum(map(score,subset)),len(subset)))

    def avg(rows):
        return pp(sum(x for x,n in rows),sum(n for x,n in rows))

    def percentile(i):
        return "" if not draws else draws[i*len(draws)//4000]

    rng = random.Random(137013)
    draws = sorted(v for _ in range(4000) if (v:=avg(rng.choices(groups,k=12)))!="")
    omit = [avg(groups[:j]+groups[j+1:]) for j in range(len(groups))]
    lo = hi = 0
    for sign,o,l in terms:
        for p,w in zip(policies,SIGNS):
            b0,b1 = bounds(data,o,l,p)
            lo,hi = (lo+b0,hi+b1) if sign*w>0 else (lo-b1,hi-b0)
    checks = dict(first=avg(groups[:6]),last=avg(groups[6:]),
                  omit_low=min(omit) if "" not in omit else "",
                  omit_high=max(omit) if "" not in omit else "",
                  missing_low=pp(lo,48),missing_high=pp(hi,48),
                  seed_low=percentile(99),seed_high=percentile(3899))
    v = avg(groups)
    stable = int(len(draws)==4000 and v!="" and all(x!="" and x*v>0 for x in checks.values()))
    return dict(n=len(keys),I=v,**checks,draws=len(draws),directional=stable)


def bounded_prediction(counts,n):
    """Secondary sensitivity only. Clip each predicted stop rate to [0, 1]."""
    predicted = [x+y-base for base,x,y,both in zip(*counts)]
    clipped = [max(0,min(k,n)) for k in predicted]
    return (sum(k<0 for k in predicted),sum(k>n for k in predicted),
            K(shifts(counts[-1]))-K(shifts(clipped)))


def describe(data,o,l,keys,policies):
    n = len(keys)
    counts = [count(data,o,l,keys,p) for p in policies]
    ts = list(map(shifts,counts))
    b,x,y,z = map(K,ts)
    terms = [interaction(col) for col in zip(*ts)]
    below,above,residual = bounded_prediction(counts,n)
    return dict(n=n,common=pp(b,n),only_x=pp(x,n),only_y=pp(y,n),both=pp(z,n),
                add_x=pp(x-b,n),add_y=pp(y-b,n),predicted_change=pp(x+y-2*b,n),
                observed_change=pp(z-b,n),predicted_K=pp(x+y-b,n),I=pp(interaction((b,x,y,z)),n),
                below_zero=below,above_one=above,clipped_I=pp(residual,n),
                **{"I_"+c:pp(value,n) for c,value in zip(CELLS,terms)},
                **{key+"_match":properties(t,n)["match"] for key,t in
                   zip(("common","x","y","both"),ts)}),counts


def contextual_gaps(data):
    """Compare order gaps across first menus and across system languages."""
    rows = []
    for pair in f.PAIRS:
        policies = f.arms(pair)
        for name,tag,groups in [
            ("first_menu",lang,[("AA",lang),("AB",lang),("BA",lang),("BB",lang)]) for lang in f.LANG
        ] + [("system","both",[("BA","ja"),("BB","ja"),("BA","en"),("BB","en")])]:
            keys = [(s,t) for s,t in SETTINGS if all(all(data[o,l,s,t,p])
                    for (o,l),p in product(groups,policies))]
            terms = [(w,o,l) for w,(o,l) in zip(SIGNS,groups)]
            checks = diagnostics(data,terms,keys,policies)
            totals = [interaction([K(shifts(count(data,o,l,keys,p))) for p in policies])
                      for o,l in groups]
            left = pp(totals[1]-totals[0],len(keys))
            right = pp(totals[3]-totals[2],len(keys))
            rows.append(dict(pair=pair,contrast=name,system=tag,left=left,right=right,**checks))
    save("context",rows)


def run(data):
    raw_tables(data)
    contextual_gaps(data)
    effects,paired,diagnostics_rows,gaps,components = [],[],[],[],[]
    for pair in f.PAIRS:
        policies = f.arms(pair)

        def emit(o,l,scope,keys):
            tag = dict(pair=pair,system=l,order=o,scope=scope)
            result,counts = describe(data,o,l,keys,policies)
            effects.append(dict(**tag,**result))
            for p,c in zip(policies,counts):
                paired.append(dict(**tag,policy=p,n=len(keys),**properties(shifts(c),len(keys)),
                                   **{"_".join(k):v for k,v in zip(SLOTS,c)}))
            return result,counts

        for l in f.LANG:
            for o in ORDERS:
                keys = selection(data,[o],[l],policies)
                emit(o,l,"single_order",keys)
                diagnostics_rows.append(dict(pair=pair,system=l,order=o,
                                              **diagnostics(data,[(1,o,l)],keys,policies)))
                emit(o,l,"four_orders",selection(data,ORDERS,[l],policies))
                emit(o,l,"languages",selection(data,[o],f.LANG,policies))
            ok = selection(data,["BA","BB"],[l],policies)
            diag = diagnostics(data,[(1,"BB",l),(-1,"BA",l)],ok,policies)
            for scope,keys in [("BA_BB",ok),("first",[k for k in ok if k[0] in SEEDS[:6]]),
                               ("last",[k for k in ok if k[0] in SEEDS[6:]]),
                               *((f"temp_{t}",[k for k in ok if k[1]==t]) for t in TEMPS)]:
                a,ac = emit("BA",l,scope,keys)
                b,bc = emit("BB",l,scope,keys)
                if scope!="BA_BB":
                    continue
                n = len(keys)
                gap_clipped = bounded_prediction(bc,n)[2]-bounded_prediction(ac,n)[2]
                gaps.append(dict(pair=pair,system=l,BA=a["I"],BB=b["I"],**diag,
                                 BA_clipped=a["clipped_I"],BB_clipped=b["clipped_I"],
                                 clipped_gap=pp(gap_clipped,n)))
                for j,(cell,q,line) in enumerate(SLOTS):
                    ca = [c[j] for c in ac]
                    cb = [c[j] for c in bc]
                    ia,ib = interaction(ca),interaction(cb)
                    components.append(dict(pair=pair,system=l,cell=cell,question=q,sentence=line,
                                           n=n,**{o+"_"+k:v for o,vals in (("BA",ca),("BB",cb))
                                                  for k,v in zip(("common","x","y","both"),vals)},
                                           BA_rate_I=pp(ia,n),BB_rate_I=pp(ib,n),
                                           weight=WEIGHTS[j],gap_term=pp(WEIGHTS[j]*(ib-ia),n)))
    for name,rows in [("effects",effects),("paired",paired),("single-order-checks",diagnostics_rows),
                      ("order-gap",gaps),("components",components)]:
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
