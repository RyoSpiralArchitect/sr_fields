"""Separate changes across collections from changes in matching requirements."""
import argparse
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_grid as g
import wish_tables as tables

OLD=g.HERE.parent/"story-wish-format"
OLD_LEDGER="8abb61d4c5ba89d3edd2e00bedce79fa009cc4ea43897b6a3e249ac8f0b901b2"
LANG=("en","ja")
BILINGUAL=set(product(LANG,LANG,g.FORMS,g.STYLES))


def previous():
    folder=OLD/"results"/"wish"
    path=folder/"observations.csv"
    seal=json.loads((folder/"coverage.json").read_bytes())
    old_lock=OLD/"design-lock.json"
    old=json.loads(old_lock.read_bytes())
    new=json.loads(g.study.LOCK.read_bytes())
    same=("fields","formats","menus","model","temperatures","wordings")
    if (sha256(path.read_bytes()).hexdigest()!=OLD_LEDGER or seal["observations_sha256"]!=OLD_LEDGER or
            sha256(old_lock.read_bytes()).hexdigest()!=new["inputs"]["experimental/story-wish-format/design-lock.json"]
            or any(old[k]!=new[k] for k in same) or set(old["seeds"]) & set(new["seeds"])):
        raise ValueError("Historical control mismatch")
    keys=product(old["seeds"],old["temperatures"],"AB",g.MENUS,g.ARMS.values())
    panels={g.Slot(*k):{} for k in keys}
    with path.open(newline="") as src:
        for r in csv.DictReader(src):
            if r["panel"]!="main":
                continue
            k=g.Slot(int(r["seed"]),float(r["temp"]),r["object"],r["menu"],g.ARMS[r["policy"]])
            a=r["host"],r["cue"],r["form"],r["style"]
            if a in panels[k]:
                raise ValueError("Repeated old response")
            panels[k][a]=g.role(r)
    if len(panels)!=1440 or any(set(x)!=BILINGUAL for x in panels.values()):
        raise ValueError("Incomplete historical inventory")
    return panels


def both(panel):
    return [u for u in panel.values() if all(u[k] for k in BILINGUAL)]


def compare(prior,current):
    groups={"old48":both(prior),"new48":both(current),"new108":list(g.complete(current).values())}
    def diff(a,b):
        return a-b if a is not None and b is not None else None
    for (h,c),f,s in product((LANG,LANG[::-1]),g.FORMS,g.STYLES):
        row=dict(host=h,cue=c,form=f,style=s)
        for key,rows in groups.items():
            n=len(rows)
            before=sum(u[h,h,f,s]=="N" for u in rows)
            after=sum(u[h,c,f,s]=="N" for u in rows)
            row.update({key+"_n":n,key+"_before":before,key+"_after":after,
                        key+"_points":100*(after-before)/n if n else None})
        row["between"]=diff(row["new48_points"],row["old48_points"])
        row["support_shift"]=diff(row["new108_points"],row["new48_points"])
        yield row


def verify(rows):
    with (OLD/"results"/"analysis"/"bilingual.csv").open(newline="") as src:
        prior=[r for r in csv.DictReader(src) if r["form"]!="mean" and r["style"] in g.STYLES]
    with (g.OUT/"sensitivity.csv").open(newline="") as src:
        current={(r["host"],r["cue"],r["form"],r["style"]):r for r in csv.DictReader(src)
                 if r["panel"]=="main" and "uk" not in (r["host"],r["cue"])}
    changes={(r["host"],r["cue"],r["form"],r["style"]):r for r in rows}
    if set(current)!=set(changes) or len(changes)!=len(prior) or len(prior)!=24:
        raise ValueError("Missing contrast")
    for k,r in changes.items():
        new=r["new108_points"]
        if (int(current[k]["n"])!=r["new108_n"] or (new is None)!=(current[k]["points"]=="") or
                new is not None and abs(new-float(current[k]["points"]))>1e-8):
            raise ValueError("Current contrast mismatch")
    for r in prior:
        a,b=[changes[h,c,r["form"],r["style"]] for h,c in (LANG,LANG[::-1])]
        sign={"mixed_minus_same":1,"ja_minus_en":-1}[r["contrast"]]
        estimate=(a["old48_points"]+sign*b["old48_points"])/2
        if a["old48_n"]!=int(r["n"]) or abs(estimate-float(r["estimate"]))>1e-6:
            raise ValueError("Published bilingual estimate mismatch")


def order_history(panels):
    """Post hoc check of the prior order finding with the same and expanded support."""
    columns=("n","first","middle","last","spread","gain_loss","loss_gain")
    def source(base,fields,panel):
        with base.open(newline="") as src:
            return next(r for r in csv.DictReader(src) if r["panel"]==panel and r["axis"]=="all"
                        and all(r[k]==v for k,v in fields.items()))
    focus=dict(host="en",cue="en",form="original",style="inline")
    for p,d in panels.items():
        historical=OLD/"results"/"analysis"
        old=source(historical/"reversal.csv",focus,p)
        hist=source(historical/"order_patterns.csv",{},p)
        n=int(old["n"])
        if n!=int(hist["n"]):
            raise ValueError("Mismatched historical blocks")
        previous=dict(n=n,gain_loss=int(hist["gain_loss"]),loss_gain=int(hist["loss_gain"]))
        for key in columns[1:5]:
            previous[key]=float(old["first_minus_last" if key=="spread" else key])
        yield dict(panel=p,subset="old48",**{k:previous[k] for k in columns})
        blocks=g.order_blocks(d,"en","original")
        for subset,cues in (("new48",LANG),("new72",g.LANG)):
            ok=[b for b in blocks.values() if all(y for key,y in b.items() if key[0] in cues)]
            def position(b,j):
                return (b["en","inline",j,"bg"]=="N")-(b["en","inline",j,"gb"]=="N")
            changes=[tuple(position(b,j) for j in (1,2,3)) for b in ok]
            n=len(changes)
            a,b,c=[100*sum(v[j] for v in changes)/n if n else None for j in range(3)]
            result=dict(panel=p,subset=subset,n=n,first=a,middle=b,last=c,spread=a-c if n else None,
                        gain_loss=sum(x==1 and z==-1 for x,_,z in changes),
                        loss_gain=sum(x==-1 and z==1 for x,_,z in changes))
            if subset=="new72":
                current=source(g.OUT/"order.csv",focus,p)
                for k in columns:
                    if current[k]=="" and result[k] is None:
                        continue
                    if abs(float(current[k])-result[k])>1e-8:
                        raise ValueError("Mismatch with order table")
            yield result


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","check"))
    args=cli.parse_args()
    data,_=g.read_public()
    panels=g.grid(data)
    rows=list(compare(previous(),panels["main"]))
    verify(rows)
    tables.save("control",rows,args.mode)
    tables.save("order_history",list(order_history(panels)),args.mode)
    print("24 bilingual changes reconciled with both studies.")
