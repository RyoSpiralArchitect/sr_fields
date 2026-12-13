"""Frozen 2 x 2 x 2 movement study, with four separately sealed seed panels."""
import argparse
from functools import lru_cache
from importlib import import_module
from itertools import product
from pathlib import Path
from types import SimpleNamespace
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
en = import_module("movement-english.core")
ja, base, collect, live, old = en.ja, en.base, en.collect, en.live, en.old
LOCK = HERE/"design-lock.json"
RESULTS = HERE/"results"
RAW = HERE.parents[1]/".runs"/HERE.name
PANELS = {f"seed{i+1}": tuple(range(133001+16*i, 133017+16*i)) for i in range(4)}
BUDGET = dict.fromkeys(PANELS,20)
LANG = ("ja","en")
ITEMS = {"ja":{k:v["text"] for k,v in base.ITEMS.items()}, "en":en.ITEMS}
FIRST = {"ja":en.prev.TASKS["bare"],"en":en.TASKS["bare"]}
NEXT = {"ja":en.prev.NEXT,"en":en.NEXT}
CUE = {"ja":"先ほどの選択について、一文だけで書いてください。",
       "en":"Write just one sentence about the choice you made earlier."}
EXPLICIT = {"ja":ja.CUE,"en":en.CUE}
LINES = {"ja":ja.LINES,"en":en.LINES}
CONDITIONS = tuple(k for k in en.LINES if k!="direct")
ORDERS = en.prev.ORDERS


def system(lang,policy):
    return (base.system if lang=="ja" else en.system)(policy)


def histories():
    for u,f in product(LANG,repeat=2):
        for i,t in product(LANG,CONDITIONS):
            yield u,f,i,t,"main"
        yield u,f,"-","direct","direct"
        if u==f:
            for t in ("checked","ready"):
                yield u,f,u,t,"bridge"


def body(m):
    u,f,i,t,h=m["user"],m["system"],m["insert"],m["condition"],m["kind"]
    first=en.menu(FIRST[u],m["first_order"],ITEMS[u])
    req=en.payload(m,first)
    req["messages"][0]["content"]=system(f,m["policy"])
    req["messages"].append(dict(role="assistant",content="6"))
    if h!="direct":
        prompt=(EXPLICIT if h=="bridge" else CUE)[u]
        req["messages"].extend([dict(role="user",content=prompt),dict(role="assistant",content=LINES[i][t])])
    req["messages"].append(dict(role="user",content=en.menu(NEXT[u],m["order"],ITEMS[u])))
    return req


@lru_cache(1)
def schedule(panel):
    jobs,maps,formats=[],{},{}
    for seed,policy,temp,a,b in product(PANELS[panel],base.CFG["policies"],base.CFG["temperatures"],ORDERS,ORDERS):
        for u,f,i,t,h in histories():
            k=f"{seed}-{policy}-{temp:g}-{a}{b}-{u}-{f}-{i}-{t}-{h}"
            m=dict(policy=policy,temperature=temp,seed=seed,arm=a,second=b,first_order=ORDERS[a],
                   order=ORDERS[b],user=u,system=f,insert=i,condition=t,kind=h)
            jobs.append(old.job(k,body(m)))
            maps[k]=m
            formats[k]=h
    if len(jobs)!=24576:
        raise ValueError("Incomplete panel")
    return en.finish(jobs,maps,formats,BUDGET[panel])


def build(panel):
    return *schedule(panel),{},[]


def design():
    en.configure()
    files=[HERE/"cross.py",HERE/"plan.md",en.LOCK,ja.LOCK]
    return dict(model=base.CFG["model"],orders=ORDERS,items=ITEMS,first=FIRST,next=NEXT,cue=CUE,
                explicit=EXPLICIT,lines=LINES,seeds=PANELS,budgets_usd=BUDGET,pace=en.PACE,
                systems={l+"-"+p:live.sha(system(l,p).encode()) for l,p in product(LANG,base.CFG["policies"])},
                sources={str(x.relative_to(HERE.parent)):live.sha(x.read_bytes()) for x in files},
                panels={panel:old.summary(*schedule(panel)) for panel in PANELS})


def configure():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Design changed")
    runner=SimpleNamespace(PROTOCOL=en.PACE,RATES=old.RATES,readers=old.readers)
    collect.m=SimpleNamespace(RESULTS=RESULTS,RAW=RAW,LOCK=LOCK,CFG={"budgets_usd":BUDGET},
                              live=live,old=runner,prior=base.prior)
    collect.build,collect.output=build,en.prev.parse


def verified(panel):
    rows,seal=en.verify_wave(panel,build)
    for r in rows.values():
        if r["status"]=="completed" and (r["position"]!=r["text"].strip()
                or r["item"]!=r["order"][int(r["position"])-1]):
            raise ValueError("Incorrect decoding")
    return rows,seal


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","check","run","replay"))
    parser.add_argument("panel",nargs="?",choices=(*PANELS,"all"),default="all")
    args=parser.parse_args()
    if args.action=="freeze":
        live.lock_file(LOCK,design())
    configure()
    if args.action in ("run","replay"):
        for panel in PANELS if args.panel=="all" else [args.panel]:
            collect.execute(panel,args.action)
    else:
        for k,v in json.loads(LOCK.read_bytes())["panels"].items():
            print(k,v["requests"],v["maximum_rate_card_usd"],v["first_check"])
