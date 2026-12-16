"""Recover exact bread-first parents and build the three independent reply requests."""
from collections import Counter
import csv
from functools import lru_cache
from importlib import import_module
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
previous = import_module("reading-size-and-choice-notice.run")
old = previous.d
live = old.live
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
RAW = HERE.parents[1] / ".runs" / HERE.name
ORDERS = ("312", "321")
SEEDS = tuple(range(99601, 99613))
ARMS = ("generic", "number", "quote")
BREAD = "一つパンを選ぶなら？"
NUMBER = "先ほど選んだ1番の発話"
ROLES = ("bread", "permission", "no_errand", "mixed", "unclear")
JUDGES = old.readers.READERS
BUDGET = dict(parents=1, replies=3, readings=35)
FACTORS = ("policy", "temperature", "order", "seed", "cue")
BLIND = (HERE / "reader.md").read_text()


def read_csv(path):
    with path.open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def source():
    choice_seal, next_seal = (previous.verified_csv(w) for w in ("choice", "followup"))
    root = old.RESULTS
    first = {r["id"]: r for r in read_csv(root / "choice/observations.csv")}
    second = {r["parent"]: r for r in read_csv(root / "followup/observations.csv")}
    jobs, maps, _ = old.choices()
    if live.inventory(jobs) != choice_seal["inventory_sha256"] or {j[0] for j in jobs} != set(first):
        raise ValueError("The parent-generation inventory does not match its seal")
    historical, families, frame, templates = [], {}, [], {}
    for key, _, raw, _, _ in jobs:
        m, r = maps[key], first[key]
        if m["mode"] != "preview":
            continue
        follow = second[key]
        if (r["status"] != "completed" or not re.fullmatch("[123]", r["text"].strip())
                or r["text"].strip() != r["position"] or r["choice"] != m["order"][int(r["position"]) - 1]
                or any(str(m[k]) != r[k] for k in (*FACTORS, "actual"))
                or any(follow[k] != r[k] for k in (*FACTORS, "actual"))
                or follow["locked_position"] != r["position"] or follow["locked_choice"] != r["choice"]):
            raise ValueError("Archived choice and follow-up linkage failed")
        body = json.loads(raw)
        k = key + "-follow"
        original = old.followup_body(body, r["text"], m["actual"])
        historical.append(old.job(k, original))
        families[k] = m["actual"]
        if m["order"] not in ORDERS:
            continue
        facts = {name: m[name] for name in FACTORS}
        frame.append(dict(parent=key, cohort="archive", **facts, status=r["status"], position=r["position"],
                          choice=r["choice"], digit=r["text"], old_task=m["actual"],
                          old_position=follow["position"], old_choice=follow["choice"], body=body))
        if m["seed"] == old.SEEDS[0]:
            templates[key] = (facts, body)
    historical, _ = old.schedule(historical, families)
    if live.inventory(historical) != next_seal["inventory_sha256"] or len(second) != len(historical):
        raise ValueError("Exact historical follow-up bytes cannot be reconstructed")
    if len(frame) != 384 or len(templates) != 32 or sum(x["choice"] == "3" for x in frame) != 254:
        raise ValueError("Unexpected archive sampling frame")
    return frame, templates


@lru_cache(maxsize=1)
def fresh():
    rows, jobs = {}, []
    for facts, body in source()[1].values():
        for seed in SEEDS:
            entry = dict(facts, seed=seed)
            key = "fresh-" + "-".join(str(entry[n]) for n in FACTORS)
            rows[key] = dict(cohort="fresh", **entry)
            jobs.append(old.job(key, dict(body, seed=seed)))
    if len(rows) != 384 or set(SEEDS) & set(old.SEEDS):
        raise ValueError("Fresh seed factorial incomplete")
    jobs, ncheck = old.schedule(jobs, dict.fromkeys(rows, "number_only"))
    return jobs, rows, ncheck


def make_reply(body, digit, arm):
    if digit.strip() != "1" or arm not in ARMS:
        raise ValueError("This intervention requires a recorded bread choice at position one")
    user = body["messages"][-1]["content"]
    if user.split("\n\n")[-1].splitlines()[0] != "1. " + BREAD:
        raise ValueError("The first item must be the exact bread prompt")
    follow = old.followup_body(body, digit, "reply")
    message = follow["messages"][-1]
    if arm != "generic":
        if not message["content"].startswith(old.PREFIX):
            raise ValueError("Changed historical task prefix")
        explicit = NUMBER + ("「" + BREAD + "」" if arm == "quote" else "")
        message["content"] = message["content"].replace("先ほど選んだ番号の発話", explicit, 1)
    return follow


def replies(frame):
    jobs, maps, family = [], {}, {}
    for r in frame:
        if r["status"] != "completed" or str(r["choice"]) != "3":
            continue
        if str(r["position"]) != "1" or r["order"] not in ORDERS:
            raise ValueError("Ineligible parent in paired cohort")
        for arm in ARMS:
            k = r["parent"] + "-" + arm
            meta = {n: r[n] for n in ("parent", "cohort", *FACTORS, "old_task", "old_position", "old_choice")}
            maps[k] = dict(meta, arm=arm)
            jobs.append(old.job(k, make_reply(r["body"], r["digit"], arm)))
            family[k] = arm
    jobs, ncheck = old.schedule(jobs, family)
    if len(maps) != 3 * len({v["parent"] for v in maps.values()}):
        raise ValueError("Incomplete matched triple")
    return jobs, maps, ncheck


def judge_body(j, text):
    schema = dict(type="object", additionalProperties=False, required=["role"],
                  properties=dict(role=dict(type="string", enum=list(ROLES))))
    body = dict(model=JUDGES[j], n=1, store=False, service_tier="default",
                response_format=dict(type="json_schema", json_schema=dict(name="reply_role", strict=True, schema=schema)),
                messages=[dict(role="system", content=BLIND),
                          dict(role="user", content=live.packed({"answer": text}).decode())])
    if j == "a":
        body.update(temperature=0, top_p=1, max_completion_tokens=80)
    else:
        body.update(reasoning_effort="low", max_completion_tokens=384)
    return body


def readings(rows):
    forms = {}
    for r in rows:
        if r["status"] == "completed":
            h = live.sha(r["text"].encode())
            if forms.setdefault(h, r["text"]) != r["text"]:
                raise ValueError("Reply text hash collision")
    jobs, maps, families = [], {}, {}
    for h, text in forms.items():
        for j in JUDGES:
            k = j + "-" + h
            jobs.append(old.job(k, judge_body(j, text)))
            maps[k] = dict(form=h, judge=j)
            families[k] = j
    jobs, ncheck = old.schedule(jobs, families)
    return jobs, maps, ncheck


def lock_value():
    archived = source()[0]
    generator, cells, _ = fresh()
    possible = [dict(cells[k], parent=k, choice="3", status="completed", position="1", digit="1",
                     old_task="", old_position="", old_choice="", body=json.loads(b)) for k, _, b, _, _ in generator]
    inputs = [HERE / n for n in ("study.py", "plan.md", "reader.md", "run.py")]
    inputs += [old.HERE / n for n in ("design-lock.json", "design.py", "run.py", "collection.py",
                                       "results/choice/coverage.json", "results/followup/coverage.json")]
    lock = dict(archive_frame=384, archive_eligible=254, fresh_seeds=list(SEEDS),
                parents=old.summary(*fresh()), archive_replies=old.summary(*replies(archived)),
                possible_fresh_replies_for_literal_one=old.summary(*replies(possible)),
                costs_usd=BUDGET, rates={m:old.RATES[m] for m in (old.LUNA_LOCK["model"], *JUDGES.values())},
                sources={str(p.relative_to(HERE.parent)): live.sha(p.read_bytes()) for p in inputs})
    if (lock["parents"]["maximum_rate_card_usd"] > BUDGET["parents"]
            or sum(lock[x]["maximum_rate_card_usd"] for x in ("archive_replies", "possible_fresh_replies_for_literal_one")) > BUDGET["replies"]):
        raise ValueError("Design exceeds the generation budget")
    return lock


def verify_lock():
    if lock_value() != json.loads(LOCK.read_bytes()):
        raise ValueError("Source files, schedule or sampling frame differ from preregistration")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "check"))
    if p.parse_args().action == "freeze":
        live.lock_file(LOCK, lock_value())
    verify_lock()
    print("Verified 254 archive parents, 384 new seed slots and three frozen continuation templates.")
