"""Regenerate the complete-block contrasts from sealed, public observations."""
from collections import Counter,defaultdict
from itertools import combinations,product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import cross as c

OUT=c.RESULTS/"analysis"
AXES="UFI"
CELLS=tuple("".join(v) for v in product("JE",repeat=3))
CODES={k:v["trace"] for k,v in c.base.ITEMS.items()}
MAIN=("checked","ready")
TERMS=tuple("".join(x) for length in (1,2,3) for x in combinations(AXES,length))
SEEDS=sum(c.PANELS.values(),())
PAIRS=tuple(combinations(CELLS,2))


def save(name,rows):
    if not rows:
        raise ValueError("No observations for "+name)
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/(name+".csv")).write_bytes(c.old.readers.csv_bytes(rows))


def pct(a,n):
    return round(100*a/n,5) if n else ""


def point(xs):
    return pct(sum(xs),len(xs))


def desc(values):
    ct=Counter(values)
    n=sum(ct.values())
    return dict(n=n,**{label:ct[label] for label in CODES.values()},
                stop_pct=pct(ct["S"],n),forward_pct=pct(ct["F"],n))


def changes(pairs):
    n=len(pairs)
    before=sum(x=="S" for x,y in pairs)
    after=sum(y=="S" for x,y in pairs)
    return dict(n=n,before_S=before,after_S=after,into_S=sum(x!="S" and y=="S" for x,y in pairs),
                out_of_S=sum(x=="S" and y!="S" for x,y in pairs),delta_pp=pct(after-before,n),
                changed=sum(x!=y for x,y in pairs))


def code(lang):
    return lang[0].upper()


def blockkey(r):
    return (r["policy"],str(r["temperature"]),int(r["seed"]),r["arm"]+r["second"])


def key(r):
    x=code(r["user"])+code(r["system"])+code(r["insert"])
    return x,("old_"+r["condition"] if r["kind"]=="bridge" else r["condition"])


def make_blocks(rows):
    blocks=defaultdict(dict)
    expected={(code(u)+code(f)+code(i),("old_"+t if h=="bridge" else t)) for u,f,i,t,h in c.histories()}
    for r in rows:
        b=blocks[blockkey(r)]
        if key(r) in b:
            raise ValueError("Duplicate condition in block")
        b[key(r)]=CODES[r["item"]] if r["status"]=="completed" else ""
    if any(set(b)!=expected for b in blocks.values()):
        raise ValueError("Missing scheduled slots")
    return dict(sorted(blocks.items()))


def groups(blocks):
    parts=defaultdict(list)
    for (policy,t,s,o),b in blocks.items():
        mode="same" if o[0]==o[1] else "swap"
        half="first" if s<=SEEDS[31] else "last"
        for scope,name in [("all","pooled"),("order",o),("mode",mode),("policy",policy),
                           ("temp",t),("half",half),("order_policy",o+"_"+policy),
                           ("policy_temp",policy+"_"+t),("mode_half",mode+"_"+half),
                           ("order_temp",o+"_"+t),("order_half",o+"_"+half),
                           ("order_policy_temp",o+"_"+policy+"_"+t),("mode_policy",mode+"_"+policy)]:
            parts[scope,name].append((s,b))
    return parts


def full(b):
    return all(b[x,t] for x in CELLS for t in MAIN)


def slopes(b):
    return {x:int(b[x,"checked"]=="S")-int(b[x,"ready"]=="S") for x in CELLS}


def edges(axis):
    i=AXES.index(axis)
    return [(x,x[:i]+"E"+x[i+1:]) for x in CELLS if x[i]=="J"]


def weight(x,term):
    return (-1)**sum(x[AXES.index(a)]=="J" for a in term)/(2**(3-len(term)))


def contrast(d,term):
    return sum(weight(x,term)*v for x,v in d.items())


def bounds(group,term):
    total=0
    low=high=0
    for _,b in group:
        for x in CELLS:
            for t,sign in [("checked",1),("ready",-1)]:
                w=weight(x,term)*sign
                if b[x,t]:
                    total+=w*(b[x,t]=="S")
                else:
                    low+=min(0,w)
                    high+=max(0,w)
    return pct(total+low,len(group)),pct(total+high,len(group))


def primary(parts):
    rates,effects,simple=[],[],[]
    for (scope,name),group in sorted(parts.items()):
        complete=[(seed,b,slopes(b)) for seed,b in group if full(b)]
        n=len(complete)
        label=dict(scope=scope,group=name,planned=len(group),n=n)
        for x in CELLS:
            checked=sum(b[x,"checked"]=="S" for _,b,_ in complete)
            ready=sum(b[x,"ready"]=="S" for _,b,_ in complete)
            rates.append(dict(**label,cell=x,checked_S=checked,ready_S=ready,
                              checked_pct=pct(checked,n),ready_pct=pct(ready,n),gap_pp=pct(checked-ready,n)))
        for term in TERMS:
            values=[contrast(d,term) for _,_,d in complete]
            lo,hi=bounds(group,term)
            loo=[]
            if scope=="all" and n:
                for s in SEEDS:
                    keep=[v for (seed,_,_),v in zip(complete,values) if seed!=s]
                    if keep:
                        loo.append(point(keep))
            effects.append(dict(**label,term=term,estimate_pp=point(values),minimum_pp=lo,maximum_pp=hi,
                                omit_min=min(loo,default=""),omit_max=max(loo,default="")))
        for axis in AXES:
            for a,b in edges(axis):
                pair=[(d[a],d[b]) for _,_,d in complete]
                sc=sum((z[b,"checked"]=="S")-(z[a,"checked"]=="S") for _,z,_ in complete)
                sr=sum((z[b,"ready"]=="S")-(z[a,"ready"]=="S") for _,z,_ in complete)
                simple.append(dict(**label,term=axis,start=a,end=b,ja_gap_pp=pct(sum(i for i,j in pair),n),
                                   en_gap_pp=pct(sum(j for i,j in pair),n),checked_delta_pp=pct(sc,n),
                                   ready_delta_pp=pct(sr,n),gap_delta_pp=pct(sc-sr,n)))
    save("gaps",rates)
    save("factorial",effects)
    save("backgrounds",simple)


def secondary(parts):
    rates,paired,controls,repeat,split=[],[],[],[],[]
    for (scope,name),group in sorted(parts.items()):
        if scope in ("order_temp","mode_half","order_half","order_policy_temp"):
            continue
        label=dict(scope=scope,group=name,planned=len(group))
        for cell,t in sorted(group[0][1]):
            outcomes=[b[cell,t] for _,b in group if b[cell,t]]
            rates.append(dict(**label,cell=cell,condition=t,**desc(outcomes)))
        for t in c.CONDITIONS:
            for axis in AXES:
                all_pairs=[]
                deltas=[]
                for x,y in edges(axis):
                    pairs=[(b[x,t],b[y,t]) for _,b in group if b[x,t] and b[y,t]]
                    paired.append(dict(**label,condition=t,axis=axis,start=x,end=y,**changes(pairs)))
                    all_pairs.extend(pairs)
                    if pairs:
                        deltas.append(changes(pairs)["delta_pp"])
                complete=[b for _,b in group if all(b[x,t] for x in CELLS)]
                vals=[contrast({x:int(b[x,t]=="S") for x in CELLS},axis) for b in complete]
                split.append(dict(**label,condition=t,axis=axis,complete=len(vals),avg_pp=point(vals),
                                  paired_n=len(all_pairs),abs_background_pp=round(sum(map(abs,deltas))/4,5)
                                  if len(deltas)==4 else ""))
        for x in CELLS:
            direct=x[:2]+"-"
            for t in c.CONDITIONS:
                pairs=[(b[direct,"direct"],b[x,t]) for _,b in group if b[direct,"direct"] and b[x,t]]
                controls.append(dict(**label,cell=x,contrast="direct_to_"+t,**changes(pairs)))
            if x in ("JJJ","EEE"):
                for t in MAIN:
                    pairs=[(b[x,t],b[x,"old_"+t]) for _,b in group if b[x,t] and b[x,"old_"+t]]
                    controls.append(dict(**label,cell=x,contrast="neutral_to_explicit_"+t,**changes(pairs)))
            pairs=[(b[x,"number"],b[x,"action"]) for _,b in group if b[x,"number"] and b[x,"action"]]
            repeat.append(dict(**label,cell=x,**changes(pairs)))
    save("rates",rates)
    save("switches",paired)
    save("sentence-effects",split)
    save("controls",controls)
    save("number-action",repeat)


# Exploratory checks selected during collection.
ORDERS=("AA","AB","BA","BB")
PURE=("JJJ","EEE")


def sizes(block):
    policy,temp,seed=block
    return (("all","pooled"),("policy",policy),("temp",temp),
            ("half","first" if seed<=SEEDS[31] else "last"))


def by_order(blocks):
    sets=defaultdict(dict)
    for (p,t,s,o),b in blocks.items():
        sets[p,t,s][o]=b
    parts=defaultdict(list)
    for k,z in sets.items():
        if set(z)!=set(ORDERS):
            raise ValueError("Incomplete menu plan")
        for part in sizes(k):
            parts[part].append(z)
    order_rates=[]
    axis_rates=[]
    for (scope,name),group in sorted(parts.items()):
        for terms in [(t,) for t in c.CONDITIONS]+[("action","number"),MAIN]:
            ok=[z for z in group if all(b[x,t] for b in z.values() for x in CELLS for t in terms)]
            totals={o:{} for o in ORDERS}
            n=len(ok)
            measure="_minus_".join(terms)
            label=dict(scope=scope,group=name,planned=len(group),n=n,measure=measure)
            for x in CELLS:
                def value(b):
                    return int(b[x,terms[0]]=="S")-(int(b[x,terms[1]]=="S") if len(terms)==2 else 0)
                counts={o:sum(value(z[o]) for z in ok) for o in ORDERS}
                for o,v in counts.items():
                    totals[o][x]=v
                order_rates.append(dict(**label,cell=x,
                                        **{o:pct(v,n) for o,v in counts.items()},
                                        BA_minus_AB_pp=pct(counts["BA"]-counts["AB"],n),
                                        swap_minus_same_pp=pct(counts["BA"]+counts["AB"]-
                                                                 counts["BB"]-counts["AA"],2*n)))
            for axis in AXES:
                axis_rates.append(dict(**label,axis=axis,
                                       **{o:pct(contrast(totals[o],axis),n) for o in ORDERS}))
    return order_rates,axis_rates


def cue_gap(blocks):
    rows=[]
    for (scope,name),group in sorted(groups(blocks).items()):
        if scope not in {"all","half","order","policy","temp"}:
            continue
        ok=[z for _,z in group if all(z[x,p+t] for x in PURE for p in ("","old_") for t in MAIN)]
        n=len(ok)
        for x in PURE:
            def count(p,t):
                return sum(b[x,p+t]=="S" for b in ok)
            neutral,explicit=[count(p,"checked")-count(p,"ready") for p in ("","old_")]
            rows.append(dict(scope=scope,group=name,planned=len(group),n=n,cell=x,
                             neutral_gap_pp=pct(neutral,n),explicit_gap_pp=pct(explicit,n),
                             change_pp=pct(explicit-neutral,n),
                             checked_pp=pct(count("old_","checked")-count("","checked"),n),
                             ready_pp=pct(count("old_","ready")-count("","ready"),n)))
    return rows


def policy_gap(blocks):
    rows=[]
    pairs=defaultdict(dict)
    for (p,t,s,o),b in blocks.items():
        pairs[t,s,o][p]=b
    parts=defaultdict(list)
    for (t,s,o),m in pairs.items():
        if set(m)!={"baseline","all"}:
            raise ValueError("Incomplete policy plan")
        for key in [("all","pooled"),("order",o),("temp",t),("half","first" if s<=SEEDS[31] else "last")]:
            parts[key].append(m)
    for (scope,name),group in sorted(parts.items()):
        ok=[m for m in group if all(full(b) for b in m.values())]
        for x in CELLS:
            def count(p,t):
                return sum(m[p][x,t]=="S" for m in ok)
            n=len(ok)
            plain,fields=[count(p,"checked")-count(p,"ready") for p in ("baseline","all")]
            rows.append(dict(scope=scope,group=name,planned=len(group),n=n,cell=x,
                             baseline_gap_pp=pct(plain,n),fields_gap_pp=pct(fields,n),
                             change_pp=pct(fields-plain,n),
                             checked_pp=pct(count("all","checked")-count("baseline","checked"),n),
                             ready_pp=pct(count("all","ready")-count("baseline","ready"),n)))
    return rows


def run(blocks):
    panel=[]
    for (policy,t,seed,o),b in blocks.items():
        panel.append(dict(policy=policy,temp=t,seed=seed,order=o,complete=int(full(b)),
                          **{x+"_"+cond:b[x,cond] for x,cond in sorted(b)}))
    save("blocks",panel)
    parts=groups(blocks)
    primary(parts)
    secondary(parts)
    rates_by_order,axes_by_order=by_order(blocks)
    save("matched-orders",rates_by_order)
    save("order-axes",axes_by_order)
    save("matched-cues",cue_gap(blocks))
    save("matched-policies",policy_gap(blocks))


if __name__=="__main__":
    c.configure()
    rows=[]
    receipts=[]
    for panel in c.PANELS:
        obs,seal=c.verified(panel)
        rows.extend(obs.values())
        receipts.append(dict(panel=panel,attempted=len(obs),completed=seal["request_status"].get("completed",0),
                             invalid=seal["request_status"].get("invalid_output",0),
                             usd=seal["estimated_usd"],unmetered_cap=seal["unmetered_cap_usd"],
                             sha256=seal["observations_sha256"]))
    blocks=make_blocks(rows)
    if len(blocks)!=2048:
        raise ValueError("Invalid study coverage")
    save("coverage",receipts)
    run(blocks)
    print(Counter(r["status"] for r in rows),sum(full(b) for b in blocks.values()),"complete primary blocks")
    print("Metered USD",round(sum(s["usd"] for s in receipts),8),"unmetered reserve",
          round(sum(s["unmetered_cap"] for s in receipts),8))
