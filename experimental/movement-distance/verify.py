"""Independent checks from exported digits without importing the analysis code."""
import csv,json,math
from itertools import permutations,combinations,product
from collections import Counter,defaultdict
from pathlib import Path
from statistics import mean,correlation

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"results"/"analysis"
WORDS=("Heart","Emotion","Feeling","Mind","Body","Hand","Stone","Metal","Veln")
TIMES=("early","middle","late")
EDGES=list(combinations(WORDS,2))


def read(file):
    with file.open(newline="") as s:
        yield from csv.DictReader(s)


def table(name):
    return read(OUT/(name+".csv"))


def check(ok,details):
    if not ok:
        raise ValueError(details)


def eq(x,y):
    check(math.isclose(float(x),y,abs_tol=1.1e-9,rel_tol=0),(x,y))


def context(r):
    return tuple(r[k] for k in ("system","line","menu","insert","position"))


def inventory():
    d=defaultdict(dict)
    old=defaultdict(dict)
    for dest,folder in ((d,ROOT),(old,ROOT.parent/"movement-lexicon")):
        for w,i in product(TIMES,"1234"):
            for r in read(folder/"results"/(w+i)/"observations.csv"):
                check(r["question"]==r["first_menu"]=="ja",r["id"])
                pair,pos,name=r["policy"].split("_")
                c=r["system"],r["condition"],r["arm"]+r["second"],r["insert"],pos
                key=w,name[:-5]
                block=dest[c,r["seed"],r["temperature"]]
                check(key not in block,r["id"])
                v=""
                if r["status"]=="completed":
                    v=r["text"].strip()
                    check(len(v)==1 and v in "1234567" and v==r["position"],r["id"])
                block[key]=v
    check(d.keys()==old.keys() and len(d)==3072,"Inventory")
    good=defaultdict(list)
    for k,b in d.items():
        check(b.keys()==set(product(TIMES,WORDS)) and len(old[k])==12,k)
        if all(b.values()):
            good[k[0]].append(k)
    check(len(good)==64,"Contexts")
    seen=set()
    for r in table("paths"):
        k=context(r),r["seed"],r["temp"]
        check(k not in seen,k)
        seen.add(k)
        eq(r["matched"],int(k in good[k[0]]))
        for (w,m),v in d[k].items():
            check(r[w+"_"+m]==v,k)
    check(seen==d.keys(),"Paths")
    for r in table("history"):
        m=r["name"]
        keys=[k for k in d if k[0]==context(r) and all(z[k][w,m] for z in (old,d) for w in TIMES)]
        eq(r["n"],len(keys))
        for w in TIMES:
            eq(r[w],sum(d[k][w,m]=="6" for k in keys))
            eq(r["prior_"+w],sum(old[k][w,m]=="6" for k in keys))
    for r in table("returns"):
        m=r["name"]
        keys=[k for k in d if k[0]==context(r) and (r["temp"]=="all" or r["temp"]==k[2])
              and all(z[k][w,m] for z in (old,d) for w in TIMES)]
        eq(r["n"],len(keys))
        prev,now=({k for k in keys if [z[k][w,m] for w in TIMES]==list("676")} for z in (old,d))
        eq(r["prior"],len(prev))
        eq(r["current"],len(now))
        eq(r["both"],len(prev & now))
    print("Reconciled current and historical paths.")
    return d,good


def rank(seq):
    return [sum((v>u)-(v<u) for u in seq) for v in seq]


def test_stat(x,y):
    return correlation(rank(x),rank(y))


def exact(sem,behavior,anchor=False):
    # Permute the semantic matrix, evaluating centered rank products.
    words=WORDS[:8]
    edges=list(combinations(words,2))
    if anchor:
        edges=edges[:7]
    lookup={}
    for (x,y),n in zip(edges,rank(sem)):
        lookup[x,y]=lookup[y,x]=n
    b=rank(behavior)
    def stat(order):
        p=dict(zip(words,order))
        return abs(sum(lookup[p[x],p[y]]*r for (x,y),r in zip(edges,b)))
    baseline=stat(words)
    perms=(("Heart",)+p for p in permutations(words[1:])) if anchor else permutations(words)
    return sum(stat(p)>=baseline for p in perms)/math.factorial(7 if anchor else 8)


def check_headlines(tests, source, p_values):
    """Match the four rows to independently checked full-panel results."""
    expected = set(product(("ja", "en"), ("ready", "checked")))
    check(set(source) == set(p_values) == expected, "Missing reference tests")
    indexed = {}
    for r in tests:
        key = r["system"], r["line"]
        check(key in expected and key not in indexed, ("Unexpected or repeated headline", key))
        for column, value in source[key].items():
            check(r[column] == value, ("Headline differs from correlations", key, column))
        eq(r["p"], p_values[key])
        if r["line"] == "checked":
            check(r["adjusted"] == r["stable"] == "", ("Exploratory flags", key))
        indexed[key] = r
    check(set(indexed) == expected, "Incomplete headline coverage")
    primary = sorted((k for k in expected if k[1] == "ready"), key=p_values.get)
    running = 0
    for i, key in enumerate(primary):
        r = indexed[key]
        running = max(running, min(1, (len(primary) - i) * p_values[key]))
        eq(r["adjusted"], running)
        fields = (*TIMES, "seed_low", "seed_high", "first", "last", "omit_min", "omit_max")
        eq(r["stable"], int(running <= .05 and all(
            r[k] and float(r[k])*float(r["rho"]) > 0 for k in fields)))


def verify():
    d,good=inventory()
    dist={(r["a"],r["b"]):r for r in json.loads((ROOT/"distances.json").read_text())["pairs"]}
    groups={}
    for c in good:
        for temp in (None,"0","0.4","0.8","1.2"):
            keys=[k for k in good[c] if temp is None or k[2]==temp]
            for w,m in product(TIMES,WORDS):
                groups[c,temp,w,m]=Counter(d[k][w,m] for k in keys)
    for r in table("contexts"):
        ct=groups[context(r),None,r["wave"],r["name"]]
        eq(r["n"],ct.total())
        eq(r["stops"],ct["6"])
        for i in "1234567":
            eq(r["digit_"+i],ct[i])
    results=defaultdict(dict)
    for r in table("pairs"):
        sub=r["subset"]
        temp=sub[5:] if sub.startswith("temp_") else None
        cs=[c for c in good if c[:2]==(r["system"],r["line"])
            and (temp or sub=="full" or sub in c[2:])]
        a,b=r["a"],r["b"]
        eq(r["word"],dist[a,b]["word"])
        eq(r["literal"],dist[a,b]["literal"])
        eq(r["series"],WORDS.index(b)-WORDS.index(a))
        gaps,variation=[],[]
        waves={}
        for w in TIMES:
            local=[]
            for c in cs:
                x,y=(groups[c,temp,w,name] for name in (a,b))
                size=x.total()
                check(size and size==y.total(),c)
                local.append(abs(x["6"]-y["6"])/size)
                variation.append((x-y).total()/size)
            waves[w]=round(mean(local),12)
            eq(r[w],mean(local)*100)
            gaps.extend(local)
        eq(r["stop"],100*mean(gaps))
        eq(r["tv"],100*mean(variation))
        results[r["system"],r["line"],sub][a,b]=dict(r,stop=round(mean(gaps),12),tv=round(mean(variation),12),**waves)
    check(len(results)==52,"Subsets")
    print("Verified complete-case matching, 1,872 stop and seven-action distances.")
    source,p_values={},{}
    for r in table("correlations"):
        rows=results[r["system"],r["line"],r["subset"]]
        pairs={"real":list(combinations(WORDS[:8],2)),"nine":EDGES,"heart":EDGES[:7],"heart8":EDGES[:8]}[r["scope"]]
        x=[float(rows[k][r["axis"]]) for k in pairs]
        for metric,col in (("stop","rho"),("tv","tv_rho"),*((w,w) for w in TIMES)):
            y=[rows[k][metric] for k in pairs]
            if len(set(y))>1:
                eq(r[col],test_stat(x,y))
            else:
                check(not r[col],r)
        if r["subset"] == "full" and r["scope"] in ("real","heart") and r["axis"] != "spelling":
            p = exact(x, [rows[k]["stop"] for k in pairs], r["scope"] == "heart")
            eq(r["p"], p)
            if r["scope"] == "real" and r["axis"] == "word":
                key = r["system"], r["line"]
                check(key not in source, ("Duplicate reference", key))
                sizes = [len(v) for c,v in good.items() if c[:2] == key]
                counts = len(sizes), sum(sizes), min(sizes), max(sizes), len(pairs)
                for col, value in zip(("contexts","n","minimum","maximum","pairs"), counts):
                    eq(r[col], value)
                source[key], p_values[key] = r, p
        else:
            check(not r["p"], ("Unexpected p value", r))
    check_headlines(table("checks"), source, p_values)
    print("Verified rank correlations, exact label permutations, Holm correction and primary flags.")


if __name__=="__main__":
    verify()
