"""Exploratory comparisons within a first action, after the primary tables."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


def overlap(data):
    settings = defaultdict(dict)
    for r in data:
        if a.cohort(r)=="free":
            settings[a.block(r),r["arm"],r["second"]][r["path"]] = r
    contrasts = [("direct","delayed"),("delayed","announced"),("digit_reason","reason_digit"),
                 ("delayed","digit_reason"),("delayed","reason_digit")]
    groups = defaultdict(list)
    for ((p,t,seed),arm,b),rows in settings.items():
        for x,y in contrasts:
            if x not in rows or y not in rows:
                continue
            u, v = rows[x],rows[y]
            for i in ["all"] + ([a.ACTIONS[u["initial"]]] if u["initial"]==v["initial"] else []):
                groups["same" if arm==b else "swap",x,y,i].append((u["item"],v["item"]))
    a.save("overlap",[dict(order=k,before=x,after=y,initial=i,**a.compare(pairs))
                      for (k,x,y,i),pairs in sorted(groups.items())])


def sequences(data):
    sets = defaultdict(list)
    for r in data:
        kind = "same" if r["second"]==r["arm"] else "swap"
        for p in ["both",r["policy"]]:
            sets[a.cohort(r),kind,r["path"],p].append((r["initial"],r["item"]))
    out = []
    for (sample,kind,path,p), pairs in sorted(sets.items()):
        initial = a.counts(x for x,y in pairs)
        stopped = a.counts(y for x,y in pairs if x=="4")
        advanced = a.counts(y for x,y in pairs if x=="3")
        out.append(dict(sample=sample,order=kind,path=path,policy=p,n=len(pairs),
                        S=initial["S"],S_F=stopped["F"],S_S=stopped["S"],S_SF=stopped["SF"],
                        S_B=stopped["B"],S_SB=stopped["SB"],S_R=stopped["R"],S_L=stopped["L"],
                        F=initial["F"],F_F=advanced["F"],F_S=advanced["S"],
                        repeated=sum(x==y for x,y in pairs),
                        any_plain_F=sum("3" in (x,y) for x,y in pairs)))
    a.save("sequences",out)


if __name__=="__main__":
    a.s.configure()
    rows = a.completed("next")
    overlap(rows)
    sequences(rows)
