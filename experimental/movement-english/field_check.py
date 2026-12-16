"""Exploratory matched differences between Field bundles across languages."""
from collections import defaultdict
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as a


def run():
    output=[]
    cells=[]
    for wave in ("first","next","sentences"):
        data=a.both("core",wave)
        matched=defaultdict(dict)
        for k in a.common_ids(data):
            r=data["en"][k]
            if wave=="next" and r["task"]!="fixed":
                continue
            condition=r.get("condition") or r.get("path") or r["task"]
            order=r["arm"]+r.get("second","")
            for l in a.LANGS:
                matched[condition,order,r["temperature"],r["seed"]][l,r["policy"]]=a.code(data[l][k])
        groups=defaultdict(list)
        for (condition,o,t,seed),d in matched.items():
            if len(d)==4:
                for f,g in [("all","both"),("menu",o),("temperature",t),("cell",o+"_"+t)]:
                    groups[condition,f,g].append(d)
                cells.append(dict(wave=wave,condition=condition,menu=o,temp=t,seed=seed,
                                 **{l+"_"+p:v for (l,p),v in sorted(d.items())}))
        for (name,f,g),v in sorted(groups.items()):
            row=dict(wave=wave,condition=name,factor=f,group=g,n=len(v))
            diff=[]
            for l in a.LANGS:
                s=a.switches([(d[l,"baseline"],d[l,"all"]) for d in v],"S")
                for k in ("before","after","gain","loss","delta_pp"):
                    row[l+"_"+k]=s[k]
                diff.append(s["after"]-s["before"])
            row["en_minus_ja_effect_pp"]=a.pct(diff[1]-diff[0],len(v))
            output.append(row)
    a.save("field-check",output)
    a.save("field-blocks",cells)


if __name__=="__main__":
    run()
