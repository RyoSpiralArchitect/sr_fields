"""Orthogonal menu and question languages under English system instructions."""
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
prev = import_module("movement-cross.cross")
en, base, collect, live, old = prev.en, prev.base, prev.collect, prev.live, prev.old
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
RAW = HERE.parents[1] / ".runs" / HERE.name
PANELS = {f"seed{i+1}": tuple(range(134001+12*i, 134013+12*i)) for i in range(4)}
BUDGET = dict.fromkeys(PANELS, 20)
LANG = ("ja", "en")
AXES = ("history", "first_menu", "last_menu", "question")
LINES = ("checked", "ready")
ORDERS = prev.ORDERS


def body(m):
    h, l, menu, q = (m[k] for k in AXES)
    first = en.menu(prev.FIRST[h], m["first_order"], prev.ITEMS[l])
    req = en.payload(m, first)
    req["messages"].extend([
        dict(role="assistant", content="6"),
        dict(role="user", content=prev.CUE[h]),
        dict(role="assistant", content=prev.LINES[m["insert"]][m["condition"]]),
        dict(role="user", content=en.menu(prev.NEXT[q], m["order"], prev.ITEMS[menu])),
    ])
    return req


@lru_cache(1)
def schedule(panel):
    jobs, maps, formats = [], {}, {}
    for seed, policy, temp, a, b in product(PANELS[panel], base.CFG["policies"],
                                             base.CFG["temperatures"], ORDERS, ORDERS):
        for langs in product(LANG, repeat=5):
            for t in LINES:
                code = "".join(x[0].upper() for x in langs)
                k = f"{seed}-{policy}-{temp:g}-{a}{b}-{code}-{t}"
                m = dict(policy=policy, temperature=temp, seed=seed, arm=a, second=b,
                         first_order=ORDERS[a], order=ORDERS[b], **dict(zip(AXES, langs[:4])),
                         insert=langs[4], condition=t)
                jobs.append(old.job(k, body(m)))
                maps[k] = m
                formats[k] = (langs[2] == langs[3], t)
    if len(jobs) != 24576:
        raise ValueError("Incomplete panel")
    return en.finish(jobs, maps, formats, BUDGET[panel])


def build(panel):
    return *schedule(panel), {}, []


def design():
    en.configure()
    files = [HERE / "menu.py", HERE / "plan.md", prev.LOCK, prev.HERE / "cross.py", en.LOCK]
    return dict(model=base.CFG["model"], orders=ORDERS, items=prev.ITEMS,
                first=prev.FIRST, next=prev.NEXT, cue=prev.CUE, axes=AXES,
                lines={l:{t:prev.LINES[l][t] for t in LINES} for l in LANG},
                seeds=PANELS, budgets_usd=BUDGET, pace=en.PACE,
                systems={p:live.sha(prev.system("en",p).encode()) for p in base.CFG["policies"]},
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
