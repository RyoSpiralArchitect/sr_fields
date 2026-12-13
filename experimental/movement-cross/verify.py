"""Independent digit-level check of the study's public observations and tables."""
import csv
import itertools
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
OUT=HERE/"results"/"analysis"
LANGS=[''.join(x) for x in itertools.product("JE",repeat=3)]
ORDERS=["AA","AB","BA","BB"]


def read(path):
    with path.open(encoding="utf-8",newline="") as f:
        return list(csv.DictReader(f))


def pooled(name):
    return [r for r in read(OUT/(name+".csv")) if r["scope"]=="all"]


def require(condition,*context):
    if not condition:
        raise ValueError(context)


def compare(cell,value):
    require(abs(float(cell)-value)<=0.0000051,cell,value)


def check():
    rows={}
    for n in range(1,5):
        obs=read(OUT.parent/("seed"+str(n))/"observations.csv")
        require(len(obs)==24576,n)
        for r in obs:
            order=r["arm"]+r["second"]
            key=r["policy"],r["temperature"],r["seed"],order
            digit=r["text"].strip()
            code=""
            if r["status"]=="completed":
                require(re.fullmatch("[1-7]",digit),r["id"])
                options=(["SB","B"] if order[1]=="A" else ["B","SB"])+["R","SF","L","S","F"]
                code=options[int(digit)-1]
            cell="".join(dict(ja="J",en="E").get(r[k],"-") for k in ("user","system","insert"))
            field=cell+("_old_" if r["kind"]=="bridge" else "_")+r["condition"]
            block=rows.setdefault(key,{})
            require(field not in block,key,field)
            block[field]=code
    require(len(rows)==2048 and all(len(b)==48 for b in rows.values()),"block totals")
    table=read(OUT/"blocks.csv")
    require(len(table)==len(rows),"block count")
    primary=[x+"_"+t for x in LANGS for t in ("checked","ready")]
    complete={k:b for k,b in rows.items() if all(b[f] for f in primary)}
    for r in table:
        key=tuple(r[f] for f in ("policy","temp","seed","order"))
        require(all(r[f]==v for f,v in rows[key].items()),key)
        require(int(r["complete"])==int(key in complete),key)
    for r in pooled("rates"):
        values=[b[r["cell"]+"_"+r["condition"]] for b in rows.values()]
        require(int(r["n"])==len(values)-values.count(""),r)
        for label in ("R","L","S","F","SF","SB","B"):
            require(int(r[label])==values.count(label),r,label)
    gaps={}
    for r in pooled("gaps"):
        x=r["cell"]
        n=len(complete)
        counts=[sum(b[x+"_"+t]=="S" for b in complete.values()) for t in ("checked","ready")]
        require([int(r[k]) for k in ("n","checked_S","ready_S")]==[n,*counts],x)
        gaps[x]=100*(counts[0]-counts[1])/n
        compare(r["gap_pp"],gaps[x])
    for r in pooled("factorial"):
        d=gaps.copy()
        for letter in r["term"]:
            i="UFI".index(letter)
            d={x:d[x[:i]+"E"+x[i+1:]]-v for x,v in d.items() if x[i]=="J"}
        compare(r["estimate_pp"],sum(d.values())/len(d))
    sets={k[:3] for k in rows}
    for r in pooled("matched-orders"):
        terms=r["measure"].split("_minus_")
        eligible=[k for k in sets if all(rows[k+(o,)][x+"_"+t] for o in ORDERS for x in LANGS for t in terms)]
        require(len(eligible)==int(r["n"]),r)
        for o in ORDERS:
            values=[sum(rows[k+(o,)][r["cell"]+"_"+t]=="S" for k in eligible) for t in terms]
            compare(r[o],100*(values[0]-sum(values[1:]))/len(eligible))
    print("Verified 98,304 decodings, rates, primary contrasts and order matches.",len(complete),"complete.")


if __name__=="__main__":
    check()
