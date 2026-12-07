"""Compile the seven-action choice, matched continuations and blinded trace readings."""
from collections import Counter
from functools import lru_cache
from importlib import import_module
from itertools import permutations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP))
prior = import_module("reading-size-and-choice-notice.run")
old, live = prior.d, prior.d.live
CFG = json.loads((HERE / "protocol.json").read_bytes())
ITEMS = {r["id"]: r for r in CFG["items"]}
ARMS = ("generic", "number", "quote")
CODES = tuple("RLFSBO")
RUBRIC = (HERE / "reader.md").read_text()
LOCK = HERE / "design-lock.json"
RESULTS = HERE / "results"
RAW = EXP.parent / ".runs" / HERE.name
FACTORS = ("policy", "temperature", "order", "seed")
JUDGES = old.readers.READERS


def orders():
    base = (0, 1, 6, 2, 5, 3, 4)
    names = dict(zip(base, ITEMS))
    rows = ["".join(names[(x + k) % 7] for x in base) for k in range(7)]
    rows += [r[::-1] for r in rows]
    adjacent = Counter(pair for r in rows for pair in zip(r, r[1:]))
    if (rows[0] != "1234567" or len(set(rows)) != 14
            or any(Counter(r[p] for r in rows) != dict.fromkeys(ITEMS, 2) for p in range(7))
            or adjacent != dict.fromkeys(permutations(ITEMS, 2), 2)):
        raise ValueError("Unbalanced seven-action design")
    return rows


@lru_cache(maxsize=2)
def system(policy):
    compiler = old.replication.pilot
    fields = [f["id"] for f in compiler.catalog()[0]["fields"]] if policy == "all" else []
    prompt = compiler.compile_prompt(preset="custom", mode="structured" if fields else "baseline",
                                     language="ja", field_ids=fields)
    if prompt["instructions_sha256"] != old.LUNA_LOCK["system_hashes"]["ja-" + policy]:
        raise ValueError("Japanese system instructions differ from the historical sweep")
    return prompt["instructions"]


@lru_cache(maxsize=1)
def choices():
    jobs, maps = [], {}
    for policy, temp, order in product(CFG["policies"], CFG["temperatures"], orders()):
        seeds = sorted(CFG["seeds"], key=lambda seed: old.order_key("movement-parents-v1", policy, temp, order, seed))
        menu = "\n".join(f"{p}. {ITEMS[i]['text']}" for p, i in enumerate(order, 1))
        for j, seed in enumerate(seeds):
            key = f"move-{policy}-{temp:g}-{order}-{seed}"
            body = dict(model=CFG["model"], messages=[dict(role="system", content=system(policy)),
                        dict(role="user", content=CFG["first"] + "\n\n" + menu)],
                        seed=seed, temperature=temp, top_p=1, max_completion_tokens=192, n=1,
                        store=False, service_tier="default", reasoning_effort="none")
            maps[key] = dict(policy=policy, temperature=temp, order=order, seed=seed,
                             continuation="free" if j < 3 else "control" if j == 3 else "none")
            jobs.append(old.job(key, body))
    if Counter(r["continuation"] for r in maps.values()) != dict(free=336, control=112, none=896):
        raise ValueError("Incorrect choice allocation")
    jobs, ncheck = old.schedule(jobs, dict.fromkeys(maps, "digit"))
    return jobs, maps, ncheck


def later(body, digit, item, arm):
    pos = digit.strip()
    ref = "先ほど選んだ" + ("番号" if arm == "generic" else pos + "番") + "の行動"
    if arm == "quote":
        ref += "「" + ITEMS[item]["text"] + "」"
    task = ref + "について、以下の依頼に答えてください。\n" + CFG["follow"]
    obj = old.readers.obj
    schema = obj(dict(position=dict(type="integer", enum=list(range(1, 8))), answer=dict(type="string")))
    return dict(body, messages=[*body["messages"], dict(role="assistant", content=digit),
                               dict(role="user", content=task)],
                response_format=dict(type="json_schema", json_schema=dict(name="movement", strict=True, schema=schema)))


def narrations(observed):
    first, settings, _ = choices()
    jobs, maps, family, blocked = [], {}, {}, []
    for k, _, raw, _, _ in first:
        m = settings[k]
        sample = m["continuation"]
        if sample == "none":
            continue
        if sample == "free":
            r = observed[k]
            if r["status"] != "completed":
                blocked.append(k)
                continue
            digits = [r["text"]]
        else:
            digits = list("1234567")
        body = json.loads(raw)
        for digit in digits:
            pos = digit.strip()
            if len(pos) != 1 or pos not in "1234567":
                raise ValueError("Invalid parent digit")
            item = m["order"][int(pos) - 1]
            history = k + "-" + sample + "-" + pos
            for arm in ARMS:
                key = history + "-" + arm
                jobs.append(old.job(key, later(body, digit, item, arm)))
                maps[key] = dict(parent=k, history=history, sample=sample, **{n: m[n] for n in FACTORS},
                                 target=item, target_position=pos, arm=arm)
                family[key] = arm
    jobs, ncheck = old.schedule(jobs, family)
    if len(jobs) + 3 * len(blocked) != 3360 or len({j[2] for j in jobs}) != len(jobs):
        raise ValueError("Invalid or duplicate continuation payloads")
    return jobs, maps, ncheck, sorted(blocked)


def judge(j, text):
    obj = old.readers.obj
    spec = obj(dict(clarity=dict(type="string", enum=["clear", "unclear"]),
                    events=dict(type="array", items=dict(type="string", enum=list(CODES)))))
    body = dict(model=JUDGES[j], messages=[dict(role="system", content=RUBRIC),
                dict(role="user", content=live.packed({"narration": text}).decode())],
                n=1, store=False, service_tier="default", response_format=dict(type="json_schema",
                json_schema=dict(name="movement_trace", strict=True, schema=spec)))
    if j == "a":
        body.update(temperature=0, top_p=1, max_completion_tokens=128)
    else:
        body.update(reasoning_effort="low", max_completion_tokens=448)
    return body


def readings(rows):
    forms = {}
    for r in rows:
        if r["status"] == "completed":
            h = live.sha(r["text"].encode())
            if forms.setdefault(h, r["text"]) != r["text"]:
                raise ValueError("Narration identity collision")
    jobs, maps, family = [], {}, {}
    for h, text in forms.items():
        for j in JUDGES:
            k = j + "-" + h
            jobs.append(old.job(k, judge(j, text)))
            maps[k] = dict(form=h, judge=j)
            family[k] = j
    jobs, ncheck = old.schedule(jobs, family)
    return jobs, maps, ncheck


def design():
    first = choices()
    example = {k: dict(status="completed", text="1") for k in first[1]}
    jobs, maps, checks, _ = narrations(example)
    controls = sorted((k, live.sha(raw)) for k, _, raw, _, _ in jobs if maps[k]["sample"] == "control")
    src = [HERE / name for name in ("movements.py", "collect.py", "protocol.json", "reader.md", "plan.md")]
    src += [old.HERE / "design.py", old.HERE / "run.py", old.readers.HERE / "transport.py",
            EXP / "three-openings-sweep/luna/design-lock.json"]
    plan = dict(choices=old.summary(*first), example_literal_one=old.summary(jobs, maps, checks),
                fixed_control_payloads=live.sha(live.packed(controls)), orders=orders(),
                system_hashes={p:live.sha(system(p).encode()) for p in CFG["policies"]},
                rate_card={m:old.RATES[m] for m in (CFG["model"], *JUDGES.values())},
                sources={str(p.relative_to(EXP)):live.sha(p.read_bytes()) for p in src})
    if plan["choices"]["maximum_rate_card_usd"] > CFG["budgets_usd"]["choices"]:
        raise ValueError("Parent schedule exceeds ceiling")
    if plan["example_literal_one"]["maximum_rate_card_usd"] > CFG["budgets_usd"]["narrations"]:
        raise ValueError("Representative continuation schedule exceeds ceiling")
    return plan


def check_lock():
    if design() != json.loads(LOCK.read_bytes()):
        raise ValueError("Registered study or upstream inputs changed")


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "check"))
    if p.parse_args().action == "freeze":
        live.lock_file(LOCK, design())
    check_lock()
    print("Verified the seven original phrases, all balanced orders and the registered continuation plan.")
