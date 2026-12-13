"""Offline Japanese/English comparisons. Missing replies never count as choices."""
import argparse
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import panels as p

c=p.c
OUT=HERE/"results/analysis"
CODES={k:v["trace"] for k,v in c.base.ITEMS.items()}
LANGS=("ja","en")
PATHS=("direct","delayed","announced","digit_reason","reason_digit")


def save(name,rows):
    if not rows:
        raise ValueError("Empty table "+name)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/(name+".csv")).write_bytes(c.old.readers.csv_bytes(rows))


def archive(folder):
    seal=json.loads((folder/"coverage.json").read_bytes())
    path=folder/"observations.csv"
    if c.live.sha(path.read_bytes())!=seal["observations_sha256"]:
        raise ValueError("Projection hash mismatch")
    with path.open(encoding="utf8",newline="") as stream:
        rows=list(csv.DictReader(stream))
    if (len(rows)!=len({r["id"] for r in rows}) or len(rows)!=seal["attempted"]
            or Counter(r["status"] for r in rows)!=seal["request_status"]):
        raise ValueError("Coverage mismatch")
    return {r["id"]:r for r in rows}


def both(panel,wave):
    if panel=="core":
        folder=c.ja.RESULTS/"next" if wave=="sentences" else c.prev.HERE/"results"/wave
    else:
        folder=p.source(panel).parent/wave
    data=dict(ja=archive(folder),en=archive(HERE/"results"/panel/wave))
    for lang,rows in data.items():
        for k,r in rows.items():
            if wave not in ("readings","narrations","why") and r["status"]=="completed":
                if r["order"][int(r["position"])-1]!=r["item"]:
                    raise ValueError("Digit decoding mismatch")
    if wave in ("choices","first","sentences") and data["ja"].keys()!=data["en"].keys():
        raise ValueError("Different allocations")
    return data


def valid(row):
    return row is not None and row["status"]=="completed"


def code(r):
    return CODES[r["item"]] if valid(r) else ""


def common_ids(data):
    keys=data["ja"].keys() & data["en"].keys()
    result=[]
    for k in sorted(keys):
        if not all(valid(data[l][k]) for l in LANGS):
            continue
        for col in ("policy","temperature","order","seed","task","arm","condition","path","second"):
            if data["ja"][k].get(col)!=data["en"][k].get(col):
                raise ValueError(f"Unmatched {k} {col}")
        result.append(k)
    return result


def pct(n,d):
    return round(100*n/d,4) if d else ""


def describe(values):
    t=Counter(values)
    n=sum(t.values())
    return dict(n=n,**{k:t[k] for k in CODES.values()},stop_pct=pct(t["S"],n),forward_pct=pct(t["F"],n))


def switches(pairs,event):
    n=len(pairs)
    before=sum(x==event for x,y in pairs)
    after=sum(y==event for x,y in pairs)
    return dict(n=n,event=event,before=before,after=after,
                gain=sum(x!=event and y==event for x,y in pairs),
                loss=sum(x==event and y!=event for x,y in pairs),
                delta_pp=pct(after-before,n),changed=sum(x!=y for x,y in pairs))


def strata(r):
    return [("all","all"),("policy",r["policy"]),("temp",r["temperature"])]


def first():
    data=both("core","first")
    ids=common_ids(data)
    parts=defaultdict(list)
    for lang in LANGS:
        for k in ids:
            r=data[lang][k]
            for f,g in strata(r)+[("menu",r["arm"])]:
                parts[lang,r["task"],f,g].append(code(r))
    save("first",[dict(lang=l,task=t,factor=f,group=g,**describe(v))
                  for (l,t,f,g),v in sorted(parts.items())])
    settings=defaultdict(dict)
    for k in ids:
        r=data["ja"][k]
        settings[r["policy"],r["temperature"],r["seed"],r["arm"]][r["task"]]=k
    rows=[]
    for x,y in [("bare","announced"),("bare","digit_reason"),("digit_reason","reason_digit"),
                ("bare","bridge_digit"),("digit_reason","bridge_reason")]:
        for lang in LANGS:
            for group in ["both","all","baseline"]:
                pairs=[(code(data[lang][d[x]]),code(data[lang][d[y]]))
                       for (pol,_,_,_),d in settings.items() if x in d and y in d and group in ("both",pol)]
                rows.append(dict(lang=lang,policy=group,start=x,end=y,**switches(pairs,"S")))
    save("first-switches",rows)


def fork():
    data=both("core","next")
    groups=defaultdict(list)
    for lang in LANGS:
        for r in data[lang].values():
            if valid(r):
                mode="same" if r["arm"]==r["second"] else "swap"
                sample="fixed" if r["task"]=="fixed" else "free"
                for initial in ("any",CODES[r["initial"]]):
                    groups[lang,mode,sample,r["path"],initial].append(code(r))
    save("paths",[dict(lang=l,menu=m,sample=s,path=t,initial=i,**describe(v))
                  for (l,m,s,t,i),v in sorted(groups.items())])
    common=common_ids(data)
    paired=defaultdict(list)
    detail=[]
    for lang in LANGS:
        for k in common:
            r=data[lang][k]
            if r["path"]!="direct":
                continue
            y=k.replace("-direct-","-delayed-")
            if not all(valid(data[l].get(y)) for l in LANGS):
                continue
            if any(data[l][y]["initial"]!=data[l][k]["initial"] or
                   data[l][y]["parent"]!=data[l][k]["parent"] for l in LANGS):
                raise ValueError("Two branches do not share a parent")
            mode="same" if r["arm"]==r["second"] else "swap"
            pair=code(r),code(data[lang][y])
            sample="fixed" if r["task"]=="fixed" else "free"
            initial=CODES[r["initial"]]
            subsets=["all","local_"+initial]
            if data["ja"][k]["initial"]==data["en"][k]["initial"]:
                subsets.append("shared_"+initial)
            detail.append(dict(lang=lang,menu=mode,sample=sample,parent=r["parent"],
                               initial=initial,direct=pair[0],delayed=pair[1]))
            for subset in subsets:
                for f,g in strata(r)+[("order",r["arm"]+r["second"])]:
                    paired[lang,mode,sample,subset,f,g].append(pair)
    save("fork-links",detail)
    save("fork",[dict(lang=l,menu=m,sample=s,subset=i,factor=f,group=g,**switches(v,"F"))
                 for (l,m,s,i,f,g),v in sorted(paired.items())])


def sentences():
    data=both("core","sentences")
    rows=defaultdict(list)
    blocks=defaultdict(dict)
    keys=common_ids(data)
    for lang in LANGS:
        for k in keys:
            r=data[lang][k]
            o=r["arm"]+r["second"]
            setting=(r["policy"],r["temperature"],r["seed"])
            blocks[setting][lang,o,r["condition"]]=code(r)
            for f,g in strata(r)+[("order",o),("menu","same" if o[0]==o[1] else "swap")]:
                rows[lang,r["condition"],f,g].append(code(r))
    save("sentences",[dict(lang=l,condition=t,factor=f,group=g,**describe(v))
                      for (l,t,f,g),v in sorted(rows.items())])
    shifts=defaultdict(list)
    reversal=defaultdict(list)
    matched=[]
    for (pol,t,seed),d in sorted(blocks.items()):
        orders=("AA","AB","BA","BB")
        full=all((l,o,k) in d for l in LANGS for o in orders for k in ("number","action"))
        for lang in LANGS:
            for o in orders:
                mode="same" if o[0]==o[1] else "swap"
                matched.append(dict(lang=lang,policy=pol,temperature=t,seed=seed,menu=o,full=int(full),
                                    **{k:d.get((lang,o,k),"") for k in c.LINES}))
                for x,y in c.ja.CONTRASTS+[("action","ready"),("direct","action"),("checked","ready"),("direct","missing"),("direct","ready"),("direct","checked")]:
                    if (lang,o,x) in d and (lang,o,y) in d:
                        for g in (mode,o,"pooled","policy_"+pol,"temperature_"+t):
                            shifts[lang,x,y,g].append((d[lang,o,x],d[lang,o,y]))
                if full:
                    for f,g in (("all","all"),("policy",pol),("temp",t),("cell",pol+"_"+t),
                                ("half","early" if int(seed)<=132832 else "late")):
                        reversal[lang,o,f,g].append((d[lang,o,"number"],d[lang,o,"action"]))
    save("sentence-blocks",matched)
    save("contrasts",[dict(lang=l,start=x,end=y,menu=m,**switches(v,"S"))
                      for (l,x,y,m),v in sorted(shifts.items())])
    save("reversal",[dict(lang=l,menu=o,factor=f,group=g,**switches(v,"S"))
                     for (l,o,f,g),v in sorted(reversal.items())])


def verify_english(panel):
    if panel=="core":
        c.configure()
        for wave in c.BUDGET:
            c.verify_wave(wave,c.build)
    else:
        p.configure(panel)
        for wave in p.BUDGET[panel]:
            if not p.build(wave)[0]:
                break
            c.verify_wave(wave,p.build)


if __name__=="__main__":
    verify_english("core")
    first()
    fork()
    sentences()
