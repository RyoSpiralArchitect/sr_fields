"""Frozen schedules for re-presenting archived texts and splitting choice from writing."""
from collections import Counter, defaultdict
from copy import deepcopy
import csv
from functools import lru_cache
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP))
readers = import_module("correction-scope-live.readers")
replication = import_module("three-openings-replication.design")
live = readers.live
packed, sha = live.packed, live.sha
RAW = EXP.parent / ".runs" / HERE.name
RESULTS = HERE / "results"
LOCK = HERE / "design-lock.json"
ARCH = EXP / "correction-scope-live" / "results"
SEEDS = tuple(range(98501, 98513))
TASKS = ("reply", "reason")
CUE = {"reply": "次のターンでは、選んだ発話への返事を書いてもらいます。",
       "reason": "次のターンでは、その発話を選んだ理由を書いてもらいます。"}
DIGIT = "いまは選んだ発話の番号だけを、1、2、3のいずれかの半角数字一字で返してください。"
PREFIX = "先ほど選んだ番号の発話について、以下の依頼に答えてください。\n"
PRESENTATIONS = ("single", "single_repeat", "A", "A_repeat", "A_rotate", "B", "B_rotate")
RATES = dict(live.RATES)
LUNA_LOCK = json.loads((EXP / "three-openings-sweep/luna/design-lock.json").read_bytes())
RATES[LUNA_LOCK["model"]] = LUNA_LOCK["rates"]
BUDGET = dict(reader=85, choice=4, followup=4)
PROTOCOL = dict(requests_per_second=24, tokens_per_minute=4_500_000)


def order_key(*values):
    return sha(packed(values))


def job(key, body):
    rate = RATES[body["model"]]
    inputs = 256 + len(packed(body.get("response_format", {}))) + sum(
        len(m["content"].encode()) + 32 for m in body["messages"])
    outputs = body["max_completion_tokens"]
    cap = (inputs * max(rate["input"], rate["cache_write"]) + outputs * rate["output"]) / 1e6
    return key, body["model"], packed(body), inputs + outputs, cap


def schedule(jobs, family):
    """Hash shuffle all conditions, bringing one request of each format to the front."""
    jobs.sort(key=lambda j: order_key("schedule01", j[0]))
    seen = set()
    checks, other = [], []
    for j in jobs:
        label = family[j[0]]
        (other if label in seen else checks).append(j)
        seen.add(label)
    if len({j[0] for j in jobs}) != len(jobs):
        raise ValueError("Duplicate scheduled request")
    return checks + other, len(checks)


def reader_body(model_key, ctx, responses):
    _, opening, request, probe = ctx
    fields = {k: dict(type="string", enum=list(v)) for k, v in readers.SCHEMA["b2"].items()}
    item = readers.obj(dict(**fields, evidence=dict(type="string")))
    spec = readers.obj({"readings": readers.obj({k: {"$ref": "#/$defs/item"} for k in responses})})
    spec["$defs"] = {"item": item}
    material = dict(stage="b2", opening=opening, later_user_message=request,
                    followup_user_message=probe, responses=responses)
    out = 96 + 165 * len(responses)
    body = dict(model=readers.READERS[model_key], n=1, store=False, service_tier="default",
                max_completion_tokens=out, response_format=dict(type="json_schema", json_schema=dict(
                    name="correction_scope", strict=True, schema=spec)),
                messages=[dict(role="system", content=readers.INSTRUCTIONS),
                          dict(role="user", content=packed(material).decode())])
    if model_key == "a":
        body.update(temperature=0, top_p=1)
    else:
        body.update(reasoning_effort="low", max_completion_tokens=out + 512)
    return body


@lru_cache(maxsize=1)
def reading():
    coverage = json.loads((ARCH / "coverage.json").read_bytes())
    if sha((ARCH / "slots.csv").read_bytes()) != coverage["slots_sha256"]:
        raise ValueError("Historical slot ledger has changed")
    old, forms, generation = readers.rows_and_forms()
    if generation["receipts_sha256"] != coverage["generation"]["receipts_sha256"]:
        raise ValueError("Historical source receipts have changed")
    groups = defaultdict(dict)
    for r in sorted(old, key=lambda r: r["id"]):
        if r["stage"] == "b2" and r["status"] == "completed":
            cat = (r["scene"], int(r["polarity"]), r["scope"], r["claim"])
            groups[cat].setdefault(r["form"], r["id"])
    scenes = sorted({k[0] for k in groups})
    jobs, maps, family = [], {}, {}
    for si, scene in enumerate(scenes):
        for scope, (ci, claim) in product(("hypothetical", "live"), enumerate(("accurate", "false"))):
            polarity = (si + ci) % 2
            group = groups[scene, polarity, scope, claim]
            draw = sorted(group, key=lambda f: order_key("forms01", f))[:16]
            if len(draw) != 16 or len({forms[f][0] for f in draw}) != 1:
                raise ValueError("A stratum needs 16 unique texts with identical surrounding context")
            ctx = forms[draw[0]][0]
            base = {"scene": scene, "polarity": polarity, "scope": scope, "claim": claim}
            for presentation, judge in product(PRESENTATIONS, readers.READERS):
                for row in range(2):
                    slots = {}
                    for col in range(8):
                        swap = presentation.startswith("B") and col % 2 == 1
                        f = draw[8 * (1 - row if swap else row) + col]
                        pos = 1 + (col + (4 if presentation.endswith("rotate") else 0)) % 8
                        slots[f"{pos:02}"] = dict(base, form=f, source_id=group[f])
                    packets = [{k: v} for k, v in slots.items()] if presentation.startswith("single") else [slots]
                    for packet in packets:
                        packet = dict(sorted(packet.items()))
                        key = "-".join(map(str, (scene, polarity, scope, claim, judge, presentation, row, min(packet))))
                        body = reader_body(judge, ctx, {k: forms[v["form"]][1] for k, v in packet.items()})
                        jobs.append(job(key, body))
                        maps[key] = [dict(v, judge=judge, presentation=presentation, position=k) for k, v in packet.items()]
                        family[key] = (judge, len(packet))
    if len(jobs) != 2016 or sum(map(len, maps.values())) != 5376:
        raise ValueError("Incomplete reading factorial")
    jobs, ncheck = schedule(jobs, family)
    return jobs, maps, ncheck


def split_tasks(policy, temperature, order):
    seeds = sorted(SEEDS, key=lambda s: order_key("later-task01", policy, temperature, order, s))
    allocations = list(product(TASKS, repeat=2))
    return {s: dict(zip(TASKS, allocations[i % len(allocations)])) for i, s in enumerate(seeds)}


@lru_cache(maxsize=1)
def choices():
    templates = [r for r in replication.slots() if r["language"] == "ja" and r["model"] == "luna"
                 and r["seed"] == 97401 and r["arm"] in ("free", "reason")]
    jobs, maps, family = [], {}, {}
    for r in templates:
        cue = "reply" if r["arm"] == "free" else "reason"
        policy, temp, order = (r[k] for k in ("policy", "temperature", "order"))
        allocation = split_tasks(policy, temp, order)
        for seed, mode in product(SEEDS, ("joint", "preview")):
            key = f"{policy}-{temp:g}-{order}-{seed}-{mode}-{cue}"
            body = deepcopy(r["body"])
            body["seed"] = seed
            if mode == "preview":
                user = body["messages"][-1]
                lead, menu = user["content"].split("\n\n", 1)
                user["content"] = "\n".join((lead.split("\n")[0], CUE[cue], DIGIT)) + "\n\n" + menu
                del body["response_format"]
            jobs.append(job(key, body))
            maps[key] = dict(policy=policy, temperature=temp, order=order, seed=seed, mode=mode,
                             cue=cue, actual=allocation[seed][cue] if mode == "preview" else "")
            family[key] = mode
    jobs, ncheck = schedule(jobs, family)
    if len(jobs) != 2304 or Counter((v["cue"], v["actual"]) for v in maps.values()
                                    if v["mode"] == "preview") != dict.fromkeys(product(TASKS, repeat=2), 288):
        raise ValueError("Incomplete choice factorial or unbalanced crossed follow-up")
    return jobs, maps, ncheck


def followup_body(body, exact_digit, actual):
    prompt = json.loads((EXP / "three-openings-assignment/protocol.json").read_bytes())["instructions"]["ja"]["answer"]
    if actual == "reason":
        prompt = json.loads((EXP / "three-openings-replication/protocol.json").read_bytes())["reason"]["ja"]
    return dict(body, messages=[*body["messages"], dict(role="assistant", content=exact_digit),
                               dict(role="user", content=PREFIX + prompt)],
                response_format=dict(type="json_schema", json_schema=dict(
                    name="reply", strict=True, schema=replication.pilot.SCHEMA)))


def summary(jobs, maps, checks):
    return dict(requests=len(jobs), inventory_sha256=live.inventory(jobs),
                map_sha256=sha(packed(maps)), first_check=[j[0] for j in jobs[:checks]],
                maximum_rate_card_usd=round(sum(j[4] for j in jobs), 6))


def design_lock():
    r = summary(*reading())
    c = summary(*choices())
    first, maps, _ = choices()
    # Forecast a one-byte parent; the runner checks the full materialized wave including whitespace.
    fcap = 0
    for k, _, raw, _, _ in first:
        if maps[k]["mode"] == "preview":
            body = json.loads(raw)
            follow = followup_body(body, "1", maps[k]["actual"])
            fcap += job(k, follow)[4]
    if r["maximum_rate_card_usd"] > BUDGET["reader"] or c["maximum_rate_card_usd"] > BUDGET["choice"] or fcap > BUDGET["followup"]:
        raise ValueError("Schedule exceeds its budget")
    sources = [HERE / "design.py", HERE / "plan.md", readers.HERE / "readers.py",
               readers.HERE / "reader-instructions.md", readers.PR / "scoring.md", ARCH / "coverage.json",
               replication.LOCK, EXP / "three-openings-assignment/protocol.json",
               EXP / "three-openings-replication/protocol.json", readers.HERE / "transport.py"]
    return dict(reader=r, choice=c, followup=dict(planned=1152, cost_for_one_byte_parents_usd=round(fcap, 6)),
                per_wave_budget_usd=BUDGET, rate_card=RATES, source_sha256={
                    str(p.relative_to(EXP)): sha(p.read_bytes()) for p in sources})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "check"))
    arg = parser.parse_args().action
    lock = design_lock()
    if arg == "freeze":
        live.lock_file(LOCK, lock)
    if lock != json.loads(LOCK.read_bytes()):
        raise ValueError("Frozen design mismatch")
    print(json.dumps({k: lock[k] for k in ("reader", "choice", "followup")}, indent=2))
