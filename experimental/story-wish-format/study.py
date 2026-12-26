"""Offline inventory, explicit probe / live run, and receipt replay for the ending wish."""
import argparse
from functools import lru_cache
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import dispatch

prev = import_module("story-intent-exchange.exchange")
s, live, old, collect = prev.s, prev.live, prev.old, prev.collect
LOCK = HERE / "design-lock.json"
RAW = HERE.parents[1] / ".runs" / HERE.name
RESULTS = HERE / "results"
MATERIAL = json.loads((HERE / "stimuli.json").read_bytes())
FORMS = tuple(MATERIAL["wordings"])
FORMATS = ("inline", "quote", "line", "separate")
SEEDS = tuple(range(144001, 144013))
PANELS = ("main", "fresh")
TEMPS, LANG, MENUS, FIELDS = s.TEMPS, s.LANG, s.MENUS, s.FOCUS
WAVE = "wish"
BUDGET = {WAVE: 25}
WORKERS = 96
PACE = dict(requests_per_second=48, tokens_per_minute=8_000_000)


def conditions(panel):
    if panel not in PANELS:
        raise ValueError(panel)
    return product(LANG if panel=="main" else ("en",), LANG,
                   FORMS if panel=="main" else ("original",), FORMATS)


def noun(panel, lang, item):
    words = s.SCENES["story"][lang]["items"] if panel=="main" else MATERIAL["fresh"][lang]
    return words["AB".index(item)]


def wish(panel, cue, form, item):
    return MATERIAL["wordings"][form][cue].format(item=noun(panel, cue, item))


@lru_cache(None)
def prompt(panel, host, cue, form, style, item, layout):
    if (host,cue,form,style) not in conditions(panel):
        raise ValueError("Unregistered prompt")
    menu, bare = s.prompt("story", host, layout, "bare")
    instruction, text, options = bare.split("\n\n")
    if panel=="fresh":
        for i in "AB":
            options = options.replace(noun("main",host,i),noun("fresh",host,i))
    sentence = wish(panel, cue, form, item)
    if style in ("quote","separate"):
        start, end = MATERIAL["quotation"]
        sentence = start+sentence+end
    sep = "\n" if style in ("line","separate") else (" " if host=="en" else "")
    return menu, "\n\n".join((instruction, text+sep+sentence, options))


def request_rows():
    for seed, temp, layout, item in product(SEEDS, TEMPS, MENUS, "AB"):
        block = f"{seed}-{temp:g}-{layout}-{item}"
        for panel in PANELS:
            for host,cue,form,style in conditions(panel):
                menu,user = prompt(panel,host,cue,form,style,item,layout)
                for fields in FIELDS:
                    policy = "+".join(fields) or "none"
                    k = f"w-{block}-{panel}-{host}-{cue}-{form}-{style}-{policy}"
                    meta = dict(panel=panel, host=host, cue=cue, form=form, style=style,
                                layout=layout, menu=menu, seed=seed, temp=temp, object=item, policy=policy)
                    body = s.en.payload(dict(seed=seed, temperature=temp, policy="baseline"), user)
                    body["messages"][0]["content"] = s.prior.system(host,fields)
                    body["max_completion_tokens"] = 32
                    yield old.job(k,body), meta, block, (host,cue,style)


@lru_cache(None)
def schedule():
    def order(row):
        return live.sha(("wish-"+row[2]).encode()), live.sha(row[0][0].encode())
    jobs, probes, mapping, seen, digests = [], [], {}, set(), set()
    for job, meta, _, key in sorted(request_rows(), key=order):
        mapping[job[0]]=meta
        (jobs if key in seen else probes).append(job)
        seen.add(key)
        digests.add(live.sha(job[2]))
    jobs=probes+jobs
    if len(jobs)!=80640 or len(mapping)!=len(jobs) or len(digests)!=len(jobs) or len(probes)!=16:
        raise ValueError("Inventory size, uniqueness or format probes")
    if sum(job[4] for job in jobs)>BUDGET[WAVE]:
        raise ValueError("Cost limit exceeded")
    return jobs, mapping, len(probes)


def build(wave):
    if wave!=WAVE:
        raise ValueError(wave)
    jobs,mapping,_=schedule()
    # The guarded runner owns all probes, including their journal checks.
    return jobs,mapping,0,{},[]


def design():
    inputs=[HERE/p for p in ("plan.md","study.py","dispatch.py","stimuli.json")]
    inputs.extend([prev.LOCK,s.LOCK,s.HERE/"prompts.json",s.prior.HERE/"prompts.json"])
    inputs.extend(Path(mod.__file__) for mod in (prev,s,s.prior,s.en,old,collect,live,live.transport))
    return dict(model=prev.MODEL,rates=old.RATES[prev.MODEL],budget_usd=BUDGET[WAVE],
                workers=WORKERS,pace=PACE,temperatures=TEMPS,seeds=SEEDS,fields=prev.ARMS,
                formats=FORMATS,wordings=FORMS,menus=MENUS,
                inputs={str(p.relative_to(HERE.parent)):live.sha(p.read_bytes()) for p in inputs},
                inventory=old.summary(*schedule()))


def configure():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Frozen plan or payloads changed")
    runner=SimpleNamespace(PROTOCOL=PACE,RATES=old.RATES,readers=old.readers)
    collect.m=SimpleNamespace(RESULTS=RESULTS,RAW=RAW,LOCK=LOCK,
                              CFG={"budgets_usd":BUDGET},live=live,old=runner,
                              prior=s.prior.ref.base.prior)
    collect.build,collect.output=build,s.prior.parse


def verified():
    rows,seal=s.en.verify_wave(WAVE,build)
    for r in rows.values():
        digit=r["text"].strip()
        if r["status"]=="completed":
            if digit not in ("1","2","3") or digit!=r["position"] or r["item"]!=r["menu"][int(digit)-1]:
                raise ValueError("Invalid choice")
        elif r["item"] or r["position"] or digit:
            raise ValueError("Unusable choice retained as valid")
    return rows,seal


def execute(mode):
    if mode=="replay":
        collect.execute(WAVE,mode)
    elif mode in ("probe","run"):
        _,mapping,n=schedule()
        runner=dispatch.guarded(live.transport,s.prior.parse,mapping,n,WORKERS,mode=="probe")
        with patch.object(live.transport,"run_jobs",runner):
            collect.execute(WAVE,"run")
    else:
        raise ValueError("Explicit action required")
    verified()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("freeze","check","probe","run","replay","verify"))
    args=parser.parse_args()
    if args.mode=="freeze":
        live.lock_file(LOCK,design())
    configure()
    if args.mode in ("freeze","check"):
        print(json.dumps(design()["inventory"]))
    elif args.mode=="verify":
        print(verified()[1]["request_status"])
    else:
        try:
            execute(args.mode)
        except dispatch.Paused as exc:
            print(str(exc),flush=True)
            sys.exit(0 if str(exc).startswith("Initial probe passed") else 2)
