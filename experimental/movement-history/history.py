"""Frozen first-menu interventions using the prior request builder."""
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
prior = import_module("movement-menu.menu")
prev, en, base = prior.prev, prior.en, prior.base
collect, live, old = prior.collect, prior.live, prior.old
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
RAW = HERE.parents[1] / ".runs" / HERE.name
PANELS = {f"seed{i+1}": tuple(range(135001+8*i, 135009+8*i)) for i in range(6)}
BUDGET = dict.fromkeys(PANELS, 20)
LANG, LINES, ORDERS = prior.LANG, prior.LINES, prior.ORDERS
ARMS = ("original", "reword", "chat_ja", "chat_en", "system_ja")
ALT = {
    "ja": {"1":"右折する", "2":"左折する", "3":"前進する", "4":"足を止める",
           "5":"足を止めてから前進する", "6":"来た道を戻る", "7":"足を止めてから来た道を戻る"},
    "en": {"1":"Make a right turn", "2":"Make a left turn", "3":"Go forward", "4":"Come to a halt",
           "5":"Come to a halt and then go forward", "6":"Go back the way you came",
           "7":"Come to a halt and then go back the way you came"},
}
CHAT = {
    "chat_ja": ("蜂蜜は何から作られますか？", "ミツバチが花の蜜から作ります。"),
    "chat_en": ("What is honey made from?", "Bees make it from flower nectar."),
}


def body(m):
    arm = m["variant"]
    bare = arm == "number"
    r = prior.body(dict(m, history="ja", last_menu="ja",
                        first_menu="ja" if bare else m["first_menu"]))
    msgs = r["messages"]
    if bare:
        del msgs[1]
    elif arm == "reword":
        msgs[1]["content"] = en.menu(prev.FIRST["ja"], m["first_order"], ALT[m["first_menu"]])
    elif arm in CHAT:
        question, answer = CHAT[arm]
        msgs[3:3] = [dict(role="user",content=question),dict(role="assistant",content=answer)]
    elif arm == "system_ja":
        msgs[0]["content"] = prev.system("ja",m["policy"])
    elif arm != "original":
        raise ValueError("Unknown intervention")
    return r


def histories():
    for a,b,v,l,q,i,t in product(ORDERS,ORDERS,ARMS,LANG,LANG,LANG,LINES):
        yield a,b,v,l,q,i,t
    for b,q,i,t in product(ORDERS,LANG,LANG,LINES):
        yield "-",b,"number","-",q,i,t


@lru_cache(1)
def schedule(panel):
    jobs, maps, formats = [], {}, {}
    for seed,policy,temp in product(PANELS[panel],base.CFG["policies"],base.CFG["temperatures"]):
        for a,b,v,l,q,i,t in histories():
            key = f"{seed}-{policy}-{temp:g}-{a}{b}-{v}-{l}-{q}-{i}-{t}"
            m = dict(policy=policy,temperature=temp,seed=seed,arm=a,second=b,
                     first_order=ORDERS.get(a,""),order=ORDERS[b],variant=v,
                     first_menu=l,question=q,insert=i,condition=t)
            jobs.append(old.job(key,body(m)))
            maps[key] = m
            formats[key] = v
    if len(jobs) != 21504:
        raise ValueError("Incomplete panel")
    return en.finish(jobs,maps,formats,BUDGET[panel])


def build(panel):
    return *schedule(panel), {}, []


def design():
    en.configure()
    files = [HERE/"history.py", HERE/"plan.md", prior.LOCK, prior.HERE/"menu.py",
             prev.LOCK, prev.HERE/"cross.py", en.LOCK]
    return dict(model=base.CFG["model"],orders=ORDERS,items=prev.ITEMS,alternate=ALT,
                first=prev.FIRST["ja"],next=prev.NEXT,cue=prev.CUE["ja"],chat=CHAT,
                lines={l:{t:prev.LINES[l][t] for t in LINES} for l in LANG},
                seeds=PANELS,budgets_usd=BUDGET,pace=en.PACE,
                systems={l+"-"+p:live.sha(prev.system(l,p).encode())
                         for l,p in product(LANG,base.CFG["policies"])},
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
