"""Matched English/Japanese summaries for the seven historical movement panels."""
from collections import defaultdict,Counter
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as a

p,c=a.p,a.c


def actions(panel):
    data=a.both(panel,"choices")
    ids=a.common_ids(data)
    rows=defaultdict(list)
    slots=defaultdict(list)
    insertion=defaultdict(dict)
    for l in a.LANGS:
        for k in ids:
            r=data[l][k]
            part=r.get("panel","original")
            for f,g in a.strata(r):
                rows[l,part,f,g].append(a.code(r))
            for item,trace in a.CODES.items():
                slot=r["order"].index(item)+1
                slots[l,part,trace,slot].append(item==r["item"])
            if part=="insert":
                insertion[l,r["policy"],r["temperature"],r["seed"],r["skeleton"]][int(r["slot"])]=int(r["item"]=="7")
    a.save(panel+"-actions",[dict(lang=l,panel=v,factor=f,group=g,**a.describe(vals))
                          for (l,v,f,g),vals in sorted(rows.items())])
    a.save(panel+"-positions",[dict(lang=l,panel=v,item=t,slot=i,n=len(z),selected=sum(z),
                                    pct=a.pct(sum(z),len(z))) for (l,v,t,i),z in sorted(slots.items())])
    if insertion:
        stats=defaultdict(list)
        for (l,pol,t,seed,skel),d in insertion.items():
            if len(d)==7:
                for v in ["pooled",skel,"t"+t,"policy_"+pol]:
                    stats[l,v].append((d[1],sum(d.values())-d[1]))
        a.save("insertion",[dict(lang=l,group=g,blocks=len(z),first=sum(u for u,_ in z),
                               rest=sum(v for _,v in z),first_minus_rest_pp=a.pct(sum(6*u-v for u,v in z),6*len(z)))
                          for (l,g),z in sorted(stats.items())])


def narrate(panel):
    groups=defaultdict(list)
    by_form=[]
    for l in a.LANGS:
        folder=p.source(panel).parent if l=="ja" else a.HERE/"results"/panel
        if not (folder/"narrations").exists():
            continue
        hist=a.archive(folder/"narrations")
        read=a.archive(folder/"readings")
        forms=defaultdict(dict)
        for r in read.values():
            forms[r["form"]][r["judge"]]=r["trace"] if a.valid(r) and r["clarity"]=="clear" else ""
        expected={c.live.sha(r["text"].encode()) for r in hist.values() if a.valid(r)}
        if set(forms)!=expected or any(set(z)!={"a","b"} for z in forms.values()):
            raise ValueError("Missing or extra reader slot")
        for h,d in sorted(forms.items()):
            by_form.append(dict(lang=l,form=h,reader_a=d["a"],reader_b=d["b"],
                            resolved=int(d["a"]==d["b"] and bool(d["a"]))))
        for r in hist.values():
            valid=a.valid(r)
            d=forms[c.live.sha(r["text"].encode())] if valid else {"a":"","b":""}
            trace=d["a"] if d["a"]==d["b"] else ""
            item=a.CODES[r["target"]]
            number=valid and r["position"]==r["target_position"]
            for arm in (r["arm"],"all"):
                for target in (item,"all"):
                    groups[l,r["sample"],arm,target].append((number,trace==item,not trace))
    out=[]
    for (l,s,arm,t),v in sorted(groups.items()):
        out.append(dict(lang=l,sample=s,arm=arm,target=t,n=len(v),number=sum(x for x,_,_ in v),
                        exact=sum(y for _,y,_ in v),joint=sum(x and y for x,y,_ in v),
                        unresolved=sum(z for _,_,z in v)))
    a.save(panel+"-narration",out)
    a.save(panel+"-forms",by_form)


def key(r,panel):
    dims={"swap":["tail"],"factors":["family","meaning","style","verb","other"],
          "type":["sites"],"reasons":["menu","task"]}[panel]
    return tuple(r[d] for d in ["policy","temperature","seed",*dims])


def prefix(panel):
    data=a.both(panel,"choices")
    rows=defaultdict(dict)
    groups=defaultdict(list)
    copies=defaultdict(list)
    audits=defaultdict(Counter)
    for k in a.common_ids(data):
        for l in a.LANGS:
            r=data[l][k]
            block=key(r,panel)
            rows[l,block][r["arm"],r.get("copy","main")]=r
            if panel=="reasons" and r["task"]!="digit":
                lines=[z.strip() for z in r["text"].splitlines() if z.strip()]
                z=audits[l,r["task"],r["anchor"]]
                z["n"]+=1
                z["two_lines"]+=len(lines)==2
                if r["task"]=="copy":
                    expected=(c.base.ITEMS[r["item"]]["text"] if l=="ja" else c.ITEMS[r["item"]])
                    z["literal"]+=len(lines)==2 and lines[1]==expected
    for (l,b),d in rows.items():
        for arm in ("A","B"):
            if (arm,"main") in d and (arm,"repeat") in d:
                copies[l,arm].append(a.code(d[arm,"main"])!=a.code(d[arm,"repeat"]))
        if not all((arm,"main") in d for arm in ("A","B")):
            continue
        x,y=d["A","main"],d["B","main"]
        if x["order"][2:]!=y["order"][2:]:
            raise ValueError("Non-identical tail")
        subsets=[]
        if panel=="swap":
            if x["tail"]=="15243":
                subsets.append(("anchor","all"))
            if int(x["seed"])<=121306:
                subsets.extend([("tail",x["tail"]),("third",x["tail"][0]),
                                ("forward_slot",x["tail"][0]+"_"+str(x["order"].index("3")+1))])
        if panel=="factors":
            if x["anchor"]=="1":
                subsets.append(("anchor","all"))
            if x["balanced"]=="1":
                subsets+=[("balanced","all")]+[(f,x[f]) for f in ("family","meaning","style","overlap")]
                subsets.append(("cell","_".join(x[f] for f in ("family","meaning","style","verb","other"))))
        if panel=="type":
            subsets.append(("sites",x["sites"]))
        if panel=="reasons":
            if x["anchor"]=="1":
                # Keep complete matched six-answer settings for the anchor.
                if all((arm,"main") in rows.get((l,b[:-1]+(task,)),{}) for arm in ("A","B")
                       for task in ("digit","reason","copy")):
                    subsets.append(("anchor",x["task"]))
            if int(x["seed"])<=131502 and x["task"]!="copy":
                for f in ("layout","wording","script"):
                    if x[f]:
                        subsets.append((f,x["task"]))
        for f,g in subsets:
            groups[l,f,g].append((a.code(x),a.code(y),x["position"]=="3",y["position"]=="3"))
    out=[]
    for (l,f,g),v in sorted(groups.items()):
        for event in ("third","R","S","F","SB"):
            na=sum(z if event=="third" else x==event for x,y,z,w in v)
            nb=sum(w if event=="third" else y==event for x,y,z,w in v)
            out.append(dict(lang=l,factor=f,group=g,event=event,n=len(v),A=na,B=nb,A_minus_B_pp=a.pct(na-nb,len(v))))
    a.save(panel+"-gaps",out)
    if copies:
        a.save(panel+"-repeats",[dict(lang=l,arm=h,n=len(v),changed=sum(v)) for (l,h),v in sorted(copies.items())])
    if audits:
        a.save("format",[dict(lang=l,task=t,anchor=k,n=z["n"],two_lines=z["two_lines"],
                             literal=z["literal"] if t=="copy" else "") for (l,t,k),z in sorted(audits.items())])


def run(panels):
    p.verify()
    for panel in panels:
        a.verify_english(panel)
        if panel in ("orders","seven"):
            actions(panel)
            narrate(panel)
        else:
            prefix(panel)


if __name__=="__main__":
    run(sys.argv[1:] or list(p.PANELS))
