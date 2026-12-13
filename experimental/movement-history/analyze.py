"""Offline response contrasts for the frozen history interventions."""
from collections import defaultdict, Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history as h

OUT = h.RESULTS / "analysis"
ARMS = h.ARMS
ORDERS = ("AA", "AB", "BA", "BB")
LNG = "JE"
CELLS = ("JJ","JE","EJ","EE")
SIGNS = (-1,1,1,-1)
NAMES = {k:v["trace"] for k,v in h.base.ITEMS.items()}
FIELDS = tuple((v,l+i,q,t) for v,l,i,q,t in product(ARMS,LNG,LNG,LNG,h.LINES))
BARE = tuple(("number","-"+i,q,t) for i,q,t in product(LNG,LNG,h.LINES))
BASE = FIELDS[:16]


def save(name, rows):
    if not rows:
        raise ValueError(name)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(name+".csv")).write_bytes(h.old.readers.csv_bytes(rows))


def pct(v,n):
    return round(100*v/n,6) if n else ""


def blocks(rows):
    data = defaultdict(dict)
    for r in rows:
        k = (r["arm"]+r["second"],r["policy"],str(r["temperature"]),int(r["seed"]))
        f = (r["variant"],r["first_menu"][0].upper()+r["insert"][0].upper(),
             r["question"][0].upper(),r["condition"])
        if f in data[k]:
            raise ValueError("Duplicate scheduled cell")
        data[k][f] = NAMES[r["item"]] if r["status"]=="completed" else ""
    if len(data)!=2304 or any(set(b)!=set(BARE if o.startswith("-") else FIELDS)
                              for (o,*_),b in data.items()):
        raise ValueError("Incomplete inventory")
    return dict(sorted(data.items()))


def strata(k):
    o,p,t,s = k
    half = "first" if s<=135024 else "last"
    return [("order",o),("half",o+"_"+half),("policy",o+"_"+p),("temp",o+"_"+t),
            ("policy_temp",o+"_"+p+"_"+t)]


def groups(data):
    parts = defaultdict(list)
    for (o,p,t,s),b in data.items():
        if o.startswith("-"):
            continue
        bare = data["-"+o[1],p,t,s]
        matched = all(all(data[x,p,t,s].values()) for x in ORDERS)
        for group in strata((o,p,t,s))+[("matched",o)]:
            if group[0]!="matched" or matched:
                parts[group].append((s,b,bare))
            else:
                parts[group]
    return parts


def count_stops(sample):
    return Counter(f for b in sample for f,v in b.items() if v=="S")


def shift(ct,v,x):
    return (ct[v,x,"E","checked"]-ct[v,x,"E","ready"]-
            ct[v,x,"J","checked"]+ct[v,x,"J","ready"])


def K(ct,v):
    return sum(sign*shift(ct,v,x) for sign,x in zip(SIGNS,CELLS))


def profile(ct,v,n):
    turns = [shift(ct,v,x) for x in CELLS]
    return {**{x:pct(delta,n) for x,delta in zip(CELLS,turns)},
            "K":pct(K(ct,v),n),
            "retained":int(all(d*s>0 for d,s in zip(turns,SIGNS))) if n else ""}


def rates(label,ct,v,n,cells):
    for x,q in product(cells,LNG):
        c,r = (ct[v,x,q,t] for t in h.LINES)
        yield dict(**label,variant=v,cell=x,question=q,checked_S=c,ready_S=r,
                   checked_pct=pct(c,n),ready_pct=pct(r,n),gap=pct(c-r,n))


def extremes(avail,empty,v,reference=False):
    # K's linear weights are ±1. The delta uses the opposite weights on original.
    value = K(avail,v)
    if reference:
        if v=="original":
            return 0,0
        value -= K(avail,"original")
    low = high = value
    for (a,x,q,t),num in empty.items():
        if a!=v and not (reference and a=="original"):
            continue
        w = SIGNS[CELLS.index(x)]*(1 if q=="E" else -1)*(1 if t=="checked" else -1)
        w *= 1 if a==v else -1
        low += min(0,w*num)
        high += max(0,w*num)
    return low,high


def main_tables(data):
    outcomes,details,deletions,delete_rates,by_seed,pairs = [],[],[],[],[],[]
    for (scope,name),group in sorted(groups(data).items()):
        selected = [(s,b) for s,b,_ in group if all(b.values())]
        n = len(selected)
        planned = 384 if scope=="matched" else len(group)
        label = dict(scope=scope,group=name,planned=planned,n=n)
        ct = count_stops(b for _,b in selected)
        avail = count_stops(b for _,b,_ in group)
        empty = Counter(f for _,b,_ in group for f,x in b.items() if not x)
        seed_counts = defaultdict(Counter)
        size = Counter()
        for s,b in selected:
            size[s]+=1
            seed_counts[s].update(k for k,x in b.items() if x=="S")
        for v in ARMS:
            values = profile(ct,v,n)
            delta = K(ct,v)-K(ct,"original")
            leave,leave_delta = [],[]
            if scope=="order":
                for seed,sub in seed_counts.items():
                    row = profile(sub,v,size[seed])
                    by_seed.append(dict(order=name,seed=seed,n=size[seed],variant=v,**row))
                    if n>size[seed]:
                        leave.append(pct(K(ct,v)-K(sub,v),n-size[seed]))
                        leave_delta.append(pct(delta-K(sub,v)+K(sub,"original"),n-size[seed]))
            lower,upper = extremes(avail,empty,v)
            dl,du = extremes(avail,empty,v,True)
            bounds_n = planned if scope!="matched" else 0
            outcomes.append(dict(**label,variant=v,**values,delta_K=pct(delta,n),
                                 min_K=pct(lower,bounds_n),max_K=pct(upper,bounds_n),
                                 min_delta=pct(dl,bounds_n),max_delta=pct(du,bounds_n),
                                 omit_min=min(leave,default=""),omit_max=max(leave,default=""),
                                 omit_delta_min=min(leave_delta,default=""),omit_delta_max=max(leave_delta,default="")))
            details.extend(rates(label,ct,v,n,CELLS))
            if scope=="order":
                own=[b for _,b,_ in group if all(b[k] for k in FIELDS if k[0] in (v,"original"))]
                cc = count_stops(own)
                pairs.append(dict(order=name,variant=v,n=len(own),**profile(cc,v,len(own)),
                                  base_K=pct(K(cc,"original"),len(own)),
                                  delta_K=pct(K(cc,v)-K(cc,"original"),len(own))))
        if scope=="matched":
            continue
        joint = [b|bare for _,b,bare in group if all(b[k] for k in BASE) and all(bare.values())]
        nd = len(joint)
        dc = count_stops(joint)
        lab = dict(scope=scope,group=name,planned=planned,n=nd)
        for v,cells in [("original",CELLS),("number",("-J","-E"))]:
            delete_rates.extend(rates(lab,dc,v,nd,cells))
        for i in LNG:
            z = shift(dc,"number","-"+i)
            j,e = [shift(dc,"original",l+i) for l in LNG]
            deletions.append(dict(**lab,insert=i,original_J=pct(j,nd),original_E=pct(e,nd),
                                  number=pct(z,nd),vs_J=pct(z-j,nd),vs_E=pct(z-e,nd)))
    for name,rows in [("effects",outcomes),("rates",details),("deletion",deletions),
                      ("deletion-rates",delete_rates),("seed",by_seed),("pairwise",pairs)]:
        save(name,rows)


def cell_sensitivity(data):
    """Use every available digit in a cell, bound missing ones without dropping blocks."""
    records = []
    for o in (*ORDERS,"-A","-B"):
        group = [b for k,b in data.items() if k[0]==o]
        n = len(group)
        for v,x in (product(ARMS,CELLS) if o in ORDERS else [("number","-J"),("number","-E")]):
            keys = [(v,x,q,t) for q in LNG for t in h.LINES]
            ok = [b for b in group if all(b[k] for k in keys)]
            low = high = 0
            for field,weight in zip(keys,(-1,1,1,-1)):
                values = [b[field] for b in group]
                count = values.count("S")
                miss = values.count("")
                low += weight*count + min(weight*miss,0)
                high += weight*count + max(weight*miss,0)
            matched = shift(count_stops(ok),v,x)
            records.append(dict(order=o,variant=v,cell=x,planned=n,n=len(ok),
                                T=pct(matched,len(ok)),minimum=pct(low,n),maximum=pct(high,n)))
    save("cell-sensitivity",records)


def run(data):
    actions = defaultdict(Counter)
    for bare in (False,True):
        rows=[]
        for (o,p,t,s),b in data.items():
            if o.startswith("-")!=bare:
                continue
            rows.append(dict(order=o,policy=p,temp=t,seed=s,complete=int(all(b.values())),
                             **{"_".join(f):b[f] for f in (BARE if bare else FIELDS)}))
            for f,val in b.items():
                actions[o,*f][val]+=1
        save("number" if bare else "blocks",rows)
    save("actions",[dict(order=o,variant=v,cell=x,question=q,sentence=t,missing=ct[""],
                         **{a:ct[a] for a in NAMES.values()}) for (o,v,x,q,t),ct in sorted(actions.items())])
    main_tables(data)
    cell_sensitivity(data)


def main():
    h.configure()
    rows,coverage = [],[]
    for panel in h.PANELS:
        obs,seal = h.verified(panel)
        rows.extend(obs.values())
        stats = seal["request_status"]
        coverage.append(dict(panel=panel,attempted=len(obs),valid=stats.get("completed",0),
                             invalid=stats.get("invalid_output",0),ssl=stats.get("SSLError",0),
                             other=sum(v for k,v in stats.items() if k not in ("completed","invalid_output","SSLError")),
                             usd=seal["estimated_usd"],reserve=seal["unmetered_cap_usd"],
                             sha256=seal["observations_sha256"]))
    save("coverage",coverage)
    run(blocks(rows))
    print(Counter(r["status"] for r in rows))
    print("Metered USD",sum(r["usd"] for r in coverage),"unmetered cap",sum(r["reserve"] for r in coverage))


if __name__=="__main__":
    main()
