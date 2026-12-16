"""Read verified observations, preserving incomplete paths in the published data."""
from pathlib import Path
from itertools import product,combinations
from collections import Counter,defaultdict
import csv,sys,json

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lexicon as f

OUT=f.RESULTS/"analysis"
SEEDS=tuple(range(140001,140013))
TEMPS=tuple(str(t) for t in f.base.CFG["temperatures"])
SETTINGS=tuple(product(SEEDS,TEMPS))
CONTEXTS=tuple(product(f.LANG,f.LINES,("AA","AB","BA","BB"),f.LANG,("XY","YX")))
NAMES=f.semantics.WORDS
SLOTS=tuple(product(f.WAVES,NAMES))
EDGES=tuple(combinations(range(len(NAMES)),2))
TIME_PAIRS=tuple(combinations(range(3),2))
REAL=tuple(i for i,(a,b) in enumerate(EDGES) if b<8)
HEART=tuple(i for i in REAL if EDGES[i][0]==0)


def save(name,rows):
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/(name+".csv")).write_bytes(f.old.readers.csv_bytes(rows))


def tag(c):
    return dict(zip(("system","line","menu","insert","position"),c))


def parse(r):
    pair,pos,word=r["policy"].split("_")
    if pair!="HC" or r["first_menu"]!="ja" or r["question"]!="ja" or word not in f.MODES:
        raise ValueError("Unexpected conditions")
    c=r["system"],r["condition"],r["arm"]+r["second"],r["insert"],pos
    return c,(int(r["seed"]),r["temperature"]),word.removesuffix("Field")


def digit(r):
    return r["text"].strip() if r["status"]=="completed" else ""


def load():
    data=defaultdict(dict)
    past=defaultdict(dict)
    seals=[]
    for panel in f.PANELS:
        rows,s=f.verified(panel)
        seals.append(dict(panel=panel,n=len(rows),valid=s["request_status"].get("completed",0),
                          metered_usd=s["estimated_usd"],reserve=s["unmetered_cap_usd"],
                          sha256=s["observations_sha256"]))
        for r in rows.values():
            c,k,m=parse(r)
            slot=panel[:-1],m
            if slot in data[c,k]:
                raise ValueError("Duplicate")
            data[c,k][slot]=digit(r)
        folder=f.prior_run.RESULTS/panel
        path=folder/"observations.csv"
        seal=json.loads((folder/"coverage.json").read_bytes())
        if f.live.sha(path.read_bytes())!=seal["observations_sha256"]:
            raise ValueError("Prior projection")
        with path.open(newline="") as stream:
            for r in csv.DictReader(stream):
                c,k,m=parse(r)
                if panel[:-1] in past[c,k,m]:
                    raise ValueError("Duplicate prior")
                past[c,k,m][panel[:-1]]=digit(r)
    old=tuple(x.removesuffix("Field") for x in f.prior_run.MODES)
    if set(product(CONTEXTS,SETTINGS))!=data.keys() or any(set(b)!=set(SLOTS) for b in data.values()):
        raise ValueError("Incomplete design")
    if set(product(CONTEXTS,SETTINGS,old))!=past.keys() or any(set(b)!=set(f.WAVES) for b in past.values()):
        raise ValueError("Incomplete prior")
    save("coverage",seals)
    return {k:tuple(b[s] for s in SLOTS) for k,b in data.items()},past


def local(data,past):
    paths,contexts,history,returns=[],[],[],[]
    for c in CONTEXTS:
        keys=[k for k in SETTINGS if all(data[c,k])]
        for s,t in SETTINGS:
            d=data[c,(s,t)]
            paths.append(dict(**tag(c),seed=s,temp=t,matched=int(all(d)),
                              **{w+"_"+m:v for (w,m),v in zip(SLOTS,d)}))
        for i,(w,m) in enumerate(SLOTS):
            ct=Counter(data[c,k][i] for k in keys)
            raw=Counter(data[c,k][i] for k in SETTINGS)
            contexts.append(dict(**tag(c),wave=w,name=m,n=len(keys),stops=ct["6"],
                                 missing=raw[""],available_stops=raw["6"],
                                 **{"digit_"+j:ct[j] for j in "1234567"}))
        for name in f.prior_run.MODES:
            m=name.removesuffix("Field")
            j=NAMES.index(m)
            ok=[k for k in SETTINGS if all(past[c,k,m].values()) and all(data[c,k][j::9])]
            for temp in ("all",*TEMPS):
                kk=[k for k in ok if temp=="all" or k[1]==temp]
                before={k for k in kk if "".join(past[c,k,m][w] for w in f.WAVES)=="676"}
                now={k for k in kk if "".join(data[c,k][j::9])=="676"}
                returns.append(dict(**tag(c),name=m,temp=temp,n=len(kk),prior=len(before),
                                    current=len(now),both=len(before & now)))
            history.append(dict(**tag(c),name=m,n=len(ok),
                                **{"prior_"+w:sum(past[c,k,m][w]=="6" for k in ok) for w in f.WAVES},
                                **{w:sum(data[c,k][9*i+j]=="6" for k in ok) for i,w in enumerate(f.WAVES)}))
    save("returns",returns)
    save("history",history)
    save("contexts",contexts)
    save("paths",paths)
