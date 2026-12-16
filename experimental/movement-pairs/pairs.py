"""Registered two-Field interactions in both instruction languages."""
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
single = import_module("movement-fields.fields")
history = single.history
prev, en, base = history.prev, history.en, history.base
collect, live, old = history.collect, history.live, history.old
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
RAW = HERE.parents[1] / ".runs" / HERE.name
PANELS = {f"seed{i+1}": tuple(range(137001+3*i, 137004+3*i)) for i in range(4)}
BUDGET = dict.fromkeys(PANELS, 10)
LANG, LINES, ORDERS = history.LANG, history.LINES, history.ORDERS
compiler = old.replication.pilot
NAMES = tuple(f["id"] for f in compiler.catalog()[0]["fields"])
if len(set(NAMES)) != 12 or len(NAMES) != 12:
    raise ValueError("Expected twelve Fields")
PAIRS = {"RT": ("RecursiveDrive", "ThresholdField"),
         "BT": ("BetweenField", "TranslationDrive"),
         "HC": ("HeartField", "CollapseDrive")}
POLICIES = {"baseline": ()}
for code, pair in PAIRS.items():
    for name in pair:
        POLICIES["only_"+name] = (name,)
    POLICIES[code] = tuple(x for x in NAMES if x in pair)


def arms(code):
    x,y = PAIRS[code]
    return ("baseline", "only_"+x, "only_"+y, code)


@lru_cache(None)
def system(lang,policy):
    ids = POLICIES[policy]
    r = compiler.compile_prompt(preset="custom",mode="structured" if ids else "baseline",
                                language=lang,field_ids=list(ids))
    text = r["instructions"]
    if policy in single.POLICIES and text!=single.system(lang,policy):
        raise ValueError("Historical instructions changed")
    return text


def body(m):
    req = history.body(dict(m,variant="original",policy="baseline"))
    req["messages"][0]["content"] = system(m["system"],m["policy"])
    return req


@lru_cache(1)
def schedule(panel):
    jobs, maps, formats = [], {}, {}
    for s,temp,a,b,lang,p in product(PANELS[panel],base.CFG["temperatures"],ORDERS,ORDERS,LANG,POLICIES):
        for l,i,q,t in product(LANG,LANG,LANG,LINES):
            key = f"{s}-{temp:g}-{a}{b}-{lang}-{p}-{l}-{i}-{q}-{t}"
            m = dict(seed=s,temperature=temp,arm=a,second=b,first_order=ORDERS[a],
                     order=ORDERS[b],system=lang,policy=p,first_menu=l,insert=i,question=q,condition=t)
            jobs.append(old.job(key,body(m)))
            maps[key] = m
            formats[key] = (lang,len(POLICIES[p]))
    if len(jobs)!=15360:
        raise ValueError("Incomplete panel")
    return en.finish(jobs,maps,formats,BUDGET[panel])


def build(panel):
    return *schedule(panel), {}, []


def design():
    en.configure()
    files = [HERE/"pairs.py",HERE/"plan.md",single.LOCK,single.HERE/"fields.py",history.LOCK,history.HERE/"history.py",
             history.prior.LOCK,history.prior.HERE/"menu.py",prev.LOCK,prev.HERE/"cross.py",en.LOCK]
    return dict(model=base.CFG["model"],orders=ORDERS,pairs=PAIRS,items=prev.ITEMS,policies=POLICIES,
                first=prev.FIRST["ja"],next=prev.NEXT,cue=prev.CUE["ja"],temperatures=base.CFG["temperatures"],
                lines={l:{t:prev.LINES[l][t] for t in LINES} for l in LANG},
                seeds=PANELS,budgets_usd=BUDGET,pace=en.PACE,
                systems={l+"-"+p:live.sha(system(l,p).encode()) for l,p in product(LANG,POLICIES)},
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
