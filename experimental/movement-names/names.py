"""Names versus codes and exact time replicates in both instruction languages."""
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
placement = import_module("movement-placement.placement")
sequence = placement.sequence
prior = sequence.prior
single = prior.single
history = single.history
prev, en, base = history.prev, history.en, history.base
collect, live, old = history.collect, history.live, history.old
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
RAW = HERE.parents[1] / ".runs" / HERE.name
WAVES = ("early","main","late")
PANELS = {w+str(i+1):tuple(s+j for s in ((140001,) if w=="main" else (138001,139001))
                           for j in range(i*3,i*3+3)) for w in WAVES for i in range(4)}
BUDGET = {p:12 if p.startswith("main") else 3 for p in PANELS}
LANG, LINES, ORDERS = history.LANG, history.LINES, history.ORDERS
PAIRS = {k:prior.PAIRS[k] for k in ("HC","RT")}
MODES = ("true","swap","code","reverse","bare","only")
ARMS = tuple(a+"_"+mode for a,mode in product(("XY","YX"),MODES))


@lru_cache(None)
def system(lang,policy):
    pair,order,mode = policy.split("_")
    common = sequence.system(lang,"baseline")
    source = placement.system(lang,pair+"_"+order)
    entries = json.loads(source.removeprefix(common))["fields"]
    if mode in ("code","reverse"):
        for k,v in zip(order,entries):
            v["id"] = "Field_A" if k=="X" else "Field_B"
    if mode in ("swap","reverse"):
        entries[0]["id"],entries[1]["id"] = entries[1]["id"],entries[0]["id"]
    if mode=="bare":
        for v in entries:
            del v["id"]
    if mode=="only":
        entries = [{"id":v["id"]} for v in entries]
    if mode not in MODES:
        raise ValueError(mode)
    return common+"\n\n"+json.dumps({"fields":entries},ensure_ascii=False,indent=2)


def body(m):
    req = history.body(dict(m,variant="original",policy="baseline"))
    req["messages"][0]["content"] = system(m["system"],m["policy"])
    return req


@lru_cache(1)
def schedule(panel):
    jobs, maps, formats = [], {}, {}
    wave = panel[:-1]
    main = wave=="main"
    pair = "HC" if main else "RT"
    for s,temp,a,b,lang,arm in product(PANELS[panel],base.CFG["temperatures"],ORDERS,ORDERS,LANG,ARMS):
        p=pair+"_"+arm
        slots=product(LANG,LANG,LANG,LINES) if main else (("ja",lang,"ja",t) for t in LINES)
        for l,i,q,t in slots:
            key = f"{wave}-{s}-{temp:g}-{a}{b}-{lang}-{p}-{l}-{i}-{q}-{t}"
            m = dict(seed=s,temperature=temp,arm=a,second=b,first_order=ORDERS[a],
                     order=ORDERS[b],system=lang,policy=p,first_menu=l,insert=i,question=q,condition=t)
            jobs.append(old.job(key,body(m)))
            maps[key] = m
            mode = arm.split("_")[1]
            formats[key] = (lang,mode if mode in ("only","bare") else "full")
    if len(jobs)!=(18432 if main else 4608):
        raise ValueError("Incomplete panel")
    return en.finish(jobs,maps,formats,BUDGET[panel])


def build(panel):
    return *schedule(panel), {}, []


def design():
    en.configure()
    files = [HERE/"names.py",HERE/"plan.md",placement.LOCK,placement.HERE/"placement.py",sequence.LOCK,sequence.HERE/"sequence.py",sequence.HERE/"controls.json",prior.LOCK,prior.HERE/"pairs.py",single.LOCK,single.HERE/"fields.py",history.LOCK,history.HERE/"history.py",
             history.prior.LOCK,history.prior.HERE/"menu.py",prev.LOCK,prev.HERE/"cross.py",en.LOCK]
    return dict(model=base.CFG["model"],orders=ORDERS,pairs=PAIRS,items=prev.ITEMS,arms=ARMS,
                first=prev.FIRST["ja"],next=prev.NEXT,cue=prev.CUE["ja"],temperatures=base.CFG["temperatures"],
                lines={l:{t:prev.LINES[l][t] for t in LINES} for l in LANG},
                seeds=PANELS,budgets_usd=BUDGET,pace=en.PACE,
                systems={l+"-"+p:live.sha(system(l,p).encode()) for l in LANG for p in (pair+"_"+arm for pair,arm in product(PAIRS,ARMS))},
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
        if args.action=="run":
            raise SystemExit("Use collect_wave.py for acquisition")
        for panel in PANELS if args.panel=="all" else [args.panel]:
            collect.execute(panel,args.action)
    else:
        for k,v in json.loads(LOCK.read_bytes())["panels"].items():
            print(k,v["requests"],v["maximum_rate_card_usd"],v["first_check"])
