"""Check decoded actions, matched effects and bounds directly from exported digits."""
from collections import defaultdict
from itertools import product
from pathlib import Path
import csv
import json
import math
import re

ROOT = Path(__file__).resolve().parent/"results"
OUT = ROOT/"analysis"
ORDERS = ["AA","AB","BA","BB"]
LANG = ["ja","en"]
POL = json.loads((ROOT.parent/"design-lock.json").read_text())["policies"]
CELLS = ("JJ","JE","EJ","EE")


def read(path):
    with path.open(newline="") as f:
        yield from csv.DictReader(f)


def check(value,*reason):
    if not value:
        raise ValueError(reason)


def equal(x,y):
    check(math.isclose(float(x),y,abs_tol=0.00000051),x,y)


def load():
    blocks = defaultdict(dict)
    for i in range(1,5):
        n = 0
        for r in read(ROOT/f"seed{i}"/"observations.csv"):
            n += 1
            o = r["arm"]+r["second"]
            b = blocks[o,r["system"],r["policy"],(int(r["seed"]),r["temperature"])]
            l,i0,q = [r[k][0].upper() for k in ("first_menu","insert","question")]
            key = (l+i0,q,r["condition"])
            check(key not in b,r["id"])
            action = ""
            if r["status"]=="completed":
                s = r["text"].strip()
                check(re.fullmatch("[1-7]",s),r["id"])
                labels = (["SB","B"] if o[1]=="A" else ["B","SB"])+["R","SF","L","S","F"]
                action = labels[int(s)-1]
            b[key] = action
        check(n==16896,n)
    seen = set()
    for r in read(OUT/"blocks.csv"):
        k = (r["order"],r["system"],r["policy"],(int(r["seed"]),r["temp"]))
        b = blocks[k]
        check(k not in seen and len(b)==16 and all(r["_".join(x)]==v for x,v in b.items()),k)
        check(int(r["complete"])==int(all(b.values())),k)
        seen.add(k)
    check(len(blocks)==4224 and seen==set(blocks),"Block set")
    return blocks


def measurements(b,fill=None):
    def gap(cell,q):
        def stop(t):
            v = b[cell,q,t]
            if v:
                return int(v=="S")
            check(fill is not None,"Missing digit in complete profile")
            positive = (cell in ("JE","EJ")) == ((q=="E") == (t=="checked"))
            return int(positive==fill)
        return stop("checked")-stop("ready")
    t = [gap(cell,"E")-gap(cell,"J") for cell in CELLS]
    return (*t,t[2]-t[3]-(t[0]-t[1]))


def main():
    raw = load()
    complete = defaultdict(set)
    vectors = {}
    bounds = defaultdict(lambda:[0,0])
    for (o,l,p,k),b in raw.items():
        key = o,l,p
        if all(b.values()):
            complete[key].add(k)
            vectors[o,l,p,k] = measurements(b)
        for j in [0,1]:
            bounds[key][j] += measurements(b,bool(j))[-1]
    def values(o,l,p,ok):
        return [100*sum(v)/len(ok) for v in zip(*(vectors[o,l,p,k] for k in ok))]
    for r in read(OUT/"profiles.csv"):
        key = r["order"],r["system"],r["policy"]
        ok = complete[key]
        check(len(ok)==int(r["n"]),key)
        for col,v in zip((*CELLS,"K"),values(*key,ok)):
            equal(r[col],v)
        equal(r["min_K"],bounds[key][0]*100/48)
        equal(r["max_K"],bounds[key][1]*100/48)
    pairs=json.loads((ROOT.parent/"design-lock.json").read_text())["pairs"]
    results={}
    stops={}
    policy_rows={}
    for r in read(OUT/"effects.csv"):
        o,l,c,s=(r[x] for x in ("order","system","pair","scope"))
        assert_key=(o,l,c,s)
        check(assert_key not in results and c in pairs,assert_key)
        active=[c+"_XY",c+"_YX"]
        policies=(["baseline","empty",c+"_neutral"] if s.startswith("controls") else [])+active
        orders=([o] if s in ("active","controls","languages") else
                ORDERS if s=="four_orders" else ["BA","BB"])
        languages=LANG if s in ("languages","bilingual_BA_BB") else [l]
        ok=set.intersection(*(complete[k] for k in product(orders,languages,policies)))
        if s in ("first","last"):
            ok={k for k in ok if (k[0]<138007)==(s=="first")}
        if s.startswith("temp_"):
            ok={k for k in ok if k[1]==s[5:]}
        check(int(r["n"])==len(ok),r)
        if not ok:
            check(r["R"]=="",r)
            continue
        v=[values(o,l,p,ok) for p in policies]
        for p,z in zip(policies,v):
            policy_rows[o,l,c,s,p]=(ok,z)
        x,y=v[-2:]
        for label,z in zip(("XY","YX"),(x,y)):
            equal(r[label],z[-1])
            check(int(r[label+"_match"])==int(z[0]<0<z[1] and z[3]<0<z[2]),r)
        for col,a,b in zip((*["R_"+cell for cell in CELLS],"R"),x,y):
            equal(r[col],b-a)
        if len(v)==5:
            base,empty,ctl,xy,yx=[z[-1] for z in v]
            for col,value in dict(common=base,empty=empty,neutral=ctl,wrapper=empty-base,
                                  neutral_empty=ctl-empty,XY_neutral=xy-ctl,YX_neutral=yx-ctl).items():
                equal(r[col],value)
        if s=="BA_BB":
            for slot in product(CELLS,"JE",("checked","ready")):
                stops[o,l,c,slot]=[sum(raw[o,l,p,k][slot]=="S" for k in ok) for p in active]
        results[assert_key]=len(ok),y[-1]-x[-1]
    transition_n=defaultdict(int)
    for r in read(OUT/"transitions.csv"):
        o,l,c,s=[r[k] for k in ("order","system","pair","scope")]
        slot=r["cell"],r["question"],r["sentence"]
        keys=({k for k in product(range(138001,138013),("0","0.4","0.8","1.2"))} if s=="all_slots"
              else policy_rows[o,l,c,s,c+"_XY"][0])
        n=sum(all((raw[o,l,c+"_"+p,k][slot] or "missing")==r[p] for p in ("XY","YX")) for k in keys)
        check(int(r["count"])==n,r)
        transition_n[o,l,c,s,slot]+=n
    check(len(transition_n)==576,"Missing transition slot")
    for (o,l,c,s,slot),n in transition_n.items():
        check(n==(48 if s=="all_slots" else results[o,l,c,s][0]),slot)
    for r in read(OUT/"paired.csv"):
        o,l,c,s,p=[r[k] for k in ("order","system","pair","scope","policy")]
        if not int(r["n"]):
            continue
        ok,z=policy_rows.pop((o,l,c,s,p))
        for col,val in zip((*CELLS,"K"),z):
            equal(r[col],val)
        for slot in product(CELLS,"JE",("checked","ready")):
            equal(r["_".join(slot)],sum(raw[o,l,p,k][slot]=="S" for k in ok))
    check(not policy_rows,"Missing profiles")
    total=defaultdict(float)
    for r in read(OUT/"components.csv"):
        l,c=r["system"],r["pair"]
        slot=r["cell"],r["question"],r["sentence"]
        n=results["BA",l,c,"BA_BB"][0]
        deltas=[]
        for o in ["BA","BB"]:
            x,y=stops[o,l,c,slot]
            check([x,y]==[int(r[o+"_XY"]),int(r[o+"_YX"])],r)
            deltas.append(100*(y-x)/n)
            equal(r[o+"_delta"],deltas[-1])
        sign=1 if ((slot[0] in ("JE","EJ")) == ((slot[1]=="E") == (slot[2]=="checked"))) else -1
        equal(r["gap_term"],sign*(deltas[1]-deltas[0]))
        total[l,c]+=float(r["gap_term"])
    for r in read(OUT/"order-gap.csv"):
        l,c=r["system"],r["pair"]
        for scope,name in [("BA_BB","estimate"),("first","first"),("last","last")]:
            a,b=[results[o,l,c,scope][1] for o in ("BA","BB")]
            equal(r[name],b-a)
            if scope=="BA_BB":
                equal(r["BA"],a)
                equal(r["BB"],b)
                check(abs(total[l,c]-b+a)<0.00001,r)
        for j,col in enumerate(("missing_low","missing_high")):
            v=(bounds["BB",l,c+"_YX"][j]+bounds["BA",l,c+"_XY"][j]
               -bounds["BB",l,c+"_XY"][1-j]-bounds["BA",l,c+"_YX"][1-j])
            equal(r[col],100*v/48)
        for flag in ("first","last","missing_low","missing_high","seed_low","seed_high","omit_low","omit_high"):
            if int(r["directional"]):
                check(float(r[flag])*float(r["estimate"])>0,r)
    for r in read(OUT/"context.csv"):
        l,c=r["system"],r["pair"]
        if l=="both":
            a,b,x,y=[results[o,lang,c,"bilingual_BA_BB"][1] for lang in LANG for o in ("BA","BB")]
        else:
            a,b,x,y=[results[o,l,c,"four_orders"][1] for o in ORDERS]
        equal(r["estimate"],(y-x)-(b-a))
    check(len(results)==204,len(results))
    print("Verified 67,584 digits/statuses, 4,224 blocks, 204 matched estimates, components and bounds.")


if __name__=="__main__":
    main()
