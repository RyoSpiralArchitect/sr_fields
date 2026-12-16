"""Independent three-site script cross with the original seven menu actions."""
import argparse
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import factors as f

HERE, live, old, collect = f.HERE, f.live, f.old, f.collect
LOCK = HERE / "script-lock.json"
RESULTS = HERE / "script-results"
SEEDS = tuple(range(131401,131413))
BUDGET = 1.2
PACE = dict(requests_per_second=4, tokens_per_minute=1_200_000)


@lru_cache(maxsize=1)
def choices():
    source, meta, _ = f.choices()
    templates = {}
    for key, _, raw, _, _ in source:
        r = meta[key]
        if r["anchor"] and r["seed"] == f.SEEDS[0] and r["copy"] == "main":
            templates[r["policy"],r["temperature"],r["arm"]] = raw
    jobs, maps = [], {}
    for settings, bits in product(sorted(templates), product("MK", repeat=3)):
        policy, temp, arm = settings
        body = json.loads(templates[settings])
        original = body["messages"][1]["content"]
        lines = original.splitlines()
        for pos, mode in zip((1 if arm=="A" else 2, 4, 6), bits):
            if lines[pos+1].count("立ち止ま") != 1:
                raise ValueError("Script site mismatch")
            if mode == "K":
                lines[pos+1] = lines[pos+1].replace("立ち止ま", "たちどま")
        text = "\n".join(lines)
        if len(text) != len(original) or text.replace("たちどま","立ち止ま") != original:
            raise ValueError("Changed wording or character count")
        body["messages"][1]["content"] = text
        code = "".join(bits)
        for seed in SEEDS:
            key = f"script-{code}-{arm}-{policy}-{temp:g}-{seed}"
            maps[key] = dict(sites=code, policy=policy, temperature=temp, arm=arm,
                             order=f.prior.PREFIX[arm]+f.prior.ORIGINAL, seed=seed)
            jobs.append(old.job(key, dict(body,seed=seed)))
    if len({live.sha(j[2]) for j in jobs}) != 1536 or set(SEEDS).intersection(f.SEEDS):
        raise ValueError("Invalid script panel")
    jobs, checks = old.schedule(jobs,dict.fromkeys(maps,"digit"))
    return jobs, maps, checks


def design():
    f.verify()
    summary = old.summary(*choices())
    if summary["maximum_rate_card_usd"] > BUDGET:
        raise ValueError("Script budget exceeded")
    return dict(choices=summary, seeds=SEEDS, budget_usd=BUDGET, pace=PACE,
                sources={p.name:live.sha(p.read_bytes()) for p in (f.LOCK, Path(__file__), HERE/"script-plan.md")})


def verify():
    if live.packed(design()) != live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Script study inputs changed")


def configure():
    runner = SimpleNamespace(PROTOCOL=PACE, RATES=old.RATES, readers=old.readers)
    collect.m = SimpleNamespace(RESULTS=RESULTS, RAW=HERE.parents[1]/".runs"/"movement-script-check",
                                LOCK=LOCK, CFG={"budgets_usd":{"choices":BUDGET}}, live=live, old=runner,
                                prior=f.base.prior, choices=choices)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze","check","run","replay"))
    action = parser.parse_args().action
    if action == "freeze":
        live.lock_file(LOCK, design())
    verify()
    configure()
    if action in ("run","replay"):
        collect.execute("choices",action)
    else:
        print(json.loads(LOCK.read_bytes())["choices"])
