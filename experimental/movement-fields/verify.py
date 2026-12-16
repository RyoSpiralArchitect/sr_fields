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
        check(n==39936,n)
    seen = set()
    for r in read(OUT/"blocks.csv"):
        k = (r["order"],r["system"],r["policy"],(int(r["seed"]),r["temp"]))
        b = blocks[k]
        check(k not in seen and len(b)==16 and all(r["_".join(x)]==v for x,v in b.items()),k)
        check(int(r["complete"])==int(all(b.values())),k)
        seen.add(k)
    check(len(blocks)==9984 and seen==set(blocks),"Block set")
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
    effects = 0
    for r in read(OUT/"effects.csv"):
        o,l,field,scope = r["order"],r["system"],r["field"],r["scope"]
        policies = ["baseline","only_"+field,"without_"+field,"all"]
        orders = ORDERS if scope=="orders" else (["BA","BB"] if scope=="BA_BB" else [o])
        langs = LANG if scope=="languages" else [l]
        ok = set.intersection(*(complete[key] for key in product(orders,langs,policies)))
        if scope in ("first","last"):
            ok = {k for k in ok if (k[0]<=136006)==(scope=="first")}
        if scope.startswith("temp_"):
            ok = {k for k in ok if k[1]==scope[5:]}
        check(len(ok)==int(r["n"]),r)
        if not ok:
            check(r["add"]==r["remove"]=="",r)
            continue
        b,s,u,a = [values(o,l,p,ok) for p in policies]
        for col,z in zip(("baseline_match","single_match","removed_match","full_match"),(b,s,u,a)):
            check(int(r[col])==int(z[0]<0<z[1] and z[3]<0<z[2]),r,col)
        for j,cell in enumerate(CELLS):
            equal(r["add_"+cell],s[j]-b[j])
            equal(r["remove_"+cell],u[j]-a[j])
        equal(r["add"],s[-1]-b[-1])
        equal(r["remove"],u[-1]-a[-1])
        equal(r["presence"],a[-1]-u[-1])
        equal(r["difference"],s[-1]+u[-1]-b[-1]-a[-1])
        effects += 1
    for r in read(OUT/"sensitivity.csv"):
        o,l,field = r["order"],r["system"],r["field"]
        p1,p0 = ("only_"+field,"baseline") if r["contrast"]=="add" else ("all","without_"+field)
        x,y = bounds[o,l,p1],bounds[o,l,p0]
        equal(r["min_K"],100*(x[0]-y[1])/48)
        equal(r["max_K"],100*(x[1]-y[0])/48)
    for r in read(OUT/"order-stops.csv"):
        o,l,p,field = r["order"],r["system"],r["policy"],r["field"]
        policies = ["baseline","only_"+field,"without_"+field,"all"]
        ok = set.intersection(*(complete[key] for key in product(("BA","BB"),[l],policies)))
        if r["temp"]!="all":
            ok = {k for k in ok if k[1]==r["temp"]}
        check(len(ok)==int(r["n"]),r)
        for slot in product(CELLS,"JE",("checked","ready")):
            equal(r["_".join(slot)],sum(raw[o,l,p,k][slot]=="S" for k in ok))
        for col,v in zip((*CELLS,"K"),values(o,l,p,ok)):
            equal(r[col],v)
    gaps = list(read(OUT/"order-gap.csv"))
    check(len(gaps)==24,len(gaps))
    for r in gaps:
        l,field = r["system"],r["field"]
        policies = ["baseline","only_"+field,"without_"+field,"all"]
        ok = set.intersection(*(complete[key] for key in product(("BA","BB"),[l],policies)))
        check(len(ok)==int(r["n"]),r)
        for name,pa,pb in [("add",policies[1],policies[0]),("remove",policies[2],policies[3])]:
            estimates = [values(o,l,pa,ok)[-1]-values(o,l,pb,ok)[-1] for o in ("BA","BB")]
            equal(r["BA_"+name],estimates[0])
            equal(r["BB_"+name],estimates[1])
            equal(r["gap_"+name],estimates[1]-estimates[0])
    check(effects==912,effects)
    print("Verified 159,744 slots, 9,984 profiles, all",effects,"matched effects and their primary bounds.")


if __name__=="__main__":
    main()
