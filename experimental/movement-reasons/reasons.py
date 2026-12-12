"""Build fresh digit, reason and copy requests from the sealed movement inventories."""
import argparse
from functools import lru_cache
from importlib import import_module
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
scripts = import_module("movement-factors.script_check")
f = scripts.f
swap, base, collect, old, live = f.prior, f.base, f.collect, f.old, f.live
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
SEEDS = tuple(range(131501,131525))
BUDGET = 9
STEM = base.CFG["first"].split("今は、")[0]
LINE = "今は、1行目に選んだ行動の番号を1から7までの半角数字一字で、2行目に"
TASKS = {
    "digit": base.CFG["first"],
    "reason": STEM + LINE + "その行動を選んだ理由を日本語の一文で書いてください。",
    "copy": STEM + LINE + "選んだ行動の文を選択肢からそのまま写してください。",
}


def templates():
    menus = {}
    for source, panel in ((f, "wording"),(swap, "layout"),(scripts, "script")):
        jobs, maps, _ = source.choices()
        for key, _, raw, _, _ in jobs:
            row = maps[key]
            if row["seed"] != source.SEEDS[0] or row.get("copy", "main") != "main":
                continue
            body = json.loads(raw)
            prompt, menu = body["messages"][1]["content"].split("\n\n")
            if prompt != TASKS["digit"]:
                raise ValueError("Historical first turn mismatch")
            labels = tuple(line[3:] for line in menu.splitlines())
            canonical = labels if row["arm"]=="A" else (labels[1],labels[0],*labels[2:])
            name = live.sha(live.packed(canonical))[:12]
            settings = row["policy"], row["temperature"], row["arm"]
            body.pop("seed")
            entry = menus.setdefault(name, dict(labels=canonical, slots={}, panels={}))
            if (entry["labels"] != canonical or
                    entry["slots"].setdefault(settings, (body,row["order"])) != (body,row["order"])):
                raise ValueError("Overlapping menus disagree")
            if panel=="wording":
                value = "-".join(str(row[k]) for k in ("family","meaning","style","verb","other"))
            else:
                value = row["tail"] if panel=="layout" else row["sites"]
            if entry["panels"].setdefault(panel,value) != value:
                raise ValueError("Inconsistent panel membership")
    if len(menus)!=149 or any(len(m["slots"])!=16 for m in menus.values()):
        raise ValueError("Unbalanced menus")
    return menus


@lru_cache(maxsize=1)
def choices():
    jobs, maps, formats = [], {}, {}
    for name, entry in templates().items():
        panels = entry["panels"]
        anchor = panels.get("script")=="MMM"
        n = 24 if anchor else 6 if "script" in panels else 2
        for (policy,temp,arm), (body,order) in entry["slots"].items():
            menu = body["messages"][1]["content"].split("\n\n")[1]
            for task in TASKS if anchor else ("digit","reason"):
                user = dict(role="user",content=TASKS[task]+"\n\n"+menu)
                for seed in SEEDS[:n]:
                    key = f"why-{name}-{policy}-{temp:g}-{arm}-{task}-{seed}"
                    payload = dict(body,seed=seed,messages=[body["messages"][0], user])
                    jobs.append(old.job(key,payload))
                    maps[key] = dict(menu=name, policy=policy, temperature=temp, arm=arm, task=task,
                                     seed=seed, order=order, anchor=int(anchor),
                                     wording=panels.get("wording",""), layout=panels.get("layout",""),
                                     script=panels.get("script",""), modified=entry["labels"][0],
                                     bare=entry["labels"][1])
                    formats[key] = task
    if len({live.sha(j[2]) for j in jobs})!=11520 or len(maps)!=11520:
        raise ValueError("Unexpected schedule or duplicate payload")
    jobs, checks = old.schedule(jobs,formats)
    return jobs, maps, checks


def parse(wave, meta, record):
    status, content = live.response(record)
    if status!="completed":
        return status, {}
    text = content.strip()
    digit = text
    if text and meta["task"]!="digit":
        digit = text.splitlines()[0].strip()
    if not re.fullmatch("[1-7]",digit):
        return "invalid_output", dict(text=content)
    return status, dict(position=int(digit), item=meta["order"][int(digit)-1], text=content)


def design():
    scripts.verify()
    summary = old.summary(*choices())
    if summary["maximum_rate_card_usd"]>BUDGET:
        raise ValueError("Over budget")
    sources = [Path(__file__), HERE/"plan.md", scripts.LOCK, f.LOCK, swap.LOCK]
    return dict(choices=summary, seeds=SEEDS, prompts=TASKS, budget_usd=BUDGET,
                sources={str(p.relative_to(HERE.parent)): live.sha(p.read_bytes()) for p in sources})


def verify():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Inputs changed since registration")


def configure():
    collect.m = SimpleNamespace(RESULTS=RESULTS, RAW=HERE.parents[1]/".runs"/HERE.name,
                                LOCK=LOCK, CFG={"budgets_usd":{"choices":BUDGET}}, live=live,
                                old=old, prior=base.prior, choices=choices)
    collect.output = parse


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","check","run","replay"))
    action = parser.parse_args().action
    if action=="freeze":
        live.lock_file(LOCK,design())
    verify()
    configure()
    if action in ("run","replay"):
        collect.execute("choices",action)
    else:
        print(json.loads(LOCK.read_bytes())["choices"])
