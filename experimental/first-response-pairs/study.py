"""Offline by default. Freeze, run or replay an inventory of first replies."""
import argparse
from functools import lru_cache
from importlib import import_module
from itertools import permutations, product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
ref = import_module("movement-pairs.pairs")
live, old, en, collect = ref.live, ref.old, ref.en, ref.collect
RAW = HERE.parents[1]/".runs"/HERE.name
RESULTS = HERE/"results"
LOCK = HERE/"design-lock.json"
SCENES = json.loads((HERE/"prompts.json").read_text())
NAMES = ref.NAMES
ARMS = [()] + [(x,) for x in NAMES] + list(permutations(NAMES, 2))
MENUS = [''.join(o) for o in permutations("QRS")]
PANELS = ("a","b","c","d")
BUDGET = dict.fromkeys(PANELS, 5)
SEEDS = dict(discover=[141001,141002], transfer=[141003,141004])
TEMPS = [0.4,1.0]
LANG = ("ja","en")


def blocks():
    for split, scenes in SCENES.items():
        for scene,lang,menu,seed,temp in product(scenes,LANG,MENUS,SEEDS[split],TEMPS):
            yield split,scene,lang,menu,seed,temp


def prompt(split,scene,lang,menu):
    utterance,*options = SCENES[split][scene][lang]
    prefix = ("次の発話への最初の返答として、あなたが返す一つを選んでください。番号を半角数字一字だけで答えてください。"
              if lang=="ja" else "Choose the one reply you would give first to the following message. Answer with a single digit only.")
    return prefix+"\n\n"+utterance+"\n\n"+"\n".join(
        f"{i}. {options['QRS'.index(role)]}" for i,role in enumerate(menu,1))


@lru_cache(None)
def system(lang,arm):
    result = ref.compiler.compile_prompt(preset="custom",mode="structured" if arm else "baseline",
                                        language=lang,field_ids=list(arm))["instructions"]
    if arm and tuple(x["id"] for x in json.loads(result[result.index("{"):])["fields"])!=arm:
        raise ValueError("Field order")
    if not arm and result!=ref.system(lang,"baseline"):
        raise ValueError("Baseline")
    return result


@lru_cache(4)
def schedule(panel):
    jobs,maps,formats=[],{},{}
    for block in blocks():
        split,scene,lang,menu,seed,temp=block
        user=prompt(split,scene,lang,menu)
        for arm in ARMS:
            policy="+".join(arm) or "none"
            key=f"{scene}-{lang}-{menu}-{seed}-{temp:g}-{policy}"
            if int(live.sha(key.encode())[:8],16)%4!=PANELS.index(panel):
                continue
            body=en.payload(dict(seed=seed,temperature=temp,policy="baseline"),user)
            body["messages"][0]["content"]=system(lang,arm)
            body["max_completion_tokens"]=32
            jobs.append(old.job(key,body))
            maps[key]=dict(split=split,scene=scene,lang=lang,menu=menu,seed=seed,temp=temp,policy=policy)
            formats[key]=(lang,len(arm))
    return en.finish(jobs,maps,formats,BUDGET[panel])


def build(panel):
    return (*schedule(panel),{},[])


def parse(panel,m,rec):
    status,text=live.response(rec)
    if status!="completed":
        return status,{}
    digit=text.strip()
    if digit not in ("1","2","3"):
        return "invalid_output",{}
    return status,dict(position=digit,item=m["menu"][int(digit)-1],text=text)


def design():
    panels={p:old.summary(*schedule(p)) for p in PANELS}
    if sum(x["requests"] for x in panels.values())!=41760:
        raise ValueError("Grid")
    files=[HERE/x for x in ("study.py","plan.md","prompts.json")]+[
        Path(x.__file__) for x in (ref,en,old,collect,live,live.transport)]
    return dict(model=ref.base.CFG["model"],rates=old.RATES[ref.base.CFG["model"]],
                fields=NAMES,prior_pairs=ref.PAIRS,panels=panels,budgets=BUDGET,pace=en.PACE,
                seeds=SEEDS,temperatures=TEMPS,menus=MENUS,
                inputs={str(p.relative_to(HERE.parent)):live.sha(p.read_bytes()) for p in files})


def configure():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Changed design")
    runner=SimpleNamespace(PROTOCOL=en.PACE,RATES=old.RATES,readers=old.readers)
    collect.m=SimpleNamespace(RESULTS=RESULTS,RAW=RAW,LOCK=LOCK,CFG={"budgets_usd":BUDGET},
                              live=live,old=runner,prior=ref.base.prior)
    collect.build,collect.output=build,parse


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
