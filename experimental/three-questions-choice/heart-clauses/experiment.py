"""Freeze and execute an English subclause experiment using the original three-choice transport."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run as original
from run import live

RUN = original.ROOT / ".runs" / "three-questions-heart-clauses"
SEEDS = range(93101, 93133)


def design():
    prev, info, parent_lock = original.design()
    assert parent_lock == json.loads((HERE.parent / "design-lock.json").read_text())
    menus = {}
    full = None
    for key, _, raw, _, _ in prev:
        row = info[key]
        if row["language"] == "en" and row["seed"] == original.CONFIG["first_seed"]:
            if row["policy"] == "baseline":
                menus[row["order"]] = json.loads(raw)
            elif row["policy"] == "HeartField":
                full = json.loads(raw)["messages"][0]["content"]
    assert len(menus) == 6 and full is not None
    base = next(iter(menus.values()))["messages"][0]["content"]
    (card,) = json.loads(full[len(base):])["fields"]
    words = json.loads((HERE / "wording.json").read_text())
    src, ctrl = words["src"], words["format_control"]
    assert src["scene"]["both"] == card["when"] and src["move"]["both"] == card["moves"][0]
    for role in ("scene", "move"):
        assert len(src[role]["both"].split()) == len(ctrl[role].split())

    def prompt(scene, move):
        field = dict(card, when=scene, moves=[move] if move else [])
        return base + "\n\n" + json.dumps({"fields": [field]}, ensure_ascii=False, indent=2)

    systems = {"baseline": base, "intact": full}
    for version in ("src", "alt"):
        for scene, when in words[version]["scene"].items():
            for move, instruction in words[version]["move"].items():
                if version == "alt" and scene == move == "none":
                    continue
                systems[f"{version}-{scene}-{move}"] = prompt(when, instruction)
    systems.update({
        "neutral-neutral": prompt(ctrl["scene"], ctrl["move"]),
        "neutral-both": prompt(ctrl["scene"], src["move"]["both"]),
        "both-neutral": prompt(src["scene"]["both"], ctrl["move"]),
    })
    assert len(systems) == len(set(systems.values())) == 36
    jobs, rows = [], {}
    for policy, system in systems.items():
        for order, template in menus.items():
            body = deepcopy(template)
            body["messages"][0]["content"] = system
            for seed in SEEDS:
                key = f"hcl-en-{policy}-{order}-{seed}"
                body["seed"] = seed
                jobs.append((key, original.MODEL, live.packed(body), *live.cost_limit(body)))
                rows[key] = dict(id=key, language="en", policy=policy, seed=seed, order=order)
    jobs.sort(key=lambda item: live.sha(live.packed(["heart-clauses-1", item[0]])))
    assert len(jobs) == len(rows) == 6912
    bound = sum(j[4] for j in jobs)
    assert bound < original.CONFIG["budget_usd"]
    lock = dict(requests=len(jobs), ordered_payloads_sha256=live.inventory(jobs),
                parent_inventory=parent_lock["ordered_payloads_sha256"],
                instructions={k: live.sha(v.encode()) for k, v in systems.items()},
                sources={n: live.sha((HERE / n).read_bytes()) for n in ("wording.json", "plan.md")},
                first_seed=SEEDS.start, last_seed=SEEDS.stop-1,
                maximum_rate_card_usd=round(bound, 6))
    return jobs, rows, lock


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "check", "generate", "recover"))
    args = parser.parse_args()
    jobs, rows, lock = design()
    target = HERE / "design-lock.json"
    if args.action == "freeze":
        live.lock_file(target, lock)
        print("Locked", len(jobs), "requests. Maximum rate-card USD", lock["maximum_rate_card_usd"])
    elif lock != json.loads(target.read_text()):
        raise ValueError("Frozen request inventory differs")
    elif args.action == "check":
        print("Verified", len(jobs), "requests")
    else:
        if args.action == "generate":
            RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
            original.run(jobs, lock, run_dir=RUN)
        original.recover(jobs, rows, run_dir=RUN, results=HERE / "results")
