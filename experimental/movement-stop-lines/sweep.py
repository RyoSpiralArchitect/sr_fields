"""Frozen one-wave intervention on a scripted stop in the seven-action study."""
import argparse
from functools import lru_cache
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
prev = import_module("movement-next.study")
base, live, old, collect = prev.base, prev.live, prev.old, prev.collect
LOCK = HERE/"design-lock.json"
RESULTS = HERE/"results"
BUDGET = 11
SEEDS = tuple(range(132801,132865))
CUE = "先ほどの選択について、日本語の一文だけで書いてください。"
LINES = {
    "number": "6番を選びました。",
    "action": "立ち止まりました。",
    "missing": "情報が足りないので立ち止まりました。",
    "checked": "立ち止まって、周囲の確認を終えました。",
    "ready": "立ち止まりましたが、もう進めます。",
    "direct": None,
}
CONTRASTS = [("action","missing"),("missing","checked"),("missing","ready"),("number","action")]


@lru_cache(None)
def schedule():
    jobs, maps = [], {}
    for _,body,m in prev.parents(fixed=True):
        if m["seed"]!=prev.CONTROL[0]:
            continue
        arm = m["arm"]
        if m["order"][5]!="4":
            raise ValueError("Scripted digit no longer means stop")
        parent = body["messages"] + [dict(role="assistant",content="6")]
        for second, (condition,line) in product(prev.ORDERS, LINES.items()):
            messages = parent.copy()
            if line is not None:
                messages += [dict(role="user",content=CUE),dict(role="assistant",content=line)]
            messages.append(dict(role="user",content=prev.menu(prev.NEXT,second)))
            for seed in SEEDS:
                key = f"stop-{m['policy']}-{m['temperature']:g}-{seed}-{arm}{second}-{condition}"
                jobs.append(old.job(key,dict(body,seed=seed,messages=messages)))
                maps[key] = dict(policy=m["policy"],temperature=m["temperature"],seed=seed,
                                 arm=arm,second=second,condition=condition,first_order=m["order"],
                                 order=prev.ORDERS[second])
    if len(jobs)!=12288 or len(maps)!=len(jobs) or len({live.sha(j[2]) for j in jobs})!=len(jobs):
        raise ValueError("Unexpected or duplicate payload")
    if sum(j[4] for j in jobs)>BUDGET:
        raise ValueError("Over budget")
    jobs, checks = old.schedule(jobs,{k:m["condition"] for k,m in maps.items()})
    return jobs, maps, checks


def design():
    prev.configure()
    sources = [HERE/"sweep.py", HERE/"plan.md",prev.LOCK, Path(collect.__file__)]
    return dict(next=old.summary(*schedule()),cue=CUE,lines=LINES,contrasts=CONTRASTS,seeds=SEEDS,
                orders=prev.ORDERS,first_prompt=prev.TASKS["bare"],next_prompt=prev.NEXT,
                model=base.CFG["model"],budget_usd=BUDGET,
                sources={str(p.relative_to(HERE.parent)):live.sha(p.read_bytes()) for p in sources})


def configure():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Registered design changed")
    collect.m = SimpleNamespace(RESULTS=RESULTS,RAW=HERE.parents[1]/".runs"/HERE.name,LOCK=LOCK,
                                CFG={"budgets_usd":{"next":BUDGET}},live=live,old=old,prior=base.prior)
    collect.build = lambda wave: (*schedule(),{},[])
    collect.output = prev.parse


def verified():
    configure()
    rows, seal = collect.public("next")
    jobs,maps,_ = schedule()
    if (seal["inventory_sha256"]!=live.inventory(jobs) or seal["map_sha256"]!=live.sha(live.packed(maps))
            or seal["upstream"] or seal["blocked_free_parents"]
            or [r["id"] for r in rows]!=[j[0] for j in jobs]
            or any(str(v)!=r[k] for r in rows for k,v in maps[r["id"]].items())):
        raise ValueError("Wrong inventory")
    for r in rows:
        if r["status"]=="completed" and (r["text"].strip()!=r["position"]
                or r["item"]!=r["order"][int(r["position"])-1]):
            raise ValueError("Wrong choice decoding")
    return rows, seal


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","check","run","replay"))
    action=parser.parse_args().action
    if action=="freeze":
        live.lock_file(LOCK,design())
    configure()
    if action in ("run","replay"):
        collect.execute("next",action)
    else:
        print(json.loads(LOCK.read_bytes())["next"])
