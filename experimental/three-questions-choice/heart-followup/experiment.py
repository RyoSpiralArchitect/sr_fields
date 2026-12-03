"""Run a matched factorial dissection of the English HeartField using the original requests."""

import argparse
from copy import deepcopy
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run as original
from run import live

RUN = original.ROOT / ".runs" / "three-questions-heart"
SEEDS = range(92301, 92333)


def design():
    prev, metadata, old_lock = original.design()
    assert old_lock == json.loads((original.HERE / "design-lock.json").read_text())
    templates = {}
    reference = {}
    for k, _, payload, _, _ in prev:
        r = metadata[k]
        if r["language"] != "en" or r["seed"] != original.CONFIG["first_seed"]:
            continue
        body = json.loads(payload)
        reference[r["policy"]] = body["messages"][0]["content"]
        if r["policy"] == "baseline":
            templates[r["order"]] = body
    assert len(templates) == 6 and len(reference) == 14
    base = reference["baseline"]
    cards = json.loads(reference["all"][len(base) :])["fields"]
    (card,) = [x for x in cards if x["id"] == "HeartField"]

    def attach(selected):
        return base + "\n\n" + json.dumps({"fields": selected}, ensure_ascii=False, indent=2)

    systems = dict(
        baseline=base, all=attach(cards), other11=attach([x for x in cards if x["id"] != "HeartField"])
    )
    for group, name in [("real", "HeartField"), ("alias", "FieldCard")]:
        for bits in itertools.product("01", repeat=4):
            edited = dict(
                card,
                id=name,
                when=card["when"] if bits[0] == "1" else "",
                moves=[s for s, b in zip(card["moves"], bits[1:]) if b == "1"],
            )
            systems[group + "-" + "".join(bits)] = attach([edited])
    assert systems["real-1111"] == reference["HeartField"] and systems["all"] == reference["all"]
    assert len(set(systems.values())) == len(systems) == 35
    jobs = []
    rows = {}
    for policy, system in systems.items():
        for order, template in templates.items():
            body = deepcopy(template)
            body["messages"][0]["content"] = system
            for seed in SEEDS:
                body["seed"] = seed
                key = f"heart-en-{policy}-{order}-{seed}"
                jobs.append((key, original.MODEL, live.packed(body), *live.cost_limit(body)))
                rows[key] = dict(id=key, language="en", policy=policy, seed=seed, order=order)
    jobs.sort(key=lambda j: live.sha(live.packed(["heart-factorial-en-1", j[0]])))
    assert len(rows) == len(jobs) == 6720
    lock = dict(
        requests=len(rows),
        ordered_payloads_sha256=live.inventory(jobs),
        instructions={k: live.sha(v.encode()) for k, v in systems.items()},
        plan_sha256=live.sha((HERE / "plan.md").read_bytes()),
        parent_inventory=old_lock["ordered_payloads_sha256"],
        first_seed=SEEDS.start,
        last_seed=SEEDS.stop - 1,
        maximum_rate_card_usd=round(sum(x[-1] for x in jobs), 6),
    )
    return jobs, rows, lock


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "check", "generate", "recover"))
    args = p.parse_args()
    jobs, rows, lock = design()
    target = HERE / "design-lock.json"
    if args.action == "freeze":
        live.lock_file(target, lock)
        print("Locked", len(jobs), "requests; USD pessimistic envelope", lock["maximum_rate_card_usd"])
    elif json.loads(target.read_text()) != lock:
        raise ValueError("Frozen factorial has changed")
    else:
        if args.action == "generate":
            RUN.mkdir(parents=True, mode=0o700, exist_ok=True)
            original.run(jobs, lock, run_dir=RUN)
        if args.action in ("generate", "recover"):
            original.recover(jobs, rows, run_dir=RUN, results=HERE / "results")
        else:
            print("Verified", len(jobs), "factorial requests")
