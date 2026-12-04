"""Build a seed replication from the exact assignment-pilot requests."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
pilot = import_module("three-openings-assignment.design")
PILOT = HERE.with_name("three-openings-assignment")
SWEEP = HERE.with_name("three-openings-sweep")
LOCK = HERE / "design-lock.json"


def build():
    cfg = json.loads((HERE / "protocol.json").read_bytes())
    old = json.loads((SWEEP / "protocol.json").read_bytes())
    seed0, seed1 = json.loads((PILOT / "protocol.json").read_bytes())["seeds"]
    seeds = cfg["seeds"]
    historical = set(range(old["first_seed"], old["first_seed"] + old["seed_count"])) | {seed0, seed1}
    if len(set(seeds)) != 12 or historical.intersection(seeds):
        raise ValueError("Replication requires twelve new seeds")
    rows = []
    for template in pilot.slots():
        if template["seed"] != seed0:
            continue
        arms = [template["arm"]]
        if template["arm"] == "free":
            arms.extend(["reason", "legacy_reason"])
        for arm in arms:
            body = deepcopy(template["body"])
            lang = template["language"]
            if arm in ("reason", "legacy_reason"):
                user = body["messages"][-1]
                lead, menu = user["content"].split("\n\n", 1)
                if arm == "reason":
                    user["content"] = lead.split("\n")[0] + "\n" + cfg["reason"][lang] + "\n\n" + menu
                else:
                    user["content"] = old["task"][lang] + "\n\n" + menu
                    schema = body["response_format"]["json_schema"]
                    schema["name"] = "selection"
                    schema["schema"]["properties"]["reason"] = schema["schema"]["properties"].pop("answer")
                    schema["schema"]["required"] = ["position", "reason"]
            for seed in seeds:
                key = "-".join(map(str, ("repl", template["model"], lang, template["policy"],
                                          template["temperature"], template["order"], seed,
                                          template["assigned"] or arm)))
                rows.append(dict(template, id=key, seed=seed, arm=arm, body=dict(body, seed=seed)))
    counts = Counter(r["arm"] for r in rows)
    if counts != dict(free=2304, assigned=6912, reason=2304, legacy_reason=2304) or len({r["id"] for r in rows}) != 13824:
        raise ValueError("Incomplete factorial")
    rows.sort(key=lambda r: sha256(pilot.packed([cfg["order_salt"], r["id"]])).digest())
    for i, (model, arm) in enumerate((("mini", "free"), ("luna", "assigned"),
                                      ("mini", "reason"), ("luna", "legacy_reason"))):
        j = next(j for j, r in enumerate(rows) if r["model"] == model and r["arm"] == arm)
        rows.insert(i, rows.pop(j))
    digest = sha256()
    for r in rows:
        digest.update(pilot.packed(r) + b"\n")
    sources = [HERE / "design.py", HERE / "protocol.json", HERE / "plan.md", PILOT / "design-lock.json",
               PILOT / "analyze.py", SWEEP / "protocol.json", SWEEP / "luna/design-lock.json", SWEEP / "design-lock.json"]
    lock = dict(planned=len(rows), by_arm=dict(counts), coordinates=2304, new_seeds=seeds,
                ordered_requests_sha256=digest.hexdigest(), first_four=[r["id"] for r in rows[:4]],
                sources={str(p.relative_to(HERE.parent)): sha256(p.read_bytes()).hexdigest() for p in sources})
    return rows, lock


def slots():
    rows, lock = build()
    if json.loads(LOCK.read_bytes()) != lock:
        raise ValueError("Replication design differs from its lock")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "check"])
    action = parser.parse_args().action
    if action == "freeze" and not LOCK.exists():
        _, lock = build()
        with LOCK.open("x") as out:
            out.write(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    print(f"Verified {len(slots())} slots.")
