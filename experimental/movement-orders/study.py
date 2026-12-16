"""Additional choice orders and natural continuations using the sealed seven-movement runner."""
import argparse
from collections import Counter
from functools import lru_cache
from itertools import permutations, product
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "seven-movements"
sys.path.insert(0, str(PREVIOUS))
import collect
import movements as base

live, old = base.live, base.old
SEEDS = range(121201, 121213)
BUDGETS = dict(choices=7, narrations=1, readings=20)
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"


def skeletons():
    # Relabel one even Williams square twice, rejecting all previously used skeletons.
    used = {order.replace("7", "") for order in base.orders()}
    pattern = (0, 1, 5, 2, 4, 3)
    result = []
    for labels in permutations("123456"):
        square = ["".join(labels[(x + offset) % 6] for x in pattern) for offset in range(6)]
        if used.isdisjoint(square):
            result.extend(square)
            used.update(square)
        if len(result) == 12:
            break
    pairs = Counter(pair for row in result for pair in zip(row, row[1:]))
    if pairs != dict.fromkeys(permutations("123456", 2), 2):
        raise ValueError("Unbalanced six-action neighbors")
    return result


def menus():
    orders = {order: "repeat" for order in base.orders()}
    fresh = [s[:p] + "7" + s[p:] for s in skeletons() for p in range(7)]
    orders.update(dict.fromkeys(fresh, "insert"))
    if len(orders) != 98 or any(Counter(o[p] for o in fresh) != dict.fromkeys(base.ITEMS, 12)
                                for p in range(7)):
        raise ValueError("Repeated or unbalanced menu")
    return orders


@lru_cache(maxsize=1)
def choices():
    # Use actual old payloads as templates, retaining the original first-turn wording.
    templates = {}
    for _, _, raw, _, _ in base.choices()[0]:
        body = json.loads(raw)
        templates[body["messages"][0]["content"], body["temperature"]] = raw
    jobs, maps = [], {}
    for (order, panel), policy, temp in product(menus().items(), base.CFG["policies"], base.CFG["temperatures"]):
        body = json.loads(templates[base.system(policy), temp])
        menu = "\n".join(f"{i}. {base.ITEMS[item]['text']}" for i, item in enumerate(order, 1))
        body["messages"][1]["content"] = base.CFG["first"] + "\n\n" + menu
        for seed in SEEDS:
            key = f"order-{policy}-{temp:g}-{order}-{seed}"
            maps[key] = dict(policy=policy, temperature=temp, order=order, seed=seed, panel=panel,
                             skeleton=order.replace("7", ""), slot=order.index("7") + 1)
            jobs.append(old.job(key, dict(body, seed=seed)))
    if len(maps) != 9408 or set(SEEDS).intersection(base.CFG["seeds"]):
        raise ValueError("Invalid choice grid")
    jobs, checks = old.schedule(jobs, dict.fromkeys(maps, "digit"))
    return jobs, maps, checks


def narrations(rows):
    payloads = {j[0]: j[2] for j in choices()[0]}
    jobs, maps, family = [], {}, {}
    for item in "567":
        eligible = [r for r in rows if r["status"] == "completed" and r["item"] == item]
        eligible.sort(key=lambda r: old.order_key("movement-follow-12", r["id"]))
        for r in eligible[:96]:
            parent = r["id"]
            if r["text"].strip() != r["position"] or r["order"][int(r["position"]) - 1] != item:
                raise ValueError("Inconsistent first turn")
            for arm in base.ARMS:
                key = parent + "-" + arm
                body = base.later(json.loads(payloads[parent]), r["text"], item, arm)
                jobs.append(old.job(key, body))
                maps[key] = dict(parent=parent, history=parent, sample="free", target=item,
                                 target_position=r["position"], arm=arm,
                                 **{k: r[k] for k in (*base.FACTORS, "panel")})
                family[key] = arm
    jobs, checks = old.schedule(jobs, family)
    return jobs, maps, checks


def build(wave):
    if wave == "choices":
        return *choices(), {}, []
    source, compiler = {"narrations": ("choices", narrations), "readings": ("narrations", base.readings)}[wave]
    rows, seal = collect.public(source)
    source_jobs, source_maps, _, upstream, _ = build(source)
    if (seal["inventory_sha256"] != live.inventory(source_jobs) or seal["upstream"] != upstream
            or seal["map_sha256"] != live.sha(live.packed(source_maps))
            or {r["id"] for r in rows} != set(source_maps)
            or any(r[k] != str(v) for r in rows for k, v in source_maps[r["id"]].items())):
        raise ValueError("Upstream schedule mismatch")
    return *compiler(rows), {source: seal["receipts_sha256"]}, []


def design():
    base.check_lock()
    sources = [Path(__file__), HERE / "plan.md", base.LOCK, PREVIOUS / "results/choices/coverage.json"]
    return dict(choices=old.summary(*choices()), seeds=list(SEEDS), skeletons=skeletons(),
                orders=menus(), budgets_usd=BUDGETS,
                sources={str(p.relative_to(HERE.parent)): live.sha(p.read_bytes()) for p in sources})


def configure():
    # The historical CLI reads paths and wave builders from its module namespace.
    # Bind only that CLI to this study, leaving the original compiler intact.
    collect.m = SimpleNamespace(RESULTS=RESULTS, RAW=HERE.parents[1] / ".runs" / HERE.name,
                                LOCK=LOCK, CFG={"budgets_usd": BUDGETS}, live=live, old=old,
                                prior=base.prior, CODES=base.CODES)
    collect.build = build


def verify():
    if design() != json.loads(LOCK.read_bytes()):
        raise ValueError("Frozen schedule or inputs changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "check", "run", "replay"))
    parser.add_argument("wave", nargs="?", choices=(*BUDGETS, "all"), default="all")
    args = parser.parse_args()
    if args.action == "freeze":
        live.lock_file(LOCK, design())
    verify()
    configure()
    if args.action in ("run", "replay"):
        for wave in BUDGETS if args.wave == "all" else (args.wave,):
            collect.execute(wave, args.action)
    else:
        print(json.loads(LOCK.read_bytes())["choices"])
