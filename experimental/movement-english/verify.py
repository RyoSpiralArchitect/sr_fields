"""Independent offline cross-checks and a compact coverage index."""
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import compare as a


def table(name):
    with (a.OUT/(name+".csv")).open(newline="",encoding="utf8") as f:
        return list(csv.DictReader(f))


def check():
    receipts=[]
    english={}
    for folder,waves in {"core":a.c.BUDGET,**a.p.BUDGET}.items():
        for wave in waves:
            path=HERE/"results"/folder/wave
            rows=a.archive(path)
            seal=json.loads((path/"coverage.json").read_bytes())
            statuses=Counter(r["status"] for r in rows.values())
            receipts.append(dict(panel=folder,wave=wave,attempts=len(rows),valid=statuses["completed"],
                                 invalid=statuses["invalid_output"],other=len(rows)-statuses["completed"]-statuses["invalid_output"],
                                 estimated_usd=seal["estimated_usd"],unmetered_cap=seal["unmetered_cap_usd"],
                                 observations_sha256=seal["observations_sha256"]))
            english[folder,wave]=rows
    a.save("coverage",receipts)
    print("Attempts, valid, invalid, other, metered, unmetered reserve",
          [round(sum(r[k] for r in receipts),8) for k in ("attempts","valid","invalid","other","estimated_usd","unmetered_cap")])
    en=english["core","sentences"]
    ja=a.archive(a.c.ja.RESULTS/"next")
    by_id={}
    for l,d in [("ja",ja),("en",en)]:
        for k,r in d.items():
            if not a.valid(r):
                continue
            p=int(r["text"].strip())
            if str(p)!=r["position"] or r["item"]!=("7615243" if r["second"]=="A" else "6715243")[p-1]:
                raise ValueError(k)
            by_id[l,k]=p
    sets=defaultdict(dict)
    for k in en.keys() & ja.keys():
        r=en[k]
        if all((l,k) in by_id for l in a.LANGS):
            for l in a.LANGS:
                sets[r["policy"],r["temperature"],r["seed"]][l,r["arm"]+r["second"],r["condition"]]=by_id[l,k]
    for r in table("contrasts"):
        x,y=r["start"],r["end"]
        if r["menu"]!="pooled":
            continue
        pairs=[]
        for d in sets.values():
            for m in ["AA","AB","BA","BB"]:
                i,j=(d.get((r["lang"],m,c)) for c in (x,y))
                if i and j:
                    pairs.append((i,j))
        assert len(pairs)==int(r["n"])
        assert sum(y==6 for x,y in pairs)==int(r["after"])
        assert sum(x!=6 and y==6 for x,y in pairs)==int(r["gain"])
        assert sum(x==6 and y!=6 for x,y in pairs)==int(r["loss"])
    full=[d for d in sets.values() if all((l,o,x) in d for l in a.LANGS
                          for o in ("AA","AB","BA","BB") for x in ("number","action"))]
    for r in table("reversal"):
        if r["factor"]=="all":
            assert len(full)==int(r["n"])
            for term,k in [("number","before"),("action","after")]:
                assert sum(d[r["lang"],r["menu"],term]==6 for d in full)==int(r[k])
    for r in table("insertion"):
        if r["group"]=="pooled":
            assert int(r["blocks"])<=1152
    for folder in ("seven","orders"):
        src=english[folder,"narrations"]
        assert 2*len({r["text"] for r in src.values() if a.valid(r)})==len(english[folder,"readings"])
    for f in HERE.glob("*.md"):
        for link in re.findall(r'\]\(([^)]+)\)',f.read_text()):
            if not (HERE/link.split("#")[0]).exists():
                raise ValueError(link)
    print("Checked original digits, paired tables, complete sets, distinct reader inputs and local links.")


if __name__=="__main__":
    check()
