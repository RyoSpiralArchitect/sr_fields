"""Compile paired prefix swaps and bind the sealed movement collector to this study."""
import argparse
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import permutations, product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
prior = import_module("movement-orders.study")
base, old, live, collect = prior.base, prior.old, prior.live, prior.collect
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
SEEDS = tuple(range(121301, 121349))
PREFIX = {"A": "76", "B": "67"}
ORIGINAL = "15243"
BUDGET = 4


def tails():
    for perm in permutations("5243"):
        right = "1" + "".join(perm)
        yield right, right
        yield right, right.translate(str.maketrans("12", "21"))


@lru_cache(maxsize=1)
def choices():
    templates = {}
    jobs, factors, _ = prior.choices()
    for key, _, raw, _, _ in jobs:
        row = factors[key]
        if row["order"][2:] == ORIGINAL and row["order"][:2] in PREFIX.values():
            templates[row["policy"], row["temperature"], row["order"][:2]] = raw
    jobs, maps = [], {}
    for (right, tail), (policy, temp, head) in product(tails(), sorted(templates)):
        order = head + tail
        arm = "A" if head == PREFIX["A"] else "B"
        body = json.loads(templates[policy, temp, head])
        menu = "\n".join(f"{p}. {base.ITEMS[i]['text']}" for p, i in enumerate(order, 1))
        body["messages"][1]["content"] = base.CFG["first"] + "\n\n" + menu
        if tail == ORIGINAL and live.packed(body) != templates[policy, temp, head]:
            raise ValueError("Original menu differs from discovery")
        for seed in SEEDS if tail == ORIGINAL else SEEDS[:6]:
            copies = ("main", "repeat") if tail == ORIGINAL and seed in SEEDS[:12] else ("main",)
            for copy in copies:
                key = f"swap-{order}-{policy}-{temp:g}-{seed}-{copy}"
                maps[key] = dict(policy=policy, temperature=temp, seed=seed, order=order, arm=arm,
                                 tail=tail, right_tail=right, copy=copy)
                jobs.append(old.job(key, dict(body, seed=seed)))
    counts = Counter(live.sha(j[2]) for j in jobs)
    if (len(maps) != 5472 or Counter(counts.values()) != {1: 5088, 2: 192}
            or set(SEEDS).intersection((*prior.SEEDS, *base.CFG["seeds"]))):
        raise ValueError("Unexpected request inventory")
    jobs, checks = old.schedule(jobs, dict.fromkeys(maps, "digit"))
    return jobs, maps, checks


def design():
    prior.verify()
    sources = [Path(__file__), HERE / "plan.md", prior.LOCK, prior.RESULTS / "choices/coverage.json"]
    summary = old.summary(*choices())
    if summary["maximum_rate_card_usd"] > BUDGET:
        raise ValueError("Cost envelope exceeds registered limit")
    return dict(choices=summary, budget_usd=BUDGET, seeds=SEEDS, prefix=PREFIX,
                sources={str(p.relative_to(HERE.parent)): live.sha(p.read_bytes()) for p in sources})


def verify():
    if live.packed(design()) != live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Frozen inputs changed")


def configure():
    collect.m = SimpleNamespace(RESULTS=RESULTS, RAW=HERE.parents[1] / ".runs" / HERE.name,
                                LOCK=LOCK, CFG={"budgets_usd": {"choices": BUDGET}}, live=live,
                                old=old, prior=base.prior, choices=choices)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "check", "run", "replay"))
    action = parser.parse_args().action
    if action == "freeze":
        live.lock_file(LOCK, design())
    verify()
    configure()
    if action in ("run", "replay"):
        collect.execute("choices", action)
    else:
        print(json.loads(LOCK.read_bytes())["choices"])
