"""Paired analysis of label distance, drift and the prior original ID."""
from collections import Counter,defaultdict
from itertools import product,combinations
from pathlib import Path
import csv,random,sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lexicon as f

OUT=f.RESULTS/"analysis"
SEEDS=tuple(range(140001,140013))
TEMPS=tuple(str(t) for t in f.base.CFG["temperatures"])
SETTINGS=tuple(product(SEEDS,TEMPS))
CONTEXTS=tuple(product(f.LANG,f.LINES,("AA","AB","BA","BB"),f.LANG,("XY","YX")))
SLOTS=tuple(product(f.WAVES,f.MODES))
TIME_PAIRS=tuple(combinations(range(3),2))


def write(name,rows):
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/(name+".csv")).write_bytes(f.old.readers.csv_bytes(rows))


def tag(c):
    return dict(zip(("system","line","menu","insert","position"),c))


def pp(x,n=1):
    return round(100*x/n,6) if n else ""


def load():
    data=defaultdict(dict)
    old={}
    seals=[]
    def pair(r):
        c=(r["system"],r["condition"],r["arm"]+r["second"],r["insert"],r["policy"].split("_")[1])
        return c,(int(r["seed"]),r["temperature"])
    def digit(r):
        return r["text"].strip() if r["status"]=="completed" else ""
    for panel in f.PANELS:
        rows,s=f.verified(panel)
        seals.append(dict(panel=panel,n=len(rows),valid=s["request_status"].get("completed",0),
                          usd=s["estimated_usd"],reserve=s["unmetered_cap_usd"],
                          sha256=s["observations_sha256"]))
        for r in rows.values():
            slot=(panel[:-1],r["policy"].split("_")[-1])
            block=data[pair(r)]
            if slot in block:
                raise ValueError("Duplicate observation")
            block[slot]=digit(r)
    for i in "1234":
        base=f.previous.RESULTS/("main"+i)
        path=base/"observations.csv"
        seal=f.json.loads((base/"coverage.json").read_bytes())
        if f.live.sha(path.read_bytes())!=seal["observations_sha256"]:
            raise ValueError("Changed historical file")
        with path.open(newline="") as stream:
            for r in csv.DictReader(stream):
                if (r["first_menu"]==r["question"]=="ja" and
                        r["policy"] in ("HC_XY_true","HC_YX_true")):
                    if pair(r) in old:
                        raise ValueError("Duplicate previous entry")
                    old[pair(r)]=digit(r)
    if set(product(CONTEXTS,SETTINGS))!=data.keys() or data.keys()!=old.keys():
        raise ValueError("Wrong settings")
    if any(set(b)!=set(SLOTS) for b in data.values()):
        raise ValueError("Wrong slots")
    write("coverage",seals)
    return {k:tuple(b[s] for s in SLOTS) for k,b in data.items()},old


def complete(data,c):
    return [k for k in SETTINGS if all(data[c,k])]


def counts(data,c,keys):
    return [sum(data[c,k][i]=="6" for k in keys) for i in range(12)]


def local(data,old):
    paths,context,history,raw,stability=[],[],[],[],[]
    for c in CONTEXTS:
        keys=complete(data,c)
        n=len(keys)
        if not n:
            raise ValueError("No complete settings")
        full=counts(data,c,keys)
        previous=[k for k in SETTINGS if old[c,k] and all(data[c,k][i] for i in (0,4,8))]
        for s,t in SETTINGS:
            d=data[c,(s,t)]
            paths.append(dict(**tag(c),seed=s,temp=t,matched=int(all(d)),previous=old[c,(s,t)],
                              **{w+"_"+m:v for (w,m),v in zip(SLOTS,d)}))
        history.append(dict(**tag(c),n=len(previous),previous=sum(old[c,k]=="6" for k in previous),
                            **{w:sum(data[c,k][j*4]=="6" for k in previous)
                               for j,w in enumerate(f.WAVES)}))
        for i,(w,m) in enumerate(SLOTS):
            ct=Counter(data[c,k][i] for k in SETTINGS)
            raw.append(dict(**tag(c),wave=w,name=m,missing=ct[""],
                            **{"digit_"+j:ct[j] for j in "1234567"}))
            context.append(dict(**tag(c),wave=w,name=m,n=n,stops=full[i],rate=pp(full[i],n),
                                change=pp(full[i]-full[i-i%4],n)))
        for j,m in enumerate(f.MODES):
            for u,v in TIME_PAIRS:
                a,b=4*u+j,4*v+j
                transitions=Counter((data[c,k][a]=="6",data[c,k][b]=="6") for k in keys)
                stability.append(dict(**tag(c),name=m,start=f.WAVES[u],end=f.WAVES[v],n=n,
                                      gained=transitions[False,True],lost=transitions[True,False],
                                      stayed=transitions[True,True],other=transitions[False,False],
                                      same_digit=sum(data[c,k][a]==data[c,k][b] for k in keys)))
    for name,table in (("paths",paths),("contexts",context),("history",history),
                       ("actions",raw),("transitions",stability)):
        write(name,table)


def metric(rows,indices=(0,1,2)):
    # Every row is a vector of 12 matched stop rates in one context.
    if not rows or any(r is None for r in rows):
        return None
    return sum(abs(r[4*i+2]-r[4*i])-abs(r[4*i+1]-r[4*i])
               for r in rows for i in indices)/(len(rows)*len(indices))


def rate_vector(data,c,keys):
    return [x/len(keys) for x in counts(data,c,keys)] if keys else None


def distance_bounds(data,c):
    # Heart is shared in the two distances. Enumerate all feasible stop totals.
    totals=counts(data,c,SETTINGS)
    ranges=[range(v,v+1+sum(not data[c,k][i] for k in SETTINGS)) for i,v in enumerate(totals)]
    bounds=[]
    for j in (0,4,8):
        possible=[abs(s-h)-abs(e-h) for h,e,s in product(*ranges[j:j+3])]
        bounds.append((min(possible),max(possible)))
    return tuple(sum(x)/144 for x in zip(*bounds))


def diagnostics(data,contexts,rows):
    groups=[]
    for seed in SEEDS:
        per_seed=[]
        for c in contexts:
            keys=[k for k in complete(data,c) if k[0]==seed]
            per_seed.append((len(keys),*counts(data,c,keys)))
        groups.append(per_seed)
    def point(sample):
        items=[]
        for cells in zip(*sample):
            n,*nums=map(sum,zip(*cells))
            if not n:
                return None
            items.append([x/n for x in nums])
        return metric(items)
    rng=random.Random(141013)
    samples=sorted(v for _ in range(4000) if (v:=point(rng.choices(groups,k=12))) is not None)
    omit=[point(groups[:j]+groups[j+1:]) for j in range(12)]
    bounds=[sum(x)/len(rows) for x in zip(*(distance_bounds(data,c) for c in contexts))]
    waves=[metric(rows,(i,)) for i in range(3)]
    est=metric(rows)
    lo,hi=(samples[99],samples[3899]) if len(samples)==4000 else (None,None)
    halves=[point(groups[:6]),point(groups[6:])]
    ok=all(x is not None and x*est>0 for x in [lo,hi,*waves,*halves,*omit])
    fmt=lambda x:pp(x) if x is not None else ""
    return dict(delta=pp(est),**dict(zip(f.WAVES,map(pp,waves))),seed_low=fmt(lo),seed_high=fmt(hi),
                first=fmt(halves[0]),last=fmt(halves[1]),omit_low=fmt(min(omit) if None not in omit else None),
                omit_high=fmt(max(omit) if None not in omit else None),bound_low=pp(bounds[0]),
                bound_high=pp(bounds[1]),draws=len(samples),directional=int(ok))


def aggregates(data):
    checks,summary,distances,influence=[],[],[],[]
    for syslang,line in product(f.LANG,f.LINES):
        base=[c for c in CONTEXTS if c[:2]==(syslang,line)]
        split={"full":base}
        for j in (2,3,4):
            for level in sorted(set(c[j] for c in base)):
                split[level]=[c for c in base if c[j]==level]
        for value in TEMPS:
            split["temp_"+value]=base
        for label,contexts in split.items():
            keys={c:[k for k in complete(data,c) if not label.startswith("temp_") or
                     k[1]==label[5:]] for c in contexts}
            rows=[rate_vector(data,c,keys[c]) for c in contexts]
            info=dict(system=syslang,line=line,subset=label,contexts=len(contexts),
                      settings=sum(map(len,keys.values())),n_min=min(map(len,keys.values())),
                      n_max=max(map(len,keys.values())))
            if label=="full":
                checks.append(dict(**info,**diagnostics(data,contexts,rows)))
                for j,(c,r) in enumerate(zip(contexts,rows)):
                    influence.append(dict(**tag(c),n=len(keys[c]),delta=pp(metric([r])),
                                          omit=pp(metric(rows[:j]+rows[j+1:])),
                                          **{w:pp(metric([r],[i])) for i,w in enumerate(f.WAVES)},
                                          **{m:pp(sum(abs(r[4*i+h]-r[4*i]) for i in range(3)),3)
                                             for h,m in enumerate(f.MODES) if h}))
            if any(r is None for r in rows):
                raise ValueError("Empty matching cell")
            def avg(x):
                vals=list(x)
                return pp(sum(vals),len(vals))
            for j,m in enumerate(f.MODES):
                drift=avg(abs(r[4*u+j]-r[4*v+j]) for r in rows for u,v in TIME_PAIRS)
                for w,idx in [("mean",range(3))]+[(name,[i]) for i,name in enumerate(f.WAVES)]:
                    values=[r[4*i+j] for r in rows for i in idx]
                    signed=[r[4*i+j]-r[4*i] for r in rows for i in idx]
                    summary.append(dict(**info,wave=w,name=m,rate=avg(values),signed=avg(signed),
                                        distance=avg(map(abs,signed)),drift=drift if w=="mean" else ""))
            for j,k in combinations(range(4),2):
                diff=[[r[i*4+j]-r[i*4+k] for i in range(3)] for r in rows]
                distances.append(dict(**info,left=f.MODES[j],right=f.MODES[k],
                                      within=avg(abs(d) for ds in diff for d in ds),
                                      averaged=avg(abs(sum(ds)/3) for ds in diff),
                                      shift=avg(abs(ds[u]-ds[v]) for ds in diff for u,v in TIME_PAIRS),
                                      positive=sum(min(ds)>0 for ds in diff),
                                      negative=sum(max(ds)<0 for ds in diff)))
    write("influence",influence)
    write("checks",checks)
    write("summary",summary)
    write("pairwise",distances)


if __name__=="__main__":
    f.configure()
    observations,past=load()
    local(observations,past)
    aggregates(observations)
