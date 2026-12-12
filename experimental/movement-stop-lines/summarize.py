"""Analyze the public wave offline. Pair only by the frozen setting keys."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep as s

OUT = s.RESULTS/"analysis"
CODES = {k:v["trace"] for k,v in s.base.ITEMS.items()}
LINES = tuple(s.LINES)
EXTRA = [(x,y) for x,y in combinations(LINES,2) if (x,y) not in s.CONTRASTS]


def save(stem, rows):
    if not rows:
        raise ValueError("No observations for "+stem)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(stem+".csv")).write_bytes(s.old.readers.csv_bytes(rows))


def pct(x,n):
    return round(x*100/n,4) if n else ""


def match(rows):
    blocks = defaultdict(dict)
    for r in rows:
        order = r["arm"]+r["second"]
        key = (r["policy"],r["temperature"],int(r["seed"]),order)
        if r["condition"] in blocks[key]:
            raise ValueError("Duplicate observation in block")
        blocks[key][r["condition"]] = CODES[r["item"]] if r["status"]=="completed" else ""
    for key, obs in blocks.items():
        if set(obs)!=set(LINES):
            raise ValueError("Missing receipt in block")
    return blocks


def groupings(blocks):
    groups = defaultdict(list)
    for (p,t,seed,o), obs in sorted(blocks.items()):
        half="early" if seed<=s.SEEDS[31] else "late"
        mode="same" if o[0]==o[1] else "swap"
        for scope,value in (("total","all"),("menu",o),("policy",p),("temperature",t),
                            ("half",half),("policy_temp",p+"_"+t),("menu_policy",o+"_"+p),
                            ("menu_half",o+"_"+half),("menu_temp",o+"_"+t)):
            groups[mode,scope,value].append((seed,obs))
        groups["pooled","total","all"].append((seed,obs))
    return groups


def counts(values):
    c=Counter(values)
    n=sum(c.values())
    return dict(n=n,**{code:c[code] for code in CODES.values()},
                stop_pct=pct(c["S"],n),forward_pct=pct(c["F"],n))


def compare(pairs):
    n=len(pairs)
    gain=sum(x!="S" and y=="S" for x,y in pairs)
    loss=sum(x=="S" and y!="S" for x,y in pairs)
    first=sum(x=="S" for x,y in pairs)
    last=sum(y=="S" for x,y in pairs)
    if last-first!=gain-loss:
        raise ValueError("Inconsistent stop switches")
    return dict(n=n,before_S=first,after_S=last,gain_S=gain,loss_S=loss,delta_S_pp=pct(gain-loss,n),
                before_F=sum(x=="F" for x,y in pairs),after_F=sum(y=="F" for x,y in pairs),
                F_to_S=sum(x=="F" and y=="S" for x,y in pairs),
                S_to_F=sum(x=="S" and y=="F" for x,y in pairs),
                changed=sum(x!=y for x,y in pairs))


def tables(blocks):
    rates,changes,flows,patterns = [],[],[],[]
    for (mode,scope,value),group in sorted(groupings(blocks).items()):
        label=dict(order=mode,scope=scope,value=value,planned=len(group))
        for condition in LINES:
            valid=[d[condition] for _,d in group if d[condition]]
            rates.append(dict(**label,condition=condition,**counts(valid)))
        for x,y in s.CONTRASTS + (EXTRA if scope=="total" else []):
            pairs=[(seed,d[x],d[y]) for seed,d in group if d[x] and d[y]]
            main=compare([(a,b) for _,a,b in pairs])
            loo=[]
            if scope=="total":
                for seed in s.SEEDS:
                    other=[(a,b) for z,a,b in pairs if z!=seed]
                    if other:
                        loo.append(compare(other)["delta_S_pp"])
                for (a,b),num in sorted(Counter((a,b) for _,a,b in pairs).items()):
                    flows.append(dict(order=mode,before=x,after=y,from_action=a,to_action=b,n=num))
            changes.append(dict(**label,before=x,after=y,primary=int((x,y) in s.CONTRASTS),
                                **main,omit_min=min(loo,default=""),omit_max=max(loo,default="")))
        if scope in ("total","policy","menu"):
            five=LINES[:-1]
            profile=Counter(tuple(d[k] for k in five) for _,d in group if all(d[k] for k in five))
            for seq,n in profile.most_common():
                patterns.append(dict(**label,complete=sum(profile.values()),**dict(zip(five,seq)),n=n))
    save("rates",rates)
    save("paired",changes)
    save("flows",flows)
    save("profiles",patterns)


def compare_orders(blocks):
    grouped=defaultdict(dict)
    for (p,t,seed,order),obs in blocks.items():
        grouped[p,t,seed][order]=obs
    if any(set(v)!={"AA","AB","BA","BB"} for v in grouped.values()):
        raise ValueError("Missing menu pair")
    results=[]
    for condition in LINES:
        for group in ["both",*s.base.CFG["policies"]]:
            quartets=[{k:obs[condition] for k,obs in m.items()} for (p,_,_),m in grouped.items()
                      if group in ("both",p) and all(obs[condition] for obs in m.values())]
            for axis,x,y in (("first","AA","BA"),("first","AB","BB"),
                             ("second","AA","AB"),("second","BA","BB")):
                pairs=[(q[x],q[y]) for q in quartets]
                results.append(dict(condition=condition,policy=group,vary=axis,before=x,after=y,**compare(pairs)))
    save("orders",results)


def run(rows):
    blocks=match(rows)
    save("blocks",[dict(policy=p,temperature=t,seed=seed,menu=o,**{k:d[k] for k in LINES})
                   for (p,t,seed,o),d in sorted(blocks.items())])
    tables(blocks)
    compare_orders(blocks)


if __name__=="__main__":
    data,receipt=s.verified()
    run(data)
    print(receipt["request_status"],receipt["estimated_usd"])
