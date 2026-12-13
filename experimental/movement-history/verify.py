"""Verify derived results from positions without importing the study code."""
import csv
from collections import Counter,defaultdict
from itertools import product
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent/"results"
OUT = ROOT/"analysis"
ORDERS = ("AA","AB","BA","BB")
ARMS = ("original","reword","chat_ja","chat_en","system_ja")
LANG = ("ja","en")
LINES = ("checked","ready")


def read(p):
    with p.open(encoding="utf8",newline="") as f:
        yield from csv.DictReader(f)


def check(ok,*what):
    if not ok:
        raise ValueError(what)


def equal(x,y):
    check(math.isclose(float(x),y,abs_tol=0.00000051),x,y)


def load():
    data = defaultdict(dict)
    for n in range(1,7):
        ct = 0
        for r in read(ROOT/f"seed{n}"/"observations.csv"):
            ct += 1
            o = r["arm"]+r["second"]
            b = data[o,r["policy"],r["temperature"],int(r["seed"])]
            f = r["variant"],r["first_menu"],r["insert"],r["question"],r["condition"]
            check(f not in b,"duplicate",r["id"])
            code = ""
            if r["status"]=="completed":
                s = r["text"].strip()
                check(re.fullmatch("[1-7]",s),s)
                options = (["SB","B"] if o[1]=="A" else ["B","SB"])+["R","SF","L","S","F"]
                code = options[int(s)-1]
            b[f] = code
        check(ct==21504,n,ct)
    for name in ("blocks","number"):
        seen = set()
        for r in read(OUT/(name+".csv")):
            key = r["order"],r["policy"],r["temp"],int(r["seed"])
            check(key not in seen,key)
            seen.add(key)
            b = data[key]
            check(len(b)==(8 if name=="number" else 80),key)
            for (v,l,i,q,t),value in b.items():
                field = v+"_"+(l[0]+i[0]+"_"+q[0]).upper()+"_"+t
                check(r[field]==value,key,field)
            check(int(r["complete"])==int(all(b.values())),key)
        check(len(seen)==(768 if name=="number" else 1536),name)
    check(len(data)==2304,len(data))
    return data


def calc(sample,v,l,i):
    def gap(q):
        c,r = (sum(b[v,l,i,q,t]=="S" for b in sample) for t in LINES)
        return 100*(c-r)/len(sample)
    return gap("en")-gap("ja")


def effect(sample,v):
    jj,je,ej,ee = [calc(sample,v,l,i) for l,i in product(LANG,repeat=2)]
    return dict(JJ=jj,JE=je,EJ=ej,EE=ee,K=(je-jj)-(ee-ej))


def main():
    data = load()
    complete = {key for key,b in data.items() if all(b.values())}
    paired = {key[1:] for key in complete if all((o,*key[1:]) in complete for o in ORDERS)}
    all_effects = list(read(OUT/"effects.csv"))
    for o in ORDERS:
        keys = [k for k in data if k[0]==o]
        for scope in ("order","matched"):
            outcomes = [data[k] for k in keys if (k in complete if scope=="order" else k[1:] in paired)]
            ref = effect(outcomes,"original")
            for v in ARMS:
                r, = [row for row in all_effects if row["scope"]==scope and row["group"]==o and row["variant"]==v]
                check(int(r["n"])==len(outcomes),o,v,scope)
                values = effect(outcomes,v)
                for key,x in values.items():
                    equal(r[key],x)
                equal(r["delta_K"],values["K"]-ref["K"])
                check(int(r["retained"])==int(values["JJ"]<0<values["JE"] and values["EE"]<0<values["EJ"]),r)
        subset = []
        for key in keys:
            base = {f:y for f,y in data[key].items() if f[0]=="original"}
            bare = data["-"+o[1],*key[1:]]
            if all(base.values()) and all(bare.values()):
                subset.append(base|bare)
        for i in LANG:
            d, = [r for r in read(OUT/"deletion.csv")
                  if r["scope"]=="order" and r["group"]==o and r["insert"]==i[0].upper()]
            check(len(subset)==int(d["n"]),o)
            num = calc(subset,"number","-",i)
            equal(d["number"],num)
            for l in LANG:
                v = calc(subset,"original",l,i)
                equal(d["original_"+l[0].upper()],v)
                equal(d["vs_"+l[0].upper()],num-v)
    print("Verified all 129,024 decodings, four-order and primary effects, counts and deletion contrasts.")
    print("Complete by order",Counter(k[0] for k in complete),"all four",len(paired))


if __name__=="__main__":
    main()
