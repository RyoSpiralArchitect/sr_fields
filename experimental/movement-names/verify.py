"""Verify main contrasts and repeated observations from the exported digits."""
from pathlib import Path
from itertools import product
from collections import defaultdict
import csv
import math

ROOT=Path(__file__).resolve().parent/"results"
OUT=ROOT/"analysis"
CELLS=("JJ","JE","EJ","EE")
LINES=("checked","ready")


def read(path):
    with path.open(newline="") as f:
        yield from csv.DictReader(f)


def check(ok,context):
    if not ok:
        raise ValueError(context)


def same(actual,expected):
    check(math.isclose(float(actual),expected,abs_tol=0.00000051),(actual,expected))


def outcomes(w):
    for i in range(1,5):
        path=ROOT/(w+str(i))/"observations.csv"
        n=0
        for r in read(path):
            n+=1
            v=None
            if r["status"]=="completed":
                v=r["text"].strip()
                check(len(v)==1 and v in "1234567",r["id"])
            slot=(r["first_menu"][0]+r["insert"][0],r["question"][0],r["condition"])
            yield (r["system"],r["arm"]+r["second"],r["policy"][3:],
                   (int(r["seed"]),r["temperature"])),(slot[0].upper(),slot[1].upper(),slot[2]),v
        check(n==(18432 if w=="main" else 4608),path)


def contrast(vals):
    out={}
    for label,x,y in [("name","true","swap"),("symbol","code","reverse")]:
        left=vals["XY_"+y]-vals["XY_"+x]
        right=vals["YX_"+x]-vals["YX_"+y]
        out[label]=(left+right)/2
        out[label+"_fit"]=(right-left)/2
    out["excess"]=out["name"]-out["symbol"]
    out["fit_excess"]=out["name_fit"]-out["symbol_fit"]
    out["aligned"]=vals["YX_true"]-vals["XY_true"]
    out["coded"]=vals["YX_code"]-vals["XY_code"]
    for mode in ("bare","only"):
        if "XY_"+mode in vals:
            out[mode]=vals["YX_"+mode]-vals["XY_"+mode]
    return out


def main_check():
    blocks=defaultdict(dict)
    complete=defaultdict(set)
    for (l,o,arm,k),slot,v in outcomes("main"):
        block=blocks[l,o,arm,k]
        check(slot not in block,slot)
        block[slot]=v
    check(len(blocks)==4608,len(blocks))
    for (l,o,arm,k),b in blocks.items():
        check(len(b)==16,k)
        if all(b.values()):
            complete[l,o,arm].add(k)
    by_arm={}
    def keys(l,o,scope,sub):
        modes=["true","swap","code","reverse"]+(["bare","only"] if scope=="all" else [])
        arms=[x+"_"+m for x,m in product(("XY","YX"),modes)]
        langs=("ja","en") if sub=="languages" else (l,)
        orders=("AA","AB","BA","BB") if sub=="orders" else (o,)
        ok=set.intersection(*(complete[h] for h in product(langs,orders,arms)))
        if sub.startswith("temp_"):
            ok={k for k in ok if k[1]==sub[5:]}
        return arms,ok
    for r in read(OUT/"profiles-matched.csv"):
        l,o,s,h,arm=[r[x] for x in ("system","order","scope","subset","arm")]
        arms,ok=keys(l,o,s,h)
        check(len(ok)==int(r["n"]) and arm in arms,r)
        if not ok:
            check(r["K"]=="",r)
            continue
        def stops(cell,q,line):
            c=sum(blocks[l,o,arm,k][cell,q,line]=="6" for k in ok)
            same(r["_".join((cell,q,line))],c)
            return c
        def gap(cell,q):
            return stops(cell,q,"checked")-stops(cell,q,"ready")
        t=[(gap(c,"E")-gap(c,"J"))*100/len(ok) for c in CELLS]
        v=t[2]-t[3]-t[0]+t[1]
        same(r["K"],v)
        for c,x in zip(CELLS,t):
            same(r[c],x)
        check(int(r["match"])==int(t[0]<0<t[1] and t[3]<0<t[2]),r)
        by_arm[l,o,s,h,arm]=v
    vals={}
    for r in read(OUT/"estimates.csv"):
        l,o,s,h=[r[x] for x in ("system","order","scope","subset")]
        arms,ok=keys(l,o,s,h)
        check(len(ok)==int(r["n"]),r)
        if not ok:
            continue
        d=contrast({arm:by_arm[l,o,s,h,arm] for arm in arms})
        for col,v in d.items():
            same(r[col],v)
        vals[l,o,s,h]=d
    for r in read(OUT/"checks.csv"):
        l,o,s,c=[r[x] for x in ("system","order","scope","contrast")]
        h="orders" if o=="mean" else "full"
        orders=("AA","AB","BA","BB") if o=="mean" else (o,)
        arms,ok=keys(l,o,s,h)
        check(len(ok)==int(r["n"]),r)
        if ok:
            same(r["estimate"],sum(vals[l,x,s,h][c] for x in orders)/len(orders))
        cols=("first","last","seed_low","seed_high","missing_low","missing_high","omit_low","omit_high")
        check(int(r["directional"])==int(bool(ok) and int(r["draws"])==4000 and
              all(r[k] and float(r[k])*float(r["estimate"])>0 for k in cols)),r)
        if c=="excess":
            low=high=0
            for arm in arms:
                w=contrast({x:int(arm==x) for x in arms})[c]
                for order in orders:
                    for seed in range(140001,140013):
                        for t in ("0","0.4","0.8","1.2"):
                            for (cell,q,line),digit in blocks[l,order,arm,(seed,t)].items():
                                coeff=w if ((cell in ("JE","EJ"))==((q=="E")==(line=="checked"))) else -w
                                if not digit:
                                    low+=min(0,coeff)
                                    high+=max(0,coeff)
                                elif digit=="6":
                                    low+=coeff
                                    high+=coeff
            same(r["missing_low"],100*low/(48*len(orders)))
            same(r["missing_high"],100*high/(48*len(orders)))
    print("Checked main response digits, matched arms, estimates, flags and primary missing bounds.")


def temporal_check():
    data={}
    for w in ("early","late"):
        for (l,o,p,k),slot,v in outcomes(w):
            check(slot[:2]==("J"+l[0].upper(),"J"),slot)
            data[w,o,l,slot[2],p,k]=v or ""
    for study in ("movement-field-order","movement-placement"):
        for r in read(ROOT.parents[1]/study/"results"/"analysis"/"blocks.csv"):
            if r["order"][0]=="B" and r["policy"] in ("RT_XY","RT_YX"):
                k=int(r["seed"]),r["temp"]
                for line in LINES:
                    v=r["J"+r["system"][0].upper()+"_J_"+line]
                    codes=["SB","B"] if r["order"][1]=="A" else ["B","SB"]
                    positions={t:str(j+1) for j,t in enumerate(codes+["R","SF","L","S","F"])}
                    data["old",r["order"],r["system"],line,r["policy"][3:]+"_true",k]=positions[v] if v else ""
    check(len(data)==38400,len(data))
    def matched(r,waves,arms):
        label=int(r["cohort"])*1000
        def get(w,p,k):
            return data[w,r["order"],r["system"],r["line"],p,k]
        ok=[k for k in product(range(label+1,label+13),("0","0.4","0.8","1.2"))
            if all(get(w,p,k) for w,p in product(waves,arms))]
        check(len(ok)==int(r["n"]),r)
        return {(w,p):[get(w,p,k) for k in ok] for w,p in product(waves,arms)}
    trajectories=list(read(OUT/"paths.csv"))
    check(len(trajectories)==3072,len(trajectories))
    for r in trajectories:
        k=(int(r["seed"]),r["temp"])
        for w in ("early","late","old"):
            if w=="old":
                if r["order"][0]=="A":
                    check(r[w]=="",r)
                    continue
                v=data[w,r["order"],r["system"],r["line"],r["arm"],k]
                check(v==r[w],r)
            else:
                check(r[w]==data[w,r["order"],r["system"],r["line"],r["arm"],k],r)
    for r in read(OUT/"revisit.csv"):
        waves=["early","late"]+(["old"] if r["scope"]=="triple" else [])
        v=matched(r,waves,["XY_true","YX_true"])
        gaps={}
        for w in waves:
            x,y=[v[w,p].count("6") for p in ("XY_true","YX_true")]
            same(r[w+"_XY"],x)
            same(r[w+"_YX"],y)
            gaps[w]=100*(y-x)/int(r["n"])
            same(r[w+"_gap"],gaps[w])
        for left,right in (("early","late"),("old","early"),("old","late")):
            if left in waves:
                same(r[left+"_"+right],gaps[right]-gaps[left])
    for r in read(OUT/"repeated-arms.csv"):
        v=matched(r,["early","late"],[r["arm"]])
        b,e=v["early",r["arm"]],v["late",r["arm"]]
        same(r["gained"],sum(x!="6" and y=="6" for x,y in zip(b,e)))
        same(r["lost"],sum(x=="6" and y!="6" for x,y in zip(b,e)))
        same(r["same_digit"],sum(x==y for x,y in zip(b,e)))
    for r in read(OUT/"time-effects.csv"):
        arms=[k for k in r if k.startswith(("XY_","YX_")) and r[k]!=""]
        v=matched(r,["early","late"],arms)
        raw={p:v[r["wave"],p].count("6") for p in arms}
        for p,x in raw.items():
            same(r[p],x)
        for c,x in contrast(raw).items():
            same(r[c],100*x/int(r["n"]))
    for r in read(OUT/"drift.csv"):
        arms=[x+"_"+m for x,m in product(("XY","YX"),("true","swap","code","reverse"))]
        v=matched(r,["early","late"],arms)
        diffs={p:v["late",p].count("6")-v["early",p].count("6") for p in arms}
        same(r["change"],100*contrast(diffs)["excess"]/int(r["n"]))
    print("Checked temporal matches, historical counts, changes and transitions.")


def diagnostic_check():
    profiles={}
    for r in read(OUT/"profiles-matched.csv"):
        if r["scope"]=="core" and r["subset"]=="full":
            n=int(r["n"])
            ct=sum(int(r[c+"_"+q+"_"+line]) for c,q,line in product(CELLS,"JE",LINES))
            profiles.setdefault((r["system"],r["order"]),{})[r["arm"]]=(ct,n)
    bilingual={}
    for r in read(OUT/"profiles-matched.csv"):
        if r["scope"]=="core" and r["subset"]=="languages":
            n=int(r["n"])
            ct=sum(int(r[c+"_"+q+"_"+line]) for c,q,line in product(CELLS,"JE",LINES))
            bilingual.setdefault((r["system"],r["order"]),{})[r["arm"]]=(ct,n)
    for r in read(OUT/"language-change.csv"):
        estimates={}
        for lang in ("ja","en"):
            vals=bilingual[lang,r["order"]]
            check(all(n==int(r["n"]) for x,n in vals.values()),r)
            if int(r["n"]):
                estimates[lang]=contrast({k:100*x/(16*n) for k,(x,n) in vals.items()})[r["contrast"]]
                same(r[lang],estimates[lang])
        if estimates:
            same(r["ja_minus_en"],estimates["ja"]-estimates["en"])
    for r in read(OUT/"mean-stops.csv"):
        count,n=profiles[r["system"],r["order"]][r["arm"]]
        same(r["stops"],count)
        same(r["n"],n)
        if n:
            same(r["pct"],100*count/(16*n))
    for r in read(OUT/"mean-change.csv"):
        v=profiles[r["system"],r["order"]]
        if int(r["n"]):
            same(r["points"],contrast({k:100*x/(16*n) for k,(x,n) in v.items()})[r["contrast"]])
    arms=[x+"_"+m for x,m in product(("XY","YX"),("true","swap","code","reverse"))]
    ks=defaultdict(dict)
    for r in read(OUT/"blocks.csv"):
        p=r["policy"][3:]
        if p not in arms or r["complete"]!="1":
            continue
        def gap(c,q):
            return int(r[c+"_"+q+"_checked"]=="S")-int(r[c+"_"+q+"_ready"]=="S")
        ks[r["system"],r["order"],p][r["seed"],r["temp"]]=sum(
            (gap(c,"E")-gap(c,"J"))*w for c,w in zip(CELLS,(-1,1,1,-1)))
    for r in read(OUT/"menu-change.csv"):
        right,left=r["change"].split("-")
        l=r["system"]
        joint=set.intersection(*(set(ks[l,o,p]) for o,p in product((left,right),arms)))
        same(r["n"],len(joint))
        if not joint:
            continue
        def effect(o):
            return contrast({p:100*sum(ks[l,o,p][k] for k in joint)/len(joint)
                             for p in arms})[r["contrast"]]
        same(r["left"],effect(left))
        same(r["right"],effect(right))
        same(r["estimate"],effect(right)-effect(left))
    print("Checked menu changes and direct rate comparisons.")


def language_bounds():
    """Bound the supplementary name-minus-symbol difference over all 48 settings."""
    weights = dict(XY_true=-1, XY_swap=1, YX_true=1, YX_swap=-1,
                   XY_code=1, XY_reverse=-1, YX_code=-1, YX_reverse=1)
    totals = defaultdict(lambda: [0, 0, 0])
    for (lang, order, arm, _), _, value in outcomes("main"):
        if arm not in weights:
            continue
        w = weights[arm]
        counts = totals[lang, order]
        counts[0] += w * (value == "6") if value else min(0, w)
        counts[1] += w * (value == "6") if value else max(0, w)
        counts[2] += 1
    published = {(r["system"],r["order"]):r for r in read(OUT/"mean-change.csv")
                 if r["contrast"] == "excess"}
    bounds = {}
    for key, (lo, hi, n) in totals.items():
        check(n == 48 * 16 * len(weights), key)
        a,b = (100 * x / (2 * 48 * 16) for x in (lo,hi))
        same(published[key]["missing_low"], a)
        same(published[key]["missing_high"], b)
        bounds[key] = (a,b)
    for order in ["AA","AB","BA","BB"]:
        ja, en = bounds["ja",order], bounds["en",order]
        print(order, "JA minus EN bounds (pt)", round(ja[0]-en[1], 2), round(ja[1]-en[0], 2))


if __name__=="__main__":
    main_check()
    diagnostic_check()
    temporal_check()
    language_bounds()
