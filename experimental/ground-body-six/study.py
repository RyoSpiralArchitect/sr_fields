"""Frozen first-reply follow-up. Network use requires explicit run and panel."""
import argparse
from functools import lru_cache
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
prior = import_module("first-response-pairs.study")
live,old,en,collect = prior.live,prior.old,prior.en,prior.collect
RAW = HERE.parents[1]/".runs"/HERE.name
RESULTS = HERE/"results"
LOCK = HERE/"design-lock.json"
SCENES = json.loads((HERE/"prompts.json").read_text())
NAMES = prior.NAMES
G,B = "GroundField","BodyField"
FOCUS = ((),(G,),(B,),(G,B),(B,G))
VARIANTS = ("single","bare","cueA","cueB")
MENUS = prior.MENUS
PANELS = prior.PANELS
BUDGET = dict.fromkeys(PANELS, 5)
SEEDS = tuple(range(142001,142007))
TEMPS,LANG = prior.TEMPS,prior.LANG


def blocks():
    return product(SCENES,LANG,MENUS,SEEDS,TEMPS)


def arms(seed,variant):
    return prior.ARMS if variant=="single" and seed in SEEDS[:2] else FOCUS


@lru_cache(None)
def prompt(scene,lang,menu,variant):
    d=SCENES[scene][lang]
    text=d["text"]
    if variant in ("cueA","cueB"):
        text+=(" " if lang=="en" else "")+d["cue"].format(item=d["items"]["AB".index(variant[-1])])
    prefix=prior.prompt("discover","letter",lang,menu).split("\n\n")[0]
    roles=menu if variant=="single" else menu.translate(str.maketrans("RS","AB"))
    options=dict(d,S=d[SCENES[scene]["single"]])
    return roles, prefix+"\n\n"+text+"\n\n"+"\n".join(
        f"{i}. {options[role]}" for i,role in enumerate(roles,1))


@lru_cache(4)
def schedule(panel):
    jobs,maps,formats=[],{},{}
    for scene,lang,layout,seed,temp in blocks():
        for variant in VARIANTS:
            menu,user=prompt(scene,lang,layout,variant)
            for arm in arms(seed,variant):
                policy="+".join(arm) or "none"
                key=f"{scene}-{lang}-{layout}-{seed}-{temp:g}-{variant}-{policy}"
                if int(live.sha(key.encode())[:8],16)%4!=PANELS.index(panel):
                    continue
                body=en.payload(dict(seed=seed,temperature=temp,policy="baseline"),user)
                body["messages"][0]["content"]=prior.system(lang,arm)
                body["max_completion_tokens"]=32
                jobs.append(old.job(key,body))
                maps[key]=dict(scene=scene,lang=lang,layout=layout,menu=menu,seed=seed,
                               temp=temp,variant=variant,policy=policy)
                formats[key]=(lang,len(arm))
    return en.finish(jobs,maps,formats,BUDGET[panel])


def build(panel):
    return (*schedule(panel),{},[])


def design():
    panels={p:old.summary(*schedule(p)) for p in PANELS}
    if sum(x["requests"] for x in panels.values())!=57600:
        raise ValueError("Grid")
    files=[HERE/x for x in ("study.py","plan.md","prompts.json")]+[
        Path(x.__file__) for x in (prior,prior.ref,en,old,collect,live,live.transport)]
    return dict(model=prior.ref.base.CFG["model"],rates=old.RATES[prior.ref.base.CFG["model"]],
                fields=NAMES,focus=FOCUS,panels=panels,budgets=BUDGET,pace=en.PACE,
                seeds=SEEDS,temperatures=TEMPS,menus=MENUS,variants=VARIANTS,
                inputs={str(p.relative_to(HERE.parent)):live.sha(p.read_bytes()) for p in files})


def configure():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Changed design")
    runner=SimpleNamespace(PROTOCOL=en.PACE,RATES=old.RATES,readers=old.readers)
    collect.m=SimpleNamespace(RESULTS=RESULTS,RAW=RAW,LOCK=LOCK,CFG={"budgets_usd":BUDGET},
                              live=live,old=runner,prior=prior.ref.base.prior)
    collect.build,collect.output=build,prior.parse


def verified(panel):
    rows,seal=en.verify_wave(panel,build)
    for r in rows.values():
        d=r["text"].strip()
        if r["status"]=="completed":
            if d not in ("1","2","3") or d!=r["position"] or r["item"]!=r["menu"][int(d)-1]:
                raise ValueError("Bad decoding")
        elif r["item"] or r["position"] or d:
            raise ValueError("Unusable answer")
    return rows,seal


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","check","run","replay"))
    parser.add_argument("panel",nargs="?",choices=PANELS)
    args=parser.parse_args()
    if args.action=="freeze":
        live.lock_file(LOCK,design())
    configure()
    for p in ([args.panel] if args.panel else PANELS):
        if args.action in ("run","replay"):
            if not args.panel and args.action=="run":
                raise ValueError("Specify a panel")
            collect.execute(p,args.action)
            verified(p)
        else:
            print(p,old.summary(*schedule(p))["maximum_rate_card_usd"],len(schedule(p)[0]))
