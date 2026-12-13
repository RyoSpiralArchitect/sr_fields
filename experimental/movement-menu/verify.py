"""Independent reconstruction from final digits. No project module imports."""
from collections import Counter
from itertools import product
from pathlib import Path
import csv
import math
import re

ROOT = Path(__file__).resolve().parent / "results"
OUT = ROOT / "analysis"
AXES = "HLMQ"
ORDERS = ("AA","AB","BA","BB")
CELLS = list(map("".join,product("JE",repeat=4)))
FIELDS = [x+"_"+i+"_"+t for x in CELLS for i in "JE" for t in ("checked","ready")]


def read(path):
    with path.open(newline="",encoding="utf8") as f:
        yield from csv.DictReader(f)


def check(ok, *info):
    if not ok:
        raise ValueError(info)


def compare(raw, expected):
    check(math.isclose(float(raw),expected,abs_tol=0.00000051),raw,expected)


def load():
    blocks = {}
    for k in range(1,5):
        for r in read(ROOT / f"seed{k}" / "observations.csv"):
            o = r["arm"]+r["second"]
            block = blocks.setdefault((o,r["policy"],r["temperature"],r["seed"]),{})
            code = "".join(r[x][0].upper() for x in ("history","first_menu","last_menu","question","insert"))
            field = code[:4]+"_"+code[4]+"_"+r["condition"]
            check(field not in block,r["id"])
            v = ""
            if r["status"] == "completed":
                raw = r["text"].strip()
                check(re.fullmatch("[1-7]",raw),r["id"])
                menu = (["SB","B"] if o[1]=="A" else ["B","SB"])+["R","SF","L","S","F"]
                v = menu[int(raw)-1]
            block[field] = v
    check(len(blocks)==1536 and all(sorted(b)==sorted(FIELDS) for b in blocks.values()),"inventory")
    seen = set()
    for r in read(OUT/"blocks.csv"):
        k = r["order"],r["policy"],r["temp"],r["seed"]
        check(k not in seen and all(r[f]==v for f,v in blocks[k].items()),k)
        check(int(r["complete"])==int(all(blocks[k].values())),k)
        seen.add(k)
    check(seen==set(blocks),"coverage")
    return blocks


def effects(d):
    def change(axes, subset=CELLS):
        def side(v):
            cells = [x for x in subset if all(x[AXES.index(a)]==v for a in axes)]
            return sum(d[x] for x in cells)/len(cells)
        return side("E")-side("J")
    results = {s:change(s) for s in ["H","L","M","Q","LM","MQ","HLMQ"]}
    for a,b in ("MQ","QM"):
        for v in "JE":
            results[f"{a}_at_{b}{v}"] = change(a,[x for x in CELLS if x[AXES.index(b)]==v])
    results["M_minus_Q"] = results["M"] - results["Q"]
    results["MxQ"] = results["Q_at_ME"] - results["Q_at_MJ"]
    return results


def main():
    blocks = load()
    full = {k:b for k,b in blocks.items() if all(b.values())}
    paired = {k for k in full if all((o,*k[1:]) in full for o in ORDERS)}
    rows = list(read(OUT/"effects.csv"))
    gaps = list(read(OUT/"gaps.csv"))
    results = {}
    for o in ORDERS:
        for scope, selected in [("order",full),("matched",paired)]:
            sample = [full[k] for k in selected if k[0]==o]
            n = len(sample)
            rates = {f:100*sum(b[f]=="S" for b in sample)/n for f in FIELDS}
            d = {i:{x:rates[x+"_"+i+"_checked"]-rates[x+"_"+i+"_ready"] for x in CELLS} for i in "JE"}
            for r in gaps:
                if (r["scope"],r["group"]) == (scope,o):
                    compare(r["gap"],d[r["insert"]][r["cell"]])
            j,e = [effects(d[i]) for i in "JE"]
            group = [r for r in rows if (r["scope"],r["group"]) == (scope,o)]
            check(len(group)==len(j),o)
            for r in group:
                k = r["term"]
                check(int(r["n"])==n,scope,o)
                compare(r["D_J"],j[k])
                compare(r["D_E"],e[k])
                compare(r["R"],e[k]-j[k])
                if scope=="order":
                    results[o,k] = e[k]-j[k]
    for r in read(OUT/"resampling.csv"):
        o,k = r["order"],r["term"]
        if k=="abs_M_minus_abs_Q":
            v = abs(results[o,"M"])-abs(results[o,"Q"])
        elif k=="LM_minus_Q":
            v = results[o,"LM"]-results[o,"Q"]
        else:
            v = results[o,k]
        compare(r["R"],v)
    paths = list(read(OUT/"paths.csv"))
    for o in ORDERS:
        total = sum(float(r["R"]) for r in paths if r["scope"]=="order" and r["group"]==o)
        check(abs(total-results[o,"HLMQ"])<0.000003,"path sum",o)
    for r in read(OUT/"actions.csv"):
        key = "_".join([r["cell"],r["insert"],r["sentence"]])
        ct = Counter(b[key] for k,b in blocks.items() if k[0]==r["order"])
        for col in ("R","L","S","F","SF","B","SB"):
            check(int(r[col])==ct[col],col,key)
    print("Verified 98,304 slots, pooled and matched effects, action counts, path sums and resampling targets.")
    print(Counter(k[0] for k in full),"matched",len(paired)//4)


if __name__ == "__main__":
    main()
