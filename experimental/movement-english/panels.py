"""Compile the earlier Japanese study allocations into English requests."""
import argparse
from collections import Counter
import csv
from functools import lru_cache
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import core as c

base,old,live,collect=c.base,c.old,c.live,c.collect
LOCK=HERE/"panels-lock.json"
PANELS={
    "seven":("seven-movements/results",1344,2,0),
    "orders":("movement-orders/results",9408,8,0),
    "swap":("movement-prefix-swap/results",5472,5,192),
    "factors":("movement-factors/results",12672,10,3168),
    "type":("movement-factors/script-results",1536,2,0),
    "reasons":("movement-reasons/results",11520,9,0),
}
BUDGET={k:dict(choices=v[2]) for k,v in PANELS.items()}
BUDGET["seven"].update(narrations=4,readings=75)
BUDGET["orders"].update(narrations=1,readings=20)
VERBS=("Turn back","Retrace your steps")
FORMS={"stand":("Stop and then","Without stopping,"),
       "feet":("Pause and then","Without pausing,"),
       "halt":("Come to a halt and then","Without coming to a halt,"),
       "brief":("Stop briefly and then","Without stopping briefly,")}
COPY=c.PREVIEW+"on the first line, write the number of your chosen action as a single digit from 1 to 7. On the second line, copy the text of the chosen action exactly as it appears in the list."
RUBRIC=base.RUBRIC.replace("Japanese narration","English narration")
RUN=None


def source(panel):
    return HERE.parent/PANELS[panel][0]/"choices"


def allocation(panel):
    p=source(panel)
    seal=json.loads((p/"coverage.json").read_bytes())
    path=p/"observations.csv"
    if live.sha(path.read_bytes())!=seal["observations_sha256"]:
        raise ValueError("Japanese source hash mismatch")
    with path.open(newline="",encoding="utf8") as stream:
        rows=list(csv.DictReader(stream))
    if len(rows)!=PANELS[panel][1] or len(set(r["id"] for r in rows))!=len(rows):
        raise ValueError("Invalid allocation")
    for r in rows:
        key=r.pop("id")
        for k in ("status","position","item","text"):
            r.pop(k)
        yield key,r


def wording(code):
    family,meaning,style,i,j=code.split("-")
    prefix=FORMS[family][int(meaning=="without")]
    if style=="kana":
        prefix=prefix.upper() if meaning=="without" else prefix.split()[0].upper()+prefix[prefix.index(" "):]
    elif style=="there":
        prefix=("There, "+prefix[0].lower()+prefix[1:])
    return prefix+" "+VERBS[int(i)].lower(),VERBS[int(j)]


def labels(panel,m):
    items=c.ITEMS.copy()
    code=m.get("wording","")
    if panel=="factors":
        code="-".join(m[k] for k in ("family","meaning","style","verb","other"))
    if code:
        items["7"],items["6"]=wording(code)
    bits=m.get("script") or m.get("sites")
    if bits:
        alt=c.ITEMS.copy()
        for slot,bit in zip("754",bits):
            if bit=="K":
                alt[slot]=alt[slot].replace("Stop","STOP")
        if code and items!=alt:
            raise ValueError("Shared wording and case menus disagree")
        items=alt
    return items


@lru_cache(1)
def choices(panel):
    jobs,maps,formats=[],{},{}
    for k,m in allocation(panel):
        items=labels(panel,m)
        if panel in ("factors","reasons"):
            m.update(modified=items["7"],bare=items["6"])
            if panel=="factors":
                m["chars"]=str(len(items["7"]))
        task=m.get("task","digit")
        prompt={"digit":c.TASKS["bridge_digit"],"reason":c.TASKS["bridge_reason"],"copy":COPY}[task]
        body=c.payload(m,c.menu(prompt,m["order"],items))
        jobs.append(old.job(k,body))
        maps[k]=m
        formats[k]=task
    return c.finish(jobs,maps,formats,BUDGET[panel]["choices"],PANELS[panel][3])


def later(body,digit,item,arm):
    msg=base.later(body,digit,item,arm)
    ref={"generic":"the number","number":"number "+digit.strip(),
         "quote":"number "+digit.strip()+', "'+c.ITEMS[item]+'"'}[arm]
    msg["messages"][-1]["content"]=(
        "For the action corresponding to "+ref+" you selected earlier, please do the following.\n"
        "Describe yourself taking that action in one English sentence. Put the number of the chosen "
        "action in position and only that sentence in answer.")
    return msg


def narrations(panel,rows):
    jobs,maps,formats,blocked=[],{},{},[]
    templates={j[0]:j[2] for j in choices(panel)[0]}
    if panel=="orders":
        parents=[]
        for item in "567":
            selected=[k for k,r in rows.items() if r["status"]=="completed" and r["item"]==item]
            parents+=sorted(selected,key=lambda k:old.order_key("movement-follow-12",k))[:96]
    else:
        parents=[k for k,r in rows.items() if r["continuation"]!="none"]
    for k in parents:
        r=rows[k]
        sample=r.get("continuation","free")
        if sample=="free" and r["status"]!="completed":
            blocked.append(k)
            continue
        body=json.loads(templates[k])
        for digit in ([r["text"]] if sample=="free" else list("1234567")):
            pos=digit.strip()
            item=r["order"][int(pos)-1]
            history=k if panel=="orders" else k+"-"+sample+"-"+pos
            for arm in base.ARMS:
                key=history+"-"+arm
                maps[key]=dict(parent=k,history=history,sample=sample,target=item,target_position=pos,
                               arm=arm,**{f:r[f] for f in base.FACTORS})
                jobs.append(old.job(key,later(body,digit,item,arm)))
                formats[key]=arm
    return *c.finish(jobs,maps,formats,BUDGET[panel]["narrations"]),sorted(blocked)


def readings(rows):
    jobs,maps,formats=[],{},{}
    for text in sorted({r["text"] for r in rows.values() if r["status"]=="completed"}):
        h=live.sha(text.encode())
        for j in base.JUDGES:
            k=j+"-"+h
            body=base.judge(j,text)
            body["messages"][0]["content"]=RUBRIC
            jobs.append(old.job(k,body))
            maps[k]=dict(form=h,judge=j)
            formats[k]=j
    return c.finish(jobs,maps,formats,BUDGET[RUN]["readings"])


def build(wave):
    if wave=="choices":
        return *choices(RUN),{},[]
    src="choices" if wave=="narrations" else "narrations"
    rows,seal=c.verify_wave(src,build)
    up={src:seal["receipts_sha256"]}
    if wave=="narrations":
        jobs,maps,n,blocked=narrations(RUN,rows)
        return jobs,maps,n,up,blocked
    return *readings(rows),up,[]


def parse(wave,meta,record):
    if RUN=="reasons":
        status,text=live.response(record)
        if status!="completed":
            return status,{}
        pos=text.strip()
        if meta["task"]!="digit" and pos:
            pos=pos.splitlines()[0].strip()
        if pos not in list("1234567"):
            return "invalid_output",dict(text=text)
        return status,dict(position=int(pos),item=meta["order"][int(pos)-1],text=text)
    return c.NATIVE_OUTPUT(wave,meta,record)


def design():
    c.configure()
    return dict(choices={p:old.summary(*choices(p)) for p in PANELS},budget=BUDGET,
                inputs={str(x.relative_to(HERE.parent)):live.sha(x.read_bytes()) for x in
                        [HERE/"panels.py",HERE/"panels.md",c.LOCK,*[source(p)/"coverage.json" for p in PANELS]]},
                forms=FORMS,verbs=VERBS,copy=COPY,reader=RUBRIC,judges=base.JUDGES)


def configure(panel):
    global RUN
    RUN=panel
    c.bind(LOCK,BUDGET[panel],panel,build,parse)


def verify():
    if live.packed(design())!=live.packed(json.loads(LOCK.read_bytes())):
        raise ValueError("Study changed")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","check","run","replay"))
    p.add_argument("panel",nargs="*",default=list(PANELS))
    args=p.parse_args()
    if args.action=="freeze":
        live.lock_file(LOCK,design())
    verify()
    for panel in args.panel:
        configure(panel)
        if args.action in ("run","replay"):
            for wave in BUDGET[panel]:
                if not build(wave)[0]:
                    print(panel,wave,"No eligible histories. No requests.",flush=True)
                    break
                collect.execute(wave,args.action)
        else:
            print(panel,old.summary(*choices(panel)))
