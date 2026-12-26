"""Recompute the original contrasts from new receipts and account for every historical slot."""
import argparse
from collections import Counter
import csv
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import story as a
from exchange import s
x = a.x
old = import_module("ground-body-six.analyze")
if old.s.HERE != s.HERE or old.ARMS != a.ARMS:
    raise ValueError("Wrong scoring module")


def historical():
    folder=s.HERE/"interim"
    seals=json.loads((folder/"coverage.json").read_bytes())
    previous={}
    for panel in s.PANELS:
        file=folder/(panel+".csv")
        if x.live.sha(file.read_bytes())!=seals[panel]["csv_sha256"]:
            raise ValueError("Changed historical prefix")
        with file.open(newline="") as f:
            rows=list(csv.DictReader(f))
        jobs,maps,_=s.schedule(panel)
        if [r["id"] for r in rows]!=[j[0] for j in jobs[:seals[panel]["started"]]]:
            raise ValueError("Checkpoint is not a prefix")
        for r in rows:
            if any(r[k]!=str(v) for k,v in maps[r["id"]].items()):
                raise ValueError("Changed historical metadata")
            previous[r["id"]]=r
    return previous


def load():
    historical_jobs={j[0]:j[2] for p in s.PANELS for j in s.schedule(p)[0]}
    new={}
    grid={k:{v:{} for v in s.VARIANTS} for k in s.blocks()}
    for wave in ("focal","partners"):
        rows, _=x.verified(wave)
        for key,_,body,*_ in x.schedule(wave)[0]:
            plain=key.removeprefix("r-")
            if plain in new or body!=historical_jobs[plain]:
                raise ValueError("Mismatched rerun")
            r=rows[key]
            new[plain]=r
            k=r["scene"],r["lang"],r["layout"],int(r["seed"]),float(r["temp"])
            arm=old.ARM[r["policy"]]
            g=grid[k][r["variant"]]
            if arm in g:
                raise ValueError("Double assignment")
            g[arm]=r["item"]
    if set(new)!=set(historical_jobs):
        raise ValueError("Missing request")
    for k,g in grid.items():
        for variant in s.VARIANTS:
            if set(g[variant])!={old.CODE.get(t,t) for t in s.arms(k[3],variant)}:
                raise ValueError("Incomplete planned group")
    return grid,new


def coverage():
    for wave in x.WAVES:
        seal=json.loads((x.RESULTS/wave/"coverage.json").read_bytes())
        if seal["design_sha256"]!=x.live.sha(x.LOCK.read_bytes()):
            raise ValueError("Coverage seal")
        c=seal["request_status"]
        yield dict(wave=wave,n=seal["attempted"],valid=c.get("completed",0),
                   missing=seal["attempted"]-c.get("completed",0),usd=seal["estimated_usd"],
                   unmetered_cap=seal["unmetered_cap_usd"],**seal["token_usage"],
                   observations_sha256=seal["observations_sha256"])


def overlap(new, previous):
    groups={}
    for key,r in new.items():
        c,l,v=r["scene"],r["lang"],r["variant"]
        prev=previous.get(key,{})
        status=prev.get("status","untouched")
        a0=prev.get("item","")
        a1=r["item"]
        for scene,lang,variant in product((c,"all"),(l,"all"),(v,"all")):
            group=groups.setdefault((scene,lang,variant),Counter())
            group["planned"]+=1
            group["new_valid"]+=bool(a1)
            group["previous_valid"]+=bool(a0)
            group["untouched"]+=status=="untouched"
            group["failed"]+=status not in ("untouched","completed")
            if a0 and a1:
                group["common"]+=1
                group["identical"]+=a0==a1
            if a1 and not a0:
                group["new_from_untouched" if status=="untouched" else "new_from_failures"]+=1
    for (scene,lang,variant),c in sorted(groups.items()):
        yield dict(scene=scene,lang=lang,variant=variant,**{k:c[k] for k in (
            "planned","previous_valid","failed","untouched","new_valid","common","identical",
            "new_from_failures","new_from_untouched")})


def six(grid):
    groups={}
    for (scene,lang,layout,seed,temp),g in grid.items():
        for arm in a.ARMS:
            before,after=g["cueA"][arm],g["cueB"][arm]
            bare=g["bare"][arm]
            for c,l,u in product((scene,"all"),(lang,"all"),(arm,"all")):
                t=groups.setdefault((c,l,u),Counter())
                t["planned"]+=1
                if before and after:
                    t["n"]+=1
                    t["follow_both"]+=before+after=="AB"
                    t["ask_both"]+=before+after=="QQ"
                    t["same_object"]+=before==after!="Q"
                    t["one_named"]+=(before=="A")!=(after=="B")
                    if bare:
                        t["full"]+=1
                        t["ask_then_follow"]+=bare+before+after=="QAB"
                        t["ask_three"]+=bare+before+after=="QQQ"
    for (scene,lang,arm),c in sorted(groups.items()):
        yield dict(scene=scene,lang=lang,arm=arm,**{k:c[k] for k in (
            "planned","n","follow_both","ask_both","same_object","one_named",
            "full","ask_then_follow","ask_three")})


def opening_grid(rows):
    bylang={l:{} for l in s.LANG}
    for r in rows:
        if r["scene"]!="story" or r["variant"] not in old.CUES:
            continue
        obj=r["variant"][-1]
        k=a.Slot(int(r["seed"]),float(r["temp"]),obj,a.POLICIES[r["policy"]],a.recode(r["menu"],obj))
        if k in bylang[r["lang"]]:
            raise ValueError("Duplicate opening receipt")
        bylang[r["lang"]][k]={a.FACT:a.recode(r["item"],obj)}
    return bylang


def opening_summary(previous,new,exchange):
    sources=[("interim",opening_grid(previous.values())),("retake",opening_grid(new.values())),
             ("fresh",{l:exchange[l,l] for l in s.LANG})]
    for source,langs in sources:
        for l,g in langs.items():
            for kind,ref,target in (("order","UNQ","NUQ"),("field","base","bg"),("reverse","gb","bg")):
                outcomes=[]
                for k,r in g.items():
                    if k.order!="NUQ" or (kind!="order" and k.arm!=target):
                        continue
                    comparator=k._replace(order=ref) if kind=="order" else k._replace(arm=ref)
                    pair=g.get(comparator,{}).get(a.FACT,""),r[a.FACT]
                    if all(pair):
                        outcomes.append(pair)
                counts=a.transition(outcomes)
                before=sum(i=="N" for i,j in outcomes)
                after=sum(j=="N" for i,j in outcomes)
                yield dict(source=source,lang=l,comparison=kind,reference=ref,target=target,
                           before_named=before,after_named=after,
                           points=100*(after-before)/len(outcomes) if outcomes else "",**counts)


def single(rows):
    counts={}
    for r in rows:
        if r["variant"]=="single" and int(r["seed"]) in s.SEEDS[:2]:
            c=counts.setdefault((r["scene"],r["lang"]),Counter())
            c[r["item"]]+=1
    for (scene,lang),c in sorted(counts.items()):
        yield dict(scene=scene,lang=lang,n=sum(c.values())-c[''],missing=c[''],Q=c['Q'],R=c['R'],S=c['S'])


def tables(grid,new,exchange):
    previous=historical()
    data=old.tables(grid)
    data.update(coverage=list(coverage()),overlap=list(overlap(new,previous)),
                six=list(six(grid)),opening=list(opening_summary(previous,new,exchange)),
                single=list(single(new.values())))
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("write","check"))
    args=parser.parse_args()
    x.configure()
    grid,new=load()
    exchange=a.grid_from(x.verified("exchange")[0].values())
    data=tables(grid,new,exchange)
    a.write_tables(data,args.mode)
    for k in ("tests","bootstrap","coverage"):
        for r in data[k]:
            print(r)
