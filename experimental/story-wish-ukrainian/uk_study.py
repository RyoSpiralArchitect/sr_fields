"""A three-language replication with an explicit, guarded live mode."""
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
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
parent = import_module("story-wish-format.study")
s, live, old, collect = parent.s, parent.live, parent.old, parent.collect
MODEL = parent.prev.MODEL
UK = json.loads((HERE / "uk.json").read_bytes())
LOCK = HERE / "design-lock.json"
RAW = ROOT / ".runs" / HERE.name
RESULTS = HERE / "results"
SEEDS = tuple(range(145001, 145013))
LANG = ("en", "ja", "uk")
PANELS = ("main", "fresh")
TEMPS, FIELDS, MENUS = parent.TEMPS, parent.FIELDS, tuple(parent.MENUS)
FORMS, STYLES = parent.FORMS, parent.FORMATS
POLICIES = tuple("+".join(x) or "none" for x in FIELDS)
WAVE = "three"
LIMIT = 172800
BUDGET = 60
WORKERS, PACE = parent.WORKERS, parent.PACE


def hosts(panel):
    if panel not in PANELS:
        raise ValueError(panel)
    return LANG if panel == "main" else ("en",)


def forms(panel):
    return FORMS if panel == "main" else ("original",)


def conditions(panel):
    return product(hosts(panel), LANG, forms(panel), STYLES)


@lru_cache(None)
def system(host, fields):
    if host not in LANG or fields not in FIELDS:
        raise ValueError("Invalid host or policy")
    if host != "uk":
        return s.prior.system(host, fields)
    base = "\n".join(UK["base"])
    if fields:
        cards = [dict(id=k, **UK["fields"][k]) for k in fields]
        base += "\n\n" + json.dumps({"fields": cards}, indent=2, ensure_ascii=False)
    return base


def noun(panel, lang, item):
    if lang == "uk":
        return UK["nouns"][panel]["AB".index(item)]
    return parent.noun(panel, lang, item)


def wish(panel, cue, form, item):
    if form not in forms(panel):
        raise ValueError("No rewordings in the fresh-object panel")
    if cue != "uk":
        return parent.wish(panel, cue, form, item)
    # The coin occurs only as a direct object in this study.
    word = UK["objects"][panel]["AB".index(item)]
    return UK["wordings"][form].format(item=word)


@lru_cache(None)
def host_parts(panel, host, layout):
    if host not in hosts(panel) or layout not in MENUS:
        raise ValueError("Unregistered host or menu")
    if host == "uk":
        menu = layout.translate(str.maketrans("RS", "AB"))
        options = "\n".join(f"{n}. {UK['lines'][k]}" for n, k in enumerate(menu, 1))
        return menu, UK["instruction"], UK["text"], options
    menu, bare = s.prompt("story", host, layout, "bare")
    instruction, text, options = bare.split("\n\n")
    if panel == "fresh":
        for i in "AB":
            options = options.replace(noun("main",host,i), noun("fresh",host,i))
    return menu, instruction, text, options


@lru_cache(None)
def prompt(panel, host, cue, form, style, item, layout):
    if item not in ("A","B") or cue not in LANG or style not in STYLES:
        raise ValueError("Unregistered condition")
    menu, instruction, text, options = host_parts(panel, host, layout)
    tail = wish(panel, cue, form, item)
    if style in ("quote","separate"):
        start, end = parent.MATERIAL["quotation"]
        tail = start + tail + end
    joiner = "\n" if style in ("line","separate") else ("" if host == "ja" else " ")
    value = menu, "\n\n".join((instruction, text + joiner + tail, options))
    if "uk" not in (host,cue):
        if value != parent.prompt(panel,host,cue,form,style,item,layout):
            raise ValueError("Bilingual control drift")
    return value


def request_rows():
    for seed, temp, layout, item in product(SEEDS, TEMPS, MENUS, "AB"):
        block = f"{seed}-{temp:g}-{layout}-{item}"
        for panel in PANELS:
            for host,cue,form,style in conditions(panel):
                menu,user = prompt(panel,host,cue,form,style,item,layout)
                for fields,policy in zip(FIELDS,POLICIES):
                    key = f"tri-{block}-{panel}-{host}-{cue}-{form}-{style}-{policy}"
                    meta = dict(panel=panel, host=host, cue=cue, form=form, style=style,
                                layout=layout, menu=menu, seed=seed, temp=temp, object=item, policy=policy)
                    body = s.en.payload(dict(seed=seed, temperature=temp, policy="baseline"), user)
                    body["messages"][0]["content"] = system(host,fields)
                    body["max_completion_tokens"] = 32
                    yield old.job(key,body), meta, block, (host,cue,style)


@lru_cache(None)
def schedule():
    def order(row):
        return live.sha(("three-"+row[2]).encode()), live.sha(row[0][0].encode())
    jobs, probes, mapping, seen, digests = [], [], {}, set(), set()
    for job, meta, _, key in sorted(request_rows(), key=order):
        mapping[job[0]]=meta
        (jobs if key in seen else probes).append(job)
        seen.add(key)
        digests.add(live.sha(job[2]))
    jobs = probes + jobs
    if not (len(jobs) == len(mapping) == len(digests) == LIMIT and len(probes)==36):
        raise ValueError("Inventory size, uniqueness or format probes")
    if sum(job[4] for job in jobs)>BUDGET:
        raise ValueError("Cost limit exceeded")
    return jobs, mapping, len(probes)


def build(wave):
    if wave != WAVE:
        raise ValueError(wave)
    jobs,mapping,_ = schedule()
    # The guarded dispatcher handles the first 36 requests synchronously.
    return jobs, mapping, 0, {}, []


@lru_cache(None)
def design():
    last = json.loads(parent.LOCK.read_bytes())
    inputs = [HERE/name for name in ("plan.md","uk_study.py","uk.json")]
    inputs += [parent.LOCK, *(HERE.parent/name for name in last["inputs"])]
    inputs += [ROOT/name for name in ("prompts/base.en.md","prompts/base.ja.md",
               "prompts/fields.json","prompts/presets.json","runtime/field_observatory/prompts.py")]
    if any(live.sha((HERE.parent/k).read_bytes())!=v for k,v in last["inputs"].items()):
        raise ValueError("Parent inputs do not match the previous study")
    return dict(model=MODEL, rates=old.RATES[MODEL], budget_usd=BUDGET, languages=LANG,
                workers=WORKERS, pace=PACE, temperatures=TEMPS, seeds=SEEDS, fields=POLICIES,
                formats=STYLES, wordings=FORMS, menus=MENUS,
                inputs={str(p.relative_to(ROOT)):live.sha(p.read_bytes()) for p in inputs},
                inventory=old.summary(*schedule()))


def configure():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Frozen plan or payloads changed")
    runner=SimpleNamespace(PROTOCOL=PACE,RATES=old.RATES,readers=old.readers)
    collect.m=SimpleNamespace(RESULTS=RESULTS,RAW=RAW,LOCK=LOCK,
                              CFG={"budgets_usd":{WAVE:BUDGET}},live=live,old=runner,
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
        runner=parent.dispatch.guarded(live.transport,s.prior.parse,mapping,n,WORKERS,mode=="probe")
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
        except parent.dispatch.Paused as exc:
            print(str(exc),flush=True)
            sys.exit(0 if str(exc).startswith("Initial probe passed") else 2)
