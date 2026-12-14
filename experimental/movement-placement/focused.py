"""Additional slot-level diagnostics for the previous RT example.

Match just the two statements in each setting. Preserve all other slots
in the primary analysis. No new provider calls.
"""
import csv
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


def run(data):
    rows=[]
    for o in a.ORDERS:
        for line in ("checked","ready"):
            keys=[("JE","J",l) for l in ("checked","ready")]
            ix=[a.SLOTS.index(k) for k in keys]
            policies=["RT_"+arm for arm in a.f.ARMS]
            raw={(s,t,p):data[o,"en",s,t,p] for s,t in a.SETTINGS for p in policies}
            j=ix[int(line=="ready")]
            for scope,arms in a.SCOPES.items():
                ok=[(s,t) for s,t in a.SETTINGS if all(raw[s,t,"RT_"+arm][i] for arm in arms for i in ix)]
                c={arm:sum(raw[s,t,"RT_"+arm][j]=="S" for s,t in ok) for arm in arms}
                for name,coef in a.CONTRASTS.items():
                    if not coef.keys()<=c.keys():
                        continue
                    stats=a.diagnosis(data,"RT","en",[(o,1)],ok,name,slot=j)
                    if stats["estimate"]!=a.pp(a.value(c,name),len(ok)):
                        raise ValueError("Rate mismatch")
                    rows.append(dict(order=o,scope=scope,sentence=line,**stats,
                                     **{arm:c.get(arm,"") for arm in a.f.ARMS}))
    return rows


if __name__=="__main__":
    with (a.OUT/"blocks.csv").open(newline="") as f:
        blocks={(r["order"],r["system"],int(r["seed"]),r["temp"],r["policy"]):
                tuple(r["_".join(k)] for k in a.SLOTS) for r in csv.DictReader(f)}
    a.save("focused",run(blocks))
