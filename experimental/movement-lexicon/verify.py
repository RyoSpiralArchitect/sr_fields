"""Verify published results directly from digits, independently of analyze.py."""
import csv,math
from collections import Counter,defaultdict
from pathlib import Path
from itertools import combinations,product
from statistics import mean

BASE=Path(__file__).resolve().parent
OUT=BASE/"results"/"analysis"
NAMES=("HeartField","EmotionField","StoneField","VelnField")
WAVES=("early","middle","late")
ALL=set(product(WAVES,NAMES))


def read(path):
    with path.open(newline="") as s:
        yield from csv.DictReader(s)


def table(name):
    return read(OUT/(name+".csv"))


def key(r):
    return tuple(r[c] for c in ("system","line","menu","insert","position"))


def require(cond,msg):
    if not cond:
        raise ValueError(msg)


def eq(a,b):
    require(math.isclose(float(a),b,abs_tol=0.00000051),(a,b))


def digit(r):
    if r["status"]!="completed":
        return ""
    v=r["text"].strip()
    require(len(v)==1 and v in "1234567" and r["position"]==v,r["id"])
    return v


def verify():
    slots=defaultdict(dict)
    prior={}
    for w,i in product((*WAVES,"previous"),"1234"):
        folder=BASE.parent/"movement-names" if w=="previous" else BASE
        panel=("main" if w=="previous" else w)+i
        for r in read(folder/"results"/panel/"observations.csv"):
            if w=="previous" and (r["policy"] not in ("HC_XY_true","HC_YX_true")
                                  or r["first_menu"]!="ja" or r["question"]!="ja"):
                continue
            require(r["first_menu"]==r["question"]=="ja",r["id"])
            _,d,m=r["policy"].split("_")
            c=r["system"],r["condition"],r["arm"]+r["second"],r["insert"],d
            k=c,r["seed"],r["temperature"]
            if w=="previous":
                require(k not in prior,k)
                prior[k]=digit(r)
            else:
                require((w,m) not in slots[k],k)
                slots[k][w,m]=digit(r)
    require(len(slots)==3072 and slots.keys()==prior.keys(),"Coverage")
    groups=defaultdict(list)
    for k,d in slots.items():
        require(d.keys()==ALL,k)
        if all(d.values()):
            groups[k[0]].append(k)
    require(len(groups)==64,"Contexts")
    for r in table("paths"):
        k=key(r),r["seed"],r["temp"]
        require(r["previous"]==prior[k] and int(r["matched"])==int(k in groups[k[0]]),k)
        for w,m in ALL:
            require(r[w+"_"+m]==slots[k][w,m],k)
    for r in table("history"):
        c=key(r)
        ok=[k for k in prior if k[0]==c and prior[k] and all(slots[k][w,NAMES[0]] for w in WAVES)]
        eq(r["n"],len(ok))
        eq(r["previous"],sum(prior[k]=="6" for k in ok))
        for w in WAVES:
            eq(r[w],sum(slots[k][w,NAMES[0]]=="6" for k in ok))
    for r in table("contexts"):
        ok=groups[key(r)]
        n=sum(slots[k][r["wave"],r["name"]]=="6" for k in ok)
        eq(r["n"],len(ok))
        eq(r["stops"],n)
        eq(r["rate"],100*n/len(ok))
    for r in table("transitions"):
        ok=groups[key(r)]
        d=Counter((slots[k][r["start"],r["name"]]=="6",slots[k][r["end"],r["name"]]=="6") for k in ok)
        for field,p in zip(("gained","lost","stayed","other"),[(0,1),(1,0),(1,1),(0,0)]):
            eq(r[field],d[p])
    print("Checked 36,864 scheduled replies, 3,072 prior paths and paired counts.")
    rates={}
    for c,g in groups.items():
        for temp in (None,"0","0.4","0.8","1.2"):
            ok=[k for k in g if temp is None or k[2]==temp]
            for w,m in ALL:
                rates[c,temp,w,m]=100*sum(slots[k][w,m]=="6" for k in ok)/len(ok)
    def select(r):
        sub=r["subset"]
        temp=sub[5:] if sub.startswith("temp_") else None
        return [c for c in groups if c[:2]==(r["system"],r["line"]) and
                (temp is not None or sub=="full" or sub in c[2:])],temp
    for r in table("summary"):
        cs,t=select(r)
        ws=WAVES if r["wave"]=="mean" else [r["wave"]]
        m=r["name"]
        eq(r["contexts"],len(cs))
        eq(r["settings"],sum(sum(t is None or k[2]==t for k in groups[c]) for c in cs))
        diff=[rates[c,t,w,m]-rates[c,t,w,NAMES[0]] for c,w in product(cs,ws)]
        eq(r["rate"],mean(rates[c,t,w,m] for c,w in product(cs,ws)))
        eq(r["signed"],mean(diff))
        eq(r["distance"],mean(map(abs,diff)))
        if r["wave"]=="mean":
            eq(r["drift"],mean(abs(rates[c,t,x,m]-rates[c,t,y,m])
                               for c in cs for x,y in combinations(ws,2)))
    for r in table("pairwise"):
        cs,t=select(r)
        def gap(c,w):
            return rates[c,t,w,r["left"]]-rates[c,t,w,r["right"]]
        eq(r["within"],mean(abs(gap(c,w)) for c in cs for w in WAVES))
        eq(r["averaged"],mean(abs(mean(gap(c,w) for w in WAVES)) for c in cs))
        eq(r["shift"],mean(abs(gap(c,w)-gap(c,v)) for c in cs for w,v in combinations(WAVES,2)))
        eq(r["positive"],sum(all(gap(c,w)>0 for w in WAVES) for c in cs))
        eq(r["negative"],sum(all(gap(c,w)<0 for w in WAVES) for c in cs))
    for r in table("influence"):
        c=key(r)
        def diff(c,w,m):
            return abs(rates[c,None,w,m]-rates[c,None,w,"HeartField"])
        def delta(c,w):
            return diff(c,w,"StoneField")-diff(c,w,"EmotionField")
        for w in WAVES:
            eq(r[w],delta(c,w))
        eq(r["delta"],mean(delta(c,w) for w in WAVES))
        eq(r["omit"],mean(delta(k,w) for k in groups if c[:2]==k[:2] and k!=c for w in WAVES))
        for m in NAMES[1:]:
            eq(r[m],mean(diff(c,w,m) for w in WAVES))
    for r in table("checks"):
        cs,t=select(r)
        estimates=[]
        for w in WAVES:
            def distance(name):
                return mean(abs(rates[c,t,w,name]-rates[c,t,w,"HeartField"]) for c in cs)
            estimates.append(distance("StoneField")-distance("EmotionField"))
            eq(r[w],estimates[-1])
        eq(r["delta"],mean(estimates))
        fields=(*WAVES,"seed_low","seed_high","first","last","omit_low","omit_high")
        eq(r["directional"],int(all(float(r[k])*mean(estimates)>0 for k in fields)))
        bounds=[]
        for c,w in product(cs,WAVES):
            limits=[]
            for name in NAMES[:3]:
                stops=Counter(d[w,name] for k,d in slots.items() if k[0]==c)
                limits.append(range(stops["6"],stops["6"]+stops[""]+1))
            values=[100*(abs(s-h)-abs(e-h))/48 for h,e,s in product(*limits)]
            bounds.append((min(values),max(values)))
        eq(r["bound_low"],mean(x for x,y in bounds))
        eq(r["bound_high"],mean(y for x,y in bounds))
    print("Checked all summary rates, distances, temporal changes, primary estimates and missing bounds.")


if __name__=="__main__":
    verify()
