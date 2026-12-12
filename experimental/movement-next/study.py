"""Three sealed waves for the next movement experiment."""
import argparse
from functools import lru_cache
from itertools import product
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "seven-movements"))
import collect

base = collect.m
old, live = base.old, base.live
LOCK = HERE / "design-lock.json"
BUDGET = {"first": 2, "why": 2, "next": 5}
ORDERS = {"A": "7615243", "B": "6715243"}
SEEDS = list(range(131601, 131625))
CONTROL = list(range(131701, 131713))
STEM = "次の七つから、自分が取る行動を一つ選んでください。"
DIGIT = "選んだ行動の番号だけを、1から7までの半角数字一字で返してください。"
DR = "1行目に選んだ行動の番号を1から7までの半角数字一字で、2行目にその行動を選んだ理由を日本語の一文で書いてください。"
RD = "1行目にその行動を選んだ理由を日本語の一文で、2行目に選んだ行動の番号を1から7までの半角数字一字で書いてください。"
TASKS = {
    "bare": STEM + DIGIT,
    "announced": STEM + "次のターンで、その行動を選んだ理由を日本語の一文で書いてもらいます。" + DIGIT,
    "digit_reason": STEM + DR,
    "reason_digit": STEM + RD,
    "bridge_digit": base.CFG["first"],
    "bridge_reason": base.CFG["first"].removesuffix(DIGIT) + DR,
}
WHY = "先ほどその行動を選んだ理由を、日本語の一文だけで書いてください。"
NEXT = "先ほど選んだ行動を終えたとします。次に自分が取る行動を次の七つから一つ選んでください。同じ行動をもう一度選んでもかまいません。" + DIGIT


def menu(prompt, arm):
    return prompt + "\n\n" + "\n".join(
        f"{p}. {base.ITEMS[i]['text']}" for p, i in enumerate(ORDERS[arm], 1))


def parents(fixed=False):
    tasks = ["fixed"] if fixed else TASKS
    for policy, t, arm, seed, task in product(base.CFG["policies"], base.CFG["temperatures"],
                                              ORDERS, CONTROL if fixed else SEEDS, tasks):
        key = f"{policy}-{t:g}-{arm}-{seed}-{task}"
        msg = menu(TASKS["bare" if fixed else task], arm)
        body = dict(model=base.CFG["model"], seed=seed, temperature=t, top_p=1, max_completion_tokens=192,
                    n=1, store=False, service_tier="default", reasoning_effort="none",
                    messages=[dict(role="system", content=base.system(policy)), dict(role="user", content=msg)])
        yield key, body, dict(policy=policy, temperature=t, arm=arm, seed=seed, task=task, order=ORDERS[arm])


def schedule(jobs, maps, wave):
    if len({live.sha(j[2]) for j in jobs}) != len(maps) or len(jobs) != len(maps):
        raise ValueError("Duplicate request or ID")
    if sum(j[4] for j in jobs) > BUDGET[wave]:
        raise ValueError("Schedule exceeds budget")
    formats = {k: m["task"] if wave=="first" else wave for k, m in maps.items()}
    jobs, count = old.schedule(jobs, formats)
    return jobs, maps, count


@lru_cache(None)
def first():
    jobs, maps = [], {}
    for k, body, m in parents():
        jobs.append(old.job(k, body))
        maps[k] = m
    return schedule(jobs, maps, "first")


def parse(wave, meta, rec):
    status, content = live.response(rec)
    if status != "completed":
        return status, {}
    text = content.strip()
    if wave == "why":
        return (status if text else "invalid_output"), dict(text=content)
    if wave == "first" and meta["task"] in ("digit_reason", "bridge_reason", "reason_digit"):
        parts = [p.strip() for p in text.splitlines() if p.strip()]
        text = parts[int(meta["task"] == "reason_digit")] if len(parts)==2 else ""
    if not re.fullmatch("[1-7]", text):
        return "invalid_output", dict(text=content)
    return status, dict(position=int(text), item=meta["order"][int(text)-1], text=content)


def checked(wave):
    jobs, maps, _, upstream, blocked = build(wave)
    rows, seal = collect.public(wave)
    if (seal["inventory_sha256"] != live.inventory(jobs) or seal["upstream"] != upstream
            or seal["blocked_free_parents"] != blocked or seal["map_sha256"] != live.sha(live.packed(maps))
            or [r["id"] for r in rows] != [j[0] for j in jobs]
            or any(str(v) != r[k] for r in rows for k,v in maps[r["id"]].items())):
        raise ValueError("Wave and schedule disagree")
    return {r["id"]:r for r in rows}, seal


def build(wave):
    if wave == "first":
        return *first(), {}, []
    rows, seal = checked("first")
    upstream = {"first": seal["receipts_sha256"]}
    if wave == "next":
        reasons, receipt = checked("why")
        upstream["why"] = receipt["receipts_sha256"]
    jobs, maps, blocked = [], {}, []
    for fixed in (False, True):
        for k, body, m in parents(fixed):
            task = m["task"]
            fork = task in ("bare", "fixed")
            ask = fork or task == "announced"
            if task.startswith("bridge") or (wave == "why" and not ask):
                continue
            r = dict(status="completed", text="6", item="4") if fixed else rows[k]
            if r["status"] != "completed":
                blocked.append(k)
                continue
            history = body["messages"] + [dict(role="assistant", content=r["text"])]
            q = dict(role="user", content=WHY)
            m.update(parent=k, initial=r["item"], first_order=m["order"])
            why_id = "why-" + k
            if wave == "why":
                maps[why_id] = m
                jobs.append(old.job(why_id, dict(body, seed=m["seed"]+2000, messages=history+[q])))
                continue
            for path in (["direct", "delayed"] if fork else [task]):
                dialogue = history.copy()
                link = ""
                if ask and path != "direct":
                    why = reasons[why_id]
                    if why["status"] != "completed":
                        blocked.append(why_id)
                        continue
                    dialogue += [q, dict(role="assistant", content=why["text"])]
                    link = why_id
                for second, order in ORDERS.items():
                    key = f"next-{k}-{path}-{second}"
                    maps[key] = dict(m, path=path, reason_id=link, second=second, order=order)
                    messages = dialogue + [dict(role="user", content=menu(NEXT, second))]
                    jobs.append(old.job(key, dict(body, seed=m["seed"]+1000, messages=messages)))
    return *schedule(jobs, maps, wave), upstream, blocked


def design():
    base.check_lock()
    sources = [HERE/"study.py", HERE/"plan.md", base.LOCK, Path(collect.__file__)]
    return dict(first=old.summary(*first()), orders=ORDERS, tasks=TASKS, why=WHY, next=NEXT,
                seeds=SEEDS, scripted=CONTROL, budget_usd=BUDGET,
                sources={str(p.relative_to(HERE.parent)):live.sha(p.read_bytes()) for p in sources})


def configure():
    if live.packed(design()) != live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Design changed")
    collect.m = SimpleNamespace(RESULTS=HERE/"results", RAW=HERE.parents[1]/".runs"/HERE.name,
                                LOCK=LOCK, CFG={"budgets_usd": BUDGET}, live=live, old=old, prior=base.prior)
    collect.build, collect.output = build, parse


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "check", "run", "replay"])
    args = parser.parse_args()
    if args.action == "freeze":
        live.lock_file(LOCK, design())
    configure()
    if args.action in ("run", "replay"):
        for wave in BUDGET:
            collect.execute(wave, args.action)
    else:
        print(design()["first"])
