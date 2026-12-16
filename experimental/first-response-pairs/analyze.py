"""Reconstruct the nomination list from discovery, then score the other scenes."""
from collections import defaultdict, Counter
from itertools import combinations
from functools import lru_cache
import csv
import io
import json
from pathlib import Path
from statistics import mean, correlation
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import study as s

OUT=s.RESULTS/"analysis"
ROLES="QRS"
PAIRS=list(combinations(s.NAMES,2))
EXCLUDED={frozenset(x) for x in s.ref.PAIRS.values()}
SPLITS=list(s.SCENES)
POLICY={x:"+".join(x) if x else "none" for x in s.ARMS}


def load():
    s.configure()
    grid=defaultdict(dict)
    counts=Counter()
    for p in s.PANELS:
        rows,seal=s.verified(p)
        counts.update(seal["request_status"])
        for r in rows.values():
            k=(r["split"],r["scene"],r["lang"],r["menu"],int(r["seed"]),float(r["temp"]))
            if r["policy"] in grid[k]:
                raise ValueError("Duplicate arm")
            grid[k][r["policy"]]=r["item"]
    if grid.keys()!=set(s.blocks()) or any(set(g)!=set(POLICY.values()) for g in grid.values()):
        raise ValueError("Incomplete grid")
    print(counts)
    return grid


@lru_cache(None)
def neighbors(pair):
    return ([e for e in PAIRS if len(set(pair)&set(e))==1],
            [e for e in PAIRS if not set(pair)&set(e)])


def residual(rates,pair):
    near,far=neighbors(pair)
    return rates[pair]-2*sum(rates[k] for k in near)/len(near)+sum(rates[k] for k in far)/len(far)


def bounds(lower,upper,pair):
    near,far=neighbors(pair)
    def extreme(plus,minus):
        return plus[pair]-2*mean(minus[k] for k in near)+mean(plus[k] for k in far)
    return extreme(lower,upper),extreme(upper,lower)


def cells(blocks):
    # Both orientations must answer to enter the descriptive point estimate.
    valid={}
    full={}
    for e in PAIRS:
        a,b=e
        keys=[POLICY[t] for t in (e,e[::-1],(a,),(b,),())]
        raw=[tuple(g[k] for k in keys) for g in blocks]
        valid[e]=[r for r in raw if all(r[:2])]
        full[e]=[r for r in raw if all(r)]
    if not min(map(len,full.values())):
        raise ValueError("No complete control setting for a cell")
    results={}
    for role in ROLES:
        forward,reverse,low,high={},{},{},{}
        for e in PAIRS:
            forward[e],reverse[e]=[100*sum(r[i]==role for r in valid[e])/len(valid[e]) for i in (0,1)]
            values=[g[POLICY[t]] for t in (e,e[::-1]) for g in blocks]
            low[e]=100*values.count(role)/len(values)
            high[e]=100*(values.count(role)+values.count(""))/len(values)
        for e in PAIRS:
            left=residual(forward,e)
            right=residual(reverse,e)
            lo,hi=bounds(low,high,e)
            f,r,a,b,z=[100*sum(row[i]==role for row in full[e])/len(full[e]) for i in range(5)]
            results[e,role]=dict(planned=len(blocks),n=len(valid[e]),five=len(full[e]),
                pair=(forward[e]+reverse[e])/2,xy=forward[e],yx=reverse[e],
                order=reverse[e]-forward[e],base=z,x=a,y=b,both=(f+r)/2,
                interaction=(f+r)/2-a-b+z,partner=(left+right)/2,
                partner_xy=left,partner_yx=right,low=lo,high=hi)
    return results


def average(records):
    out={}
    for key in records[0]:
        rows=[r[key] for r in records]
        out[key]={k:(sum if k in ('planned','n','five') else mean)(r[k] for r in rows)
                  for k in rows[0]}
    return out


def panels(grid):
    groups=defaultdict(list)
    for k in s.blocks():
        groups[k[:3]].append((k,grid[k]))
    output={}
    for key,rows in groups.items():
        output[key]=cells([r for k,r in rows])
    return output,groups


def pool(output,split,scene=None,lang=None):
    return average([d for (f,c,l),d in output.items()
                    if f==split and (not scene or scene==c) and (not lang or lang==l)])


def nominate(discovery):
    def score(k):
        return round(abs(discovery[k]["partner"]),10)
    keys=[max(((e,r) for r in ROLES),key=score) for e in PAIRS if frozenset(e) not in EXCLUDED]
    return sorted(keys,key=score,reverse=True)[:3]


def label(key):
    (x,y),role=key
    return dict(x_field=x,y_field=y,role=role)


def tables(grid):
    output,groups=panels(grid)
    if min(v["n"] for cell in output.values() for v in cell.values())<20:
        raise ValueError("Insufficient order matches for ranking")
    first,last=SPLITS
    discovery=pool(output,first)
    selected=nominate(discovery)
    transfer=pool(output,last)
    detail=[dict(split=f,scene=c,lang=l,**label(key),**v)
            for (f,c,l),cell in output.items() for key,v in cell.items()]
    combined=[dict(**label(k),eligible=int(frozenset(k[0]) not in EXCLUDED),
                   **{f+"_"+col:v for f,stats in [(first,discovery),(last,transfer)] for col,v in stats[k].items()})
              for k in discovery]
    picks=[]
    for rank,k in enumerate(selected,1):
        a,b=discovery[k],transfer[k]
        direction=1 if a["partner"]>0 else -1
        scenes={c:pool(output,last,scene=c)[k]["partner"] for c in s.SCENES[last]}
        langs={l:pool(output,last,lang=l)[k]["partner"] for l in s.LANG}
        agrees=lambda v: direction*v>1e-9
        flag=(min(abs(a["partner"]),direction*b["partner"])>=5-1e-9
              and sum(map(agrees,scenes.values()))>=2 and all(map(agrees,langs.values()))
              and agrees(b["partner_xy"]) and agrees(b["partner_yx"]))
        picks.append(dict(rank=rank,**label(k),discover=a["partner"],transfer=b["partner"],
                          **scenes,**langs,**b,lead=int(flag)))
    slices=[]
    for f in SPLITS:
        for i,axis,values in [(5,"temp",s.TEMPS),(3,"menu",s.MENUS),(4,"seed",s.SEEDS[f])]:
            for val in values:
                summary=average([cells([g for k,g in rows if k[i]==val])
                                 for (split,c,l),rows in groups.items() if f==split])
                slices.extend(dict(split=f,axis=axis,value=val,**label(k),**summary[k]) for k in selected)
    profiles=[]
    for f in SPLITS:
        for c in s.SCENES[f]:
            for lang in s.LANG:
                for arm in s.ARMS:
                    observed=Counter(g[POLICY[arm]] for _,g in groups[f,c,lang])
                    profiles.append(dict(split=f,scene=c,lang=lang,policy=POLICY[arm],
                                  missing=observed[""],**{r:observed[r] for r in ROLES}))
    stability=[]
    for role in ROLES:
        keys=[(e,role) for e in PAIRS if frozenset(e) not in EXCLUDED]
        for metric in ("pair","partner","order","interaction"):
            x,y=([z[k][metric] for k in keys] for z in (discovery,transfer))
            stability.append(dict(role=role,metric=metric,edges=len(keys),
                                  pearson=correlation(x,y) if min(len(set(x)),len(set(y)))>1 else "",
                                  same_sign=sum(a*b>1e-8 for a,b in zip(x,y))))
    return dict(cells=detail,pairs=combined,selected=picks,slices=slices,profiles=profiles,stability=stability)


def render(rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator="\n")
    w.writeheader()
    for row in rows:
        w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})
    return buf.getvalue()


if __name__=="__main__":
    if sys.argv[1:] not in (["--write"],["--check"]):
        raise SystemExit("Specify --write or --check")
    for title,rows in tables(load()).items():
        text=render(rows)
        path=OUT/(title+".csv")
        if sys.argv[1]=="--write":
            OUT.mkdir(parents=True,exist_ok=True)
            path.write_text(text)
        elif path.read_text()!=text:
            raise ValueError("Changed "+title)
        if title=="selected":
            print(text)
