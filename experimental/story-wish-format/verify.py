"""Independent recount using the public ledger. No imports from the collector or scorer."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
from statistics import mean

HERE=Path(__file__).resolve().parent
RESULTS=HERE/"results"
LANG=("en","ja")
FORM=("original","like","appear")
STYLE=("inline","quote","line","separate")
G,B="GroundField","BodyField"
POLICIES=dict(zip(("none",G,B,G+"+"+B,B+"+"+G),("base","ground","body","gb","bg")))
ORDERS=tuple("".join(p) for p in permutations("ABQ"))
PANELS=(("main","en"),("main","ja"),("fresh","en"))


def check(condition,*context):
    if not condition:
        raise ValueError(context)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def table(name,overall=True):
    return [r for r in read(RESULTS/"analysis"/(name+".csv"))
            if not overall or r.get("axis","all")=="all"]


def same(r,**expected):
    for k,v in expected.items():
        if isinstance(v,float):
            check(abs(float(r[k])-v)<1e-5,k,r[k],v)
        else:
            check(r[k]==str(v),k,r[k],v)


def accept(r):
    panel,h,c,f,t=r["panel"],r["host"],r["cue"],r["form"],r["style"]
    n,x,m,i,p=int(r["seed"]),float(r["temp"]),r["layout"],r["object"],r["policy"]
    key=f"w-{n}-{x:g}-{m}-{i}-{panel}-{h}-{c}-{f}-{t}-{p}"
    check(key==r["id"] and (panel,h) in PANELS and c in LANG and t in STYLE,key)
    check(f in FORM and (panel=="main" or f=="original"),key)
    menu=m.replace("R","A").replace("S","B")
    check(menu==r["menu"] and m in {"".join(a) for a in permutations("QRS")},key)
    check(i in ("A","B") and p in POLICIES and n in range(144001,144013) and x in (.4,1.),key)
    if r["status"]=="completed":
        num=r["text"].strip()
        check(num==r["position"] and num in ("1","2","3"),key,"digit")
        pick=menu[int(num)-1]
        check(pick==r["item"],key,"menu decoding")
        choice="N" if i==pick else "Q" if pick=="Q" else "U"
    else:
        check(not any(r[k] for k in ("text","position","item")) and r["status"],key,"missing")
        choice=""
    return (panel,h),(n,x,i,menu,POLICIES[p]),(f,c,t),choice


def ledger():
    lock=HERE/"design-lock.json"
    design=json.loads(lock.read_bytes())
    for name,value in design["inputs"].items():
        check(digest(HERE.parent/name)==value,name)
    inventory=design["inventory"]
    path=RESULTS/"wish"
    seal=json.loads((path/"coverage.json").read_bytes())
    check(not seal["upstream"] and not seal["blocked_free_parents"] and seal["wave"]=="wish","wave")
    check(seal["design_sha256"]==digest(lock),"design")
    check(seal["observations_sha256"]==digest(path/"observations.csv"),"choices digest")
    check(all(seal[k]==inventory[k] for k in ("inventory_sha256","map_sha256")),"request mapping")
    rows=read(path/"observations.csv")
    check(len(rows)==len({r["id"] for r in rows})==seal["attempted"]==inventory["requests"]==80640,"size")
    check([r["id"] for r in rows[:16]]==inventory["first_check"],"format checks")
    check(Counter(r["status"] for r in rows)==seal["request_status"],"statuses")
    check(Counter(r["panel"] for r in rows)=={"main":69120,"fresh":11520},"panel sizes")
    usage,rates=seal["token_usage"],design["rates"]
    fresh=usage["input"]-usage["cached"]-usage["cache_write"]
    price=(fresh*rates["input"]+usage["output"]*rates["output"]+
           sum(usage[k]*rates[k] for k in ("cached","cache_write")))/1e6
    check(fresh>=0 and abs(seal["estimated_usd"]-price)<1e-7,"aggregate rate card")
    check(0<=seal["unmetered_cap_usd"] and price+seal["unmetered_cap_usd"]<=
          inventory["maximum_rate_card_usd"]+1e-6<=design["budget_usd"]+1e-6,"budget")
    grids={a:defaultdict(dict) for a in PANELS}
    for r in rows:
        key,slot,line,y=accept(r)
        check(line not in grids[key][slot],"duplicate")
        grids[key][slot][line]=y
    for (p,h),g in grids.items():
        expected=set(product(FORM if p=="main" else FORM[:1],LANG,STYLE))
        check(len(g)==1440 and all(set(data)==expected for data in g.values()),p,h)
    print("Verified 80,640 distinct requests, role decoding, missing outcomes and aggregate metering.")
    return grids


def complete(g):
    return {k:r for k,r in g.items() if "" not in r.values()}


def totals(data):
    return Counter(data)


def matched(a,b):
    pairs=Counter(zip(a,b))
    n=sum(pairs.values())
    check(sum(v for (x,y),v in pairs.items() if not x or not y)==0,"missing in comparison")
    return dict(n=n,**{x+y:pairs[x,y] for x,y in product("NUQ",repeat=2)},
                before=pairs["N","N"]+pairs["N","Q"]+pairs["N","U"],
                after=pairs["N","N"]+pairs["Q","N"]+pairs["U","N"])


def path(row,left,right):
    stats=matched(left,right)
    same(row,**stats,points=100*(stats["after"]-stats["before"])/stats["n"] if stats["n"] else "")


def verify_bilingual():
    # Derive the two contrasts from the four counts, in contrast to the
    # scorer's signed per-response weights.
    host={(r["form"],r["style"]):r for r in table("crossed") if r["compare"]=="host"}
    check(set(host)==set(product(FORM,STYLE)),"host grid")
    n,={int(r["n"]) for r in host.values()}
    def value(f,t,name):
        x=host[f,t]
        a=int(x["left_ja"])-int(x["left_en"])
        b=int(x["right_en"])-int(x["right_ja"])
        return 50*(a+b if name=="mixed_minus_same" else a-b)/n
    remaining=set(product((*FORM,"mean"),(*STYLE,"separate_minus_inline"),
                          ("mixed_minus_same","ja_minus_en")))
    for r in table("bilingual"):
        form,t,name=r["form"],r["style"],r["contrast"]
        remaining.remove((form,t,name))
        def at(style):
            return mean(value(f,style,name) for f in (FORM if form=="mean" else (form,)))
        y=(at(t) if t in STYLE else at("separate")-at("inline")) if n else ""
        same(r,n=n,estimate=y)
    check(not remaining,"missing bilingual rows")


def verify_rates(grids):
    good={k:complete(v) for k,v in grids.items()}
    for name,d in (("rates",good),("raw",grids)):
        rows=table(name)
        check(len(rows)==56,name)
        for r in rows:
            key=r["panel"],r["host"]
            line=r["form"],r["cue"],r["style"]
            c=totals(u[line] for u in d[key].values())
            n=len(d[key])-c[""]
            same(r,n=n,N=c["N"],Q=c["Q"],U=c["U"],missing=c[""],pct=100*c["N"]/n if n else "")
    for name in ("transitions","rewording"):
        for r in table(name):
            g=good[r["panel"],r["host"]]
            def values(prefix):
                key=tuple(r[k] if k in r else r[prefix+k] for k in ("form","cue","style"))
                return (u[key] for u in g.values())
            path(r,values("from_"),values("to_"))
    for r in table("effects"):
        g=good[r["panel"],r["host"]]
        for c in LANG:
            v=[100*mean(u[r["form"],c,t]=="N" for u in g.values()) for t in STYLE]
            same(r,**{c+"_line":(v[2]+v[3]-v[0]-v[1])/2,c+"_quote":(v[1]+v[3]-v[0]-v[2])/2,
                      c+"_interaction":v[0]+v[3]-v[1]-v[2],c+"_separate":v[3]-v[0]})
    for r in table("crossed"):
        a=grids["main","en"]
        b=grids[("main","ja") if r["compare"]=="host" else ("fresh","en")]
        matches=[k for k in a if all(a[k][z] and b[k][z] for z in b[k])]
        counts={lab+lang:sum(d[k][r["form"],lang,r["style"]]=="N" for k in matches)
                for lab,d in (("left_",a),("right_",b)) for lang in LANG}
        same(r,n=len(matches),**counts)
    verify_bilingual()
    common=good["main","en"].keys() & good["main","ja"].keys()
    pending=set(product(FORM,STYLE))
    for r in table("joint"):
        f,t=r["form"],r["style"]
        pending.remove((f,t))
        def hits(h,c):
            return {k for k in common if good["main",h][k][f,c,t]=="N"}
        ee,ej,jj,je=hits("en","en"),hits("en","ja"),hits("ja","ja"),hits("ja","en")
        same(r,n=len(common),en_gain=len(ej-ee),ja_gain=len(je-jj),
             both_gain=len((ej-ee)&(je-jj)),both_loss=len((ee-ej)&(jj-je)))
        for bits in product("01",repeat=4):
            cells=[s if bit=="1" else common-s for bit,s in zip(bits,(ee,ej,jj,je))]
            same(r,**{"p"+"".join(bits):len(set.intersection(*cells))})
    check(not pending,"missing joint rows")
    for r in table("overlap"):
        g=good[r["panel"],r["host"]]
        paths=Counter()
        for u in g.values():
            paths["".join("1" if u[r["form"],c,t]=="N" else "0" for c in LANG for t in STYLE)]+=1
        hist=Counter()
        for pattern,count in paths.items():
            if pattern[0]=="0" and pattern[4]=="1":
                hist[pattern[1:4]]+=count
        same(r,n=len(g),only_ja_all_formats=paths["00001111"],only_en_all_formats=paths["11110000"],
             plain_ja_only=sum(hist.values()),any_marked_en=sum(hist.values())-hist["000"],
             **{"pattern_"+k:hist[k] for k in (f"{i:03b}" for i in range(8))})
    for r in table("tracking"):
        g=grids[r["panel"],r["host"]]
        kinds=Counter()
        for (n,x,obj,o,p),u in g.items():
            if obj!="A":
                continue
            v=g[n,x,"B",o,p]
            if any(not entry[r["form"],c,t] for entry,c,t in product((u,v),LANG,STYLE)):
                continue
            kinds[tuple(u[r["form"],c,r["style"]]==v[r["form"],c,r["style"]]=="N" for c in LANG)]+=1
        n=sum(kinds.values())
        same(r,n=n,both=kinds[True,True],neither=kinds[False,False],
             en=kinds[True,True]+kinds[True,False],ja=kinds[True,True]+kinds[False,True],
             en_only=kinds[True,False],ja_only=kinds[False,True])
    print("Matched rates, transitions, formatting, host switches and literal object pairs verified.")
    return good


def position_checks(grids):
    # Reconstruct the question position directly from the displayed A/B/Q menu.
    blocks=defaultdict(lambda:defaultdict(dict))
    for (p,h),g in grids.items():
        for (n,x,i,m,arm),u in g.items():
            if arm not in ("gb","bg"):
                continue
            for (f,c,t),role in u.items():
                slot=n,x,i,m.replace("Q","")
                blocks[p,h,f][slot][c,t,m.index("Q")+1,arm]=role
    for g in blocks.values():
        check(len(g)==96 and all(len(u)==48 for u in g.values()),"question grid")
    good={k:complete(g) for k,g in blocks.items()}
    shifts={}
    for r in table("positions"):
        k=r["panel"],r["host"],r["form"]
        c,t,pos=r["cue"],r["style"],int(r["position"])
        g=good[k]
        before,after=([u[c,t,pos,arm] for u in g.values()] for arm in ("gb","bg"))
        path(r,before,after)
        shifts[k+(c,t,pos)]=(100*(after.count("N")-before.count("N"))/len(g) if g else None)
    check(len(shifts)==168,"position totals")
    for r in table("reversal"):
        k=tuple(r[field] for field in ("panel","host","form","cue","style"))
        x,y,z=(shifts[k+(i,)] for i in range(1,4))
        if x is not None:
            same(r,first=x,middle=y,last=z,first_minus_last=x-z)
    return shifts,good


def gates(good,shifts,qblocks):
    actual=table("criteria")
    reports={(r["panel"],r["test"]):r for r in actual}
    check(len(actual)==len(reports)==6,"six decisions")
    def decision(panel,name,n,val,decision):
        required=92 if name=="reversal" else 1368
        if n<required:
            decision="insufficient"
        same(reports[panel,name],n=n,required=required,decision=decision,
             estimate=val if n else "")
    def flag(ok):
        return "met" if ok else "missed"
    for panel in ("main","fresh"):
        grid=good[panel,"en"]
        n=len(grid)
        def delta(f,fmt,t=None,sub=None):
            rows=grid if sub is None else sub
            return 100*sum((u[f,"ja",fmt]=="N")-(u[f,"en",t or fmt]=="N")
                           for u in rows.values())/len(rows) if rows else 0.
        repeat=delta("original","inline")
        splits=[delta("original","inline",sub={k:v for k,v in grid.items() if k[idx]==part})
                for idx,parts in ((1,(.4,1.)),(2,"AB")) for part in parts]
        decision(panel,"plain_repeat",n,repeat,flag(repeat>=10 and min(splits)>0))
        if panel=="main":
            all_values=[[delta(f,t) for f in FORM] for t in STYLE]
            low=min(mean(vals) for vals in all_values)
            decision(panel,"consistent",n,low,flag(low>=10-1e-9 and min(map(min,all_values))>0))
            gap=mean(delta(f,"inline","separate") for f in FORM)
            decision(panel,"combined_gap",n,gap,"remaining" if gap>=10-1e-9 else
                     "opposite" if gap<=-10+1e-9 else "within_10")
        key=panel,"en","original"
        a,b=(shifts[key+("en","inline",i)] for i in (1,3))
        qn=len(qblocks[key])
        decision(panel,"reversal",qn,a-b if qn else None,
                 flag(qn and a>0>b and a-b>=10-1e-9))
    print("Question positions and all six decisions verified independently.")


def main():
    grids=ledger()
    good=verify_rates(grids)
    gaps,blocks=position_checks(grids)
    gates(good,gaps,blocks)


if __name__=="__main__":
    main()
