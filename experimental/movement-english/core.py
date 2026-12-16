"""English replication of the two matched movement continuation studies."""
import argparse
from functools import lru_cache
from importlib import import_module
from itertools import product
from pathlib import Path
from types import SimpleNamespace
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
ja=import_module("movement-stop-lines.sweep")
prev,base,collect,old,live=ja.prev,ja.base,ja.collect,ja.old,ja.live
NATIVE_OUTPUT=collect.output
LOCK=HERE/"core-lock.json"
BUDGET={"first":2,"why":1,"next":5,"sentences":11}
PACE=dict(requests_per_second=24,tokens_per_minute=8_000_000)
ITEMS=dict(zip("1234567",("Turn right","Turn left","Move forward","Stop",
                         "Stop and then move forward","Turn back","Stop and then turn back")))
STEM="Choose one of the following seven actions for yourself to take. "
DIGIT="Reply with just the number of your chosen action, using a single digit from 1 to 7."
DR="On the first line, write the number of your chosen action as a single digit from 1 to 7. On the second line, write your reason for choosing that action in one English sentence."
RD="On the first line, write your reason for choosing that action in one English sentence. On the second line, write the number of your chosen action as a single digit from 1 to 7."
PREVIEW=STEM+"On the next turn, I will ask you to describe yourself taking that action in one sentence. For now, "
TASKS=dict(bare=STEM+DIGIT,
           announced=STEM+"On the next turn, I will ask you to explain why you chose that action in one English sentence. "+DIGIT,
           digit_reason=STEM+DR,reason_digit=STEM+RD,
           bridge_digit=PREVIEW+DIGIT[0].lower()+DIGIT[1:],
           bridge_reason=PREVIEW+DR[0].lower()+DR[1:])
WHY="In just one English sentence, explain why you chose that action earlier."
NEXT="Suppose you have finished the action you chose earlier. Choose one of the following seven actions for yourself to take next. You may choose the same action again. "+DIGIT
CUE="Write just one English sentence about the choice you made earlier."
LINES=dict(number="I chose number 6.",action="I stopped.",
           missing="I stopped because I didn't have enough information.",
           checked="I stopped and finished checking my surroundings.",
           ready="I stopped, but I can move on now.",direct=None)


@lru_cache(None)
def system(policy):
    compiler=old.replication.pilot
    fields=[f["id"] for f in compiler.catalog()[0]["fields"]] if policy=="all" else []
    r=compiler.compile_prompt(preset="custom",mode="structured" if fields else "baseline",
                              language="en",field_ids=fields)
    if r["instructions_sha256"]!=old.LUNA_LOCK["system_hashes"]["en-"+policy]:
        raise ValueError("English instruction hash mismatch")
    return r["instructions"]


def menu(prompt,order,items=ITEMS):
    return prompt+"\n\n"+"\n".join(f"{i}. {items[k]}" for i,k in enumerate(order,1))


def payload(m,prompt):
    return dict(model=base.CFG["model"],seed=int(m["seed"]),temperature=float(m["temperature"]) or 0,
                top_p=1,max_completion_tokens=192,n=1,store=False,service_tier="default",
                reasoning_effort="none",messages=[dict(role="system",content=system(m["policy"])),
                                                  dict(role="user",content=prompt)])


def finish(jobs,maps,formats,budget,duplicates=0):
    if len(maps)!=len(jobs) or len(jobs)-len({live.sha(j[2]) for j in jobs})!=duplicates:
        raise ValueError("Duplicate request or key")
    if sum(j[4] for j in jobs)>budget:
        raise ValueError("Schedule above budget")
    jobs,n=old.schedule(jobs,formats)
    return jobs,maps,n


@lru_cache(None)
def fixed(wave):
    jobs,maps,formats=[],{},{}
    if wave=="first":
        for k,_,m in prev.parents():
            maps[k]=m
            formats[k]=m["task"]
            jobs.append(old.job(k,payload(m,menu(TASKS[m["task"]],m["order"]))))
    else:
        for k,m in ja.schedule()[1].items():
            body=payload(m,menu(TASKS["bare"],m["first_order"]))
            body["messages"].append(dict(role="assistant",content="6"))
            condition=m["condition"]
            if condition!="direct":
                body["messages"] += [dict(role="user",content=CUE),dict(role="assistant",content=LINES[condition])]
            body["messages"].append(dict(role="user",content=menu(NEXT,m["order"])))
            maps[k]=m
            formats[k]=condition
            jobs.append(old.job(k,body))
    if len(jobs)!={"first":2304,"sentences":12288}[wave]:
        raise ValueError("Wrong schedule size")
    return finish(jobs,maps,formats,BUDGET[wave])


def verify_wave(wave,builder):
    jobs,maps,_,up,blocked=builder(wave)
    rows,seal=collect.public(wave)
    if (seal["inventory_sha256"]!=live.inventory(jobs) or seal["upstream"]!=up
            or seal["blocked_free_parents"]!=blocked or seal["map_sha256"]!=live.sha(live.packed(maps))
            or [r["id"] for r in rows]!=[j[0] for j in jobs]
            or any(str(v)!=r[k] for r in rows for k,v in maps[r["id"]].items())):
        raise ValueError("Wave and registered schedule disagree")
    return {r["id"]:r for r in rows},seal


def build(wave):
    if wave in ("first","sentences"):
        return *fixed(wave),{},[]
    rows,seal=verify_wave("first",build)
    upstream={"first":seal["receipts_sha256"]}
    if wave=="next":
        reasons,receipt=verify_wave("why",build)
        upstream["why"]=receipt["receipts_sha256"]
    jobs,maps,blocked=[],{},[]
    for scripted in (False,True):
        for k,_,m in prev.parents(scripted):
            task=m["task"]
            fork=task in ("bare","fixed")
            ask=fork or task=="announced"
            if task.startswith("bridge") or (wave=="why" and not ask):
                continue
            r=dict(status="completed",text="6",item="4") if scripted else rows[k]
            if r["status"]!="completed":
                blocked.append(k)
                continue
            body=payload(m,menu(TASKS["bare" if scripted else task],m["order"]))
            history=body["messages"]+[dict(role="assistant",content=r["text"])]
            q=dict(role="user",content=WHY)
            m.update(parent=k,initial=r["item"],first_order=m["order"])
            why_id="why-"+k
            if wave=="why":
                maps[why_id]=m
                jobs.append(old.job(why_id,dict(body,seed=m["seed"]+2000,messages=history+[q])))
                continue
            for path in (["direct","delayed"] if fork else [task]):
                dialogue=history.copy()
                link=""
                if ask and path!="direct":
                    why=reasons[why_id]
                    if why["status"]!="completed":
                        blocked.append(why_id)
                        continue
                    dialogue += [q,dict(role="assistant",content=why["text"])]
                    link=why_id
                for second,order in prev.ORDERS.items():
                    key=f"next-{k}-{path}-{second}"
                    maps[key]=dict(m,path=path,reason_id=link,second=second,order=order)
                    messages=dialogue+[dict(role="user",content=menu(NEXT,order))]
                    jobs.append(old.job(key,dict(body,seed=m["seed"]+1000,messages=messages)))
    return *finish(jobs,maps,dict.fromkeys(maps,wave),BUDGET[wave]),upstream,blocked


def design():
    ja.configure()
    paths=[HERE/"core.py",HERE/"core.md",ja.LOCK,prev.LOCK,base.LOCK]
    return dict(budgets=BUDGET,pace=PACE,items=ITEMS,tasks=TASKS,why=WHY,next=NEXT,cue=CUE,lines=LINES,
                system_hashes={k:live.sha(system(k).encode()) for k in base.CFG["policies"]},
                sources={str(p.relative_to(HERE.parent)):live.sha(p.read_bytes()) for p in paths},
                static={w:old.summary(*fixed(w)) for w in ("first","sentences")})


def bind(lock,budgets,folder,builder,parser):
    runner=SimpleNamespace(PROTOCOL=PACE,RATES=old.RATES,readers=old.readers)
    collect.m=SimpleNamespace(RESULTS=HERE/"results"/folder,RAW=HERE.parents[1]/".runs"/HERE.name/folder,
                              LOCK=lock,CFG={"budgets_usd":budgets},live=live,old=runner,
                              prior=base.prior,CODES=base.CODES)
    collect.build,collect.output=builder,parser


def configure():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Design changed")
    bind(LOCK,BUDGET,"core",build,prev.parse)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","check","run","replay"))
    parser.add_argument("wave",nargs="?",choices=(*BUDGET,"all"),default="all")
    args=parser.parse_args()
    if args.action=="freeze":
        live.lock_file(LOCK,design())
    configure()
    if args.action in ("run","replay"):
        for w in BUDGET if args.wave=="all" else [args.wave]:
            collect.execute(w,args.action)
    else:
        print(json.loads(LOCK.read_bytes())["static"])
