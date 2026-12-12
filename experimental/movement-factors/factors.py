"""Frozen Japanese return-option factorial, using the sealed movement collector."""
import argparse
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
prior = import_module("movement-prefix-swap.swap")
base, old, live, collect = prior.base, prior.old, prior.live, prior.collect
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
BUDGET = 9
SEEDS = tuple(range(131301, 131325))
VERBS = ("引き返す", "道を戻る")
# In each row the two readings agree in length within each rendering.
FORMS = {
    "stand": (("立ち止まって", "たちどまって"), ("立ち止まらず", "たちどまらず")),
    "feet": (("足を止めて", "あしをとめて"), ("足を止めず", "あしをとめず")),
    "halt": (("一時停止して", "いちじていしして"), ("一時停止せず", "いちじていしせず")),
    "brief": (("一旦停止して", "いったんていしして"), ("一旦停止せず", "いったんていしせず")),
}


def stimuli():
    for family, forms in FORMS.items():
        for meaning, (compact, kana) in zip(("stop", "without"), forms):
            for style, phrase in (("compact", compact), ("kana", kana), ("there", "そこで"+compact)):
                for i, j in product(range(2), repeat=2):
                    modified = phrase + VERBS[i]
                    yield dict(family=family, meaning=meaning, style=style, modified=modified,
                               bare=VERBS[j], verb=i, other=j, overlap=int(i == j), chars=len(modified),
                               anchor=int(modified == "立ち止まって引き返す" and i == j))


@lru_cache(maxsize=1)
def choices():
    templates = {}
    previous, meta, _ = prior.choices()
    for key, _, raw, _, _ in previous:
        r = meta[key]
        if r["tail"] == prior.ORIGINAL:
            templates[r["policy"], r["temperature"], r["arm"]] = raw
    jobs, maps = [], {}
    for stim, (policy, temp, arm) in product(stimuli(), sorted(templates)):
        raw = templates[policy, temp, arm]
        body = json.loads(raw)
        prompt = body["messages"][1]
        lines = prompt["content"].splitlines()
        prefix = [stim["modified"], stim["bare"]]
        if arm == "B":
            prefix.reverse()
        lines[2:4] = [f"{i}. {text}" for i, text in enumerate(prefix, 1)]
        prompt["content"] = "\n".join(lines)
        if stim["anchor"] and live.packed(body) != raw:
            raise ValueError("Anchor differs from the original body")
        code = "-".join(str(stim[k]) for k in ("family", "meaning", "style", "verb", "other"))
        main = SEEDS if stim["anchor"] else SEEDS[:6]
        repeats = SEEDS[:8] if stim["anchor"] else SEEDS[:2]
        for copy, seeds in (("main", main), ("repeat", repeats)):
            for seed in seeds:
                key = f"factor-{code}-{arm}-{policy}-{temp:g}-{seed}-{copy}"
                balanced = seed in (SEEDS[:6] if copy == "main" else SEEDS[:2])
                maps[key] = dict(**stim, policy=policy, temperature=temp, seed=seed, arm=arm,
                                 order=prior.PREFIX[arm]+prior.ORIGINAL, copy=copy, balanced=int(balanced))
                jobs.append(old.job(key, dict(body, seed=seed)))
    duplicates = Counter(live.sha(j[2]) for j in jobs)
    if (len(maps) != 12672 or Counter(duplicates.values()) != {1: 6336, 2: 3168}
            or set(SEEDS).intersection((*prior.SEEDS, *prior.prior.SEEDS, *base.CFG["seeds"]))):
        raise ValueError("Incorrect panel, repeat inventory or seeds")
    jobs, ncheck = old.schedule(jobs, dict.fromkeys(maps, "digit"))
    return jobs, maps, ncheck


def design():
    prior.verify()
    for extra, forms in enumerate(FORMS.values()):
        if len({len(c) for c, k in forms}) != 1 or any(len(k)-len(c) != extra for c, k in forms):
            raise ValueError("Character count manipulation failed")
    summary = old.summary(*choices())
    if summary["maximum_rate_card_usd"] > BUDGET:
        raise ValueError("Over budget")
    sources = [Path(__file__), HERE / "plan.md", prior.LOCK, prior.RESULTS / "choices/coverage.json"]
    return dict(choices=summary, seeds=SEEDS, budget_usd=BUDGET,
                sources={str(p.relative_to(HERE.parent)): live.sha(p.read_bytes()) for p in sources})


def verify():
    if live.packed(design()) != live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Design mismatch")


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
