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
        check(n==15360,n)
    seen = set()
    for r in read(OUT/"blocks.csv"):
        k = (r["order"],r["system"],r["policy"],(int(r["seed"]),r["temp"]))
        b = blocks[k]
        check(k not in seen and len(b)==16 and all(r["_".join(x)]==v for x,v in b.items()),k)
        check(int(r["complete"])==int(all(b.values())),k)
        seen.add(k)
    check(len(blocks)==3840 and seen==set(blocks),"Block set")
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
    pairs = json.loads((ROOT.parent/"design-lock.json").read_text())["pairs"]
    seen = set()
    results = {}
    counts = {}
    for r in read(OUT/"effects.csv"):
        o,l,code,scope = [r[x] for x in ("order","system","pair","scope")]
        key = o,l,code,scope
        check(key not in seen,key)
        seen.add(key)
        x,y = pairs[code]
        policies = ("baseline","only_"+x,"only_"+y,code)
        orders = {"single_order":[o],"four_orders":ORDERS,"languages":[o]}.get(scope,["BA","BB"])
        languages = LANG if scope=="languages" else [l]
        keys = set.intersection(*(complete[k] for k in product(orders,languages,policies)))
        if scope in ("first","last"):
            keys = {k for k in keys if (k[0]<=137006)==(scope=="first")}
        if scope.startswith("temp_"):
            keys = {k for k in keys if k[1]==scope[5:]}
        check(len(keys)==int(r["n"]),key)
        if not keys:
            check(r["I"]=="",key)
            continue
        vv = [values(o,l,p,keys) for p in policies]
        for col,v in zip(("common","x","y","both"),vv):
            check(int(r[col+"_match"])==int(v[0]<0<v[1] and v[3]<0<v[2]),key)
        base,a,b,both = [v[-1] for v in vv]
        expected = a+b-base
        for name,value in dict(common=base,only_x=a,only_y=b,both=both,
                               add_x=a-base,add_y=b-base,predicted_K=expected,
                               predicted_change=expected-base,observed_change=both-base,
                               I=both-expected).items():
            equal(r[name],value)
        clipped = {}
        low,high = 0,0
        for slot in product(CELLS,("J","E"),("checked","ready")):
            c0,c1,c2,c3 = [sum(raw[o,l,p,k][slot]=="S" for k in keys) for p in policies]
            target = c1+c2-c0
            low += target<0
            high += target>len(keys)
            clipped[slot] = min(len(keys),max(target,0))
        def predicted_gap(c,q):
            return clipped[c,q,"checked"]-clipped[c,q,"ready"]
        jj,je,ej,ee = [predicted_gap(c,"E")-predicted_gap(c,"J") for c in CELLS]
        equal(r["clipped_I"],both-100*(je+ej-jj-ee)/len(keys))
        check((low,high)==(int(r["below_zero"]),int(r["above_one"])),key)
        for j,c in enumerate(CELLS):
            equal(r["I_"+c],vv[0][j]+vv[3][j]-vv[1][j]-vv[2][j])
        if scope=="BA_BB":
            for slot in product(CELLS,("J","E"),("checked","ready")):
                counts[o,l,code,slot] = [sum(raw[o,l,p,k][slot]=="S" for k in keys)
                                          for p in policies]
        results[key] = (len(keys),both-expected)
    check(len(seen)==156,len(seen))
    components = defaultdict(float)
    for r in read(OUT/"components.csv"):
        l,code = r["system"],r["pair"]
        slot = r["cell"],r["question"],r["sentence"]
        n = int(r["n"])
        vals = []
        for o in ("BA","BB"):
            check(n==results[o,l,code,"BA_BB"][0],r)
            v = counts[o,l,code,slot]
            check(v==[int(r[o+"_"+c]) for c in ("common","x","y","both")],r)
            vals.append((v[0]+v[3]-v[1]-v[2])*100/n)
            equal(r[o+"_rate_I"],vals[-1])
        weight = 1 if ((slot[0] in ("JE","EJ")) == ((slot[1]=="E") == (slot[2]=="checked"))) else -1
        equal(r["gap_term"],weight*(vals[1]-vals[0]))
        components[l,code] += float(r["gap_term"])
    for r in read(OUT/"order-gap.csv"):
        l,code = r["system"],r["pair"]
        for scope,name in [("BA_BB","I"),("first","first"),("last","last")]:
            a,b = (results[o,l,code,scope][1] for o in ("BA","BB"))
            equal(r[name],b-a)
            if name=="I":
                equal(r["BA"],a)
                equal(r["BB"],b)
                check(abs(components[l,code]-(b-a))<0.00001,r)
        x,y = pairs[code]
        def extreme(maximize):
            total = 0
            for order,w in (("BB",1),("BA",-1)):
                for p,m in (("baseline",1),("only_"+x,-1),("only_"+y,-1),(code,1)):
                    index = int((w*m>0)==maximize)
                    total += w*m*bounds[order,l,p][index]
            return total*100/48
        equal(r["missing_low"],extreme(False))
        equal(r["missing_high"],extreme(True))
    for r in read(OUT/"context.csv"):
        l,code = r["system"],r["pair"]
        x,y = pairs[code]
        policies = ("baseline","only_"+x,"only_"+y,code)
        groups = ([("BA","ja"),("BB","ja"),("BA","en"),("BB","en")]
                  if l=="both" else [(o,l) for o in ORDERS])
        keys = set.intersection(*(complete[o,lang,p] for o,lang in groups for p in policies))
        check(len(keys)==int(r["n"]),r)
        if keys:
            z = []
            for o,lang in groups:
                c,a,b,p = (values(o,lang,p,keys)[-1] for p in policies)
                z.append(p-(a+b-c))
            equal(r["left"],z[1]-z[0])
            equal(r["right"],z[3]-z[2])
            equal(r["I"],(z[3]-z[2])-(z[1]-z[0]))
    print("Checked digits, profiles, 156 comparisons, order gaps, components and bounds.")


if __name__=="__main__":
    main()
