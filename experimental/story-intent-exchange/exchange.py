"""Frozen bilingual story exchange and exact replay as a separate live retake."""
import argparse
from functools import lru_cache
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
s = import_module("ground-body-six.study")
live, collect, old = s.live, s.collect, s.old
RAW = HERE.parents[1] / ".runs" / HERE.name
RESULTS = HERE / "results"
LOCK = HERE / "design-lock.json"
CUES = json.loads((HERE / "cues.json").read_text())
FRAMES = tuple(CUES["ja"])
SEEDS = tuple(range(143001, 143013))
ARMS = tuple("+".join(t) or "none" for t in s.FOCUS)
WAVES = dict(exchange=23040, focal=17280, partners=40320)
PACE = dict(requests_per_second=48, tokens_per_minute=8_000_000)
WORKERS = 96
BUDGET = dict(exchange=7, focal=5, partners=13)
MODEL = s.prior.ref.base.CFG["model"]


@lru_cache(None)
def prompt(host, cue, layout, item, frame):
    menu, bare = s.prompt("story", host, layout, "bare")
    instruction, text, options = bare.split("\n\n")
    noun = s.SCENES["story"][cue]["items"]["AB".index(item)]
    sentence = CUES[cue][frame].format(item=noun)
    text += (" " if host == "en" else "") + sentence
    return menu, "\n\n".join((instruction, text, options))


def requests(wave):
    if wave == "exchange":
        for seed, temp, layout, item in product(SEEDS, s.TEMPS, s.MENUS, "AB"):
            block = f"{seed}-{temp:g}-{layout}-{item}"
            for host, cue, frame, arm in product(s.LANG, s.LANG, FRAMES, s.FOCUS):
                policy = "+".join(arm) or "none"
                key = f"x-{block}-{host}-{cue}-{frame}-{policy}"
                menu, user = prompt(host, cue, layout, item, frame)
                body = s.en.payload(dict(seed=seed, temperature=temp, policy="baseline"), user)
                body["messages"][0]["content"] = s.prior.system(host, arm)
                body["max_completion_tokens"] = 32
                meta = dict(lang=host, cue=cue, layout=layout, menu=menu, seed=seed, temp=temp,
                            item_cued=item, frame=frame, policy=policy)
                yield old.job(key, body), meta, block, (host, cue, len(arm))
    else:
        for panel in s.PANELS:
            jobs, maps, _ = s.schedule(panel)
            for k, *params in jobs:
                m = maps[k]
                if (m["policy"] in ARMS) != (wave == "focal"):
                    continue
                # Both languages share a block. All four variants stay together in focal.
                block = "{scene}-{seed}-{temp}-{layout}".format(**m)
                yield ("r-"+k, *params), m, block, (m["lang"], m["variant"], m["policy"].count("+") if wave=="partners" else m["policy"])


@lru_cache(None)
def schedule(wave):
    if wave not in WAVES:
        raise ValueError(wave)
    rows = sorted(requests(wave), key=lambda r: (live.sha(("block-"+r[2]).encode()), live.sha(r[0][0].encode())))
    jobs, maps, seen, first, other = [], {}, set(), [], []
    for job, meta, _, fmt in rows:
        maps[job[0]] = meta
        (other if fmt in seen else first).append(job)
        seen.add(fmt)
    jobs = first + other
    if len(jobs) != WAVES[wave] or len(maps) != len(jobs) or sum(j[4] for j in jobs)>BUDGET[wave]:
        raise ValueError((wave, len(jobs), len(maps), sum(j[4] for j in jobs)))
    return jobs, maps, len(first)


def build(wave):
    # The guard handles probe validation so a failed probe is never retried.
    jobs, maps, _ = schedule(wave)
    return jobs, maps, 0, {}, []


def design():
    s.configure()
    summaries = {w: old.summary(*schedule(w)) for w in WAVES}
    if sum(r["maximum_rate_card_usd"] for r in summaries.values()) >= 25:
        raise ValueError("Exceeded global cap")
    if len({live.sha(j[2]) for w in WAVES for j in schedule(w)[0]}) != sum(WAVES.values()):
        raise ValueError("Duplicate payload")
    sources = [Path(__file__).resolve(), HERE/"plan.md", HERE/"cues.json", s.LOCK,
               s.HERE/"interim"/"coverage.json", s.HERE/"analyze.py"]
    return dict(model=MODEL, panels=summaries, rates=old.RATES[MODEL], seeds=SEEDS,
                temperatures=s.TEMPS, fields=ARMS, workers=WORKERS, pace=PACE, budgets=BUDGET,
                inputs={str(p.relative_to(HERE.parent)):live.sha(p.read_bytes()) for p in sources})


def configure():
    if live.packed(design()) != live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Design drift")
    runner = SimpleNamespace(PROTOCOL=PACE, RATES=old.RATES, readers=old.readers)
    collect.m = SimpleNamespace(RESULTS=RESULTS, RAW=RAW, LOCK=LOCK,
                                CFG={"budgets_usd":BUDGET}, live=live, old=runner,
                                prior=s.prior.ref.base.prior)
    collect.build, collect.output = build, s.prior.parse


def verified(wave):
    rows, seal = s.en.verify_wave(wave, build)
    for r in rows.values():
        d = r["text"].strip()
        if r["status"] == "completed":
            if d not in ("1","2","3") or d!=r["position"] or r["item"]!=r["menu"][int(d)-1]:
                raise ValueError("Decode mismatch")
        elif r["item"] or r["position"] or d:
            raise ValueError("Choice without valid answer")
    return rows, seal


class Paused(Exception):
    pass


def guard(transport, maps, nprobes, probe_only=False):
    """One synchronous check before parallel dispatch. Stop on 429 and drain."""
    stopped = Event()
    original = transport.run_jobs

    class Checked(transport.Transport):
        def send(self, body):
            result = super().send(body)
            if result[0] in (400,401,403,404,422,429):
                stopped.set()
            return result

    def pending(todo):
        for job in todo:
            if stopped.is_set():
                break
            yield job

    def run(db, jobs, budget, pace, rates, label, workers, **kw):
        previous = {r[0] for r in db.execute("SELECT id FROM attempt")}
        if previous != {j[0] for j in jobs[:len(previous)]}:
            raise ValueError("Journal is not an inventory prefix")
        todo = jobs[len(previous):]
        if not todo:
            return
        checks = min(len(todo), 1 if probe_only else max(1,nprobes-len(previous)))
        with patch.object(transport,"Transport",Checked):
            for job in todo[:checks]:
                original(db,[job],budget,pace,rates,label,1,**kw)
                k, model = job[:2]
                http,error,body = db.execute("SELECT http,error,body FROM attempt WHERE id=?",(k,)).fetchone()
                status = s.prior.parse(label,maps[k],dict(http=http,error=error,body=body,model=model))[0]
                if status != "completed":
                    if http==429 and body and b'credit_balance_exhausted' in body:
                        status = "credit_balance_exhausted"
                    raise Paused("Probe retained. Stopped on "+status)
            if probe_only:
                raise Paused("Probe completed. No other request sent.")
            if len(todo)>checks:
                original(db,pending(todo[checks:]),budget,pace,rates,label,WORKERS,**kw)
            if stopped.is_set():
                raise Paused("Provider limit or rejection. Stopped after draining in-flight work.")
    return run


def execute(wave, action):
    if action=="replay":
        collect.execute(wave,"replay")
    else:
        _, maps, n = schedule(wave)
        with patch.object(live.transport,"run_jobs",guard(live.transport,maps,n,action=="probe")):
            collect.execute(wave,"run")
    verified(wave)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze","check","probe","run","replay"))
    parser.add_argument("panel", nargs="?", choices=(*WAVES,"all"))
    args = parser.parse_args()
    if args.action=="freeze":
        live.lock_file(LOCK,design())
    configure()
    if args.action in ("probe","run") and (not args.panel or (args.action=="probe" and args.panel=="all")):
        parser.error("Choose a panel")
    for w in WAVES if args.panel in (None,"all") else [args.panel]:
        if args.action in ("freeze","check"):
            x = old.summary(*schedule(w))
            print(w, x["requests"], x["maximum_rate_card_usd"], len(x["first_check"]))
        else:
            try:
                execute(w, args.action)
            except Paused as exc:
                print(str(exc), flush=True)
                sys.exit(0 if str(exc).startswith("Probe completed.") else 2)
