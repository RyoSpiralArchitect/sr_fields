"""Compare the same isolated RT slot across two separate collection waves."""
import csv
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a

f=a.f


def read(folder):
    with (folder/"blocks.csv").open(newline="") as stream:
        return {(r["seed"],r["temp"],r["policy"]):r for r in csv.DictReader(stream)
                if r["system"]=="en" and r["order"]=="BA" and r["policy"].startswith("RT_")}


def main():
    earlier=f.sequence.RESULTS/"analysis"
    rows=[]
    for arm in ("XY","YX"):
        for lang in f.LANG:
            p="RT_"+arm
            if f.system(lang,p)!=f.sequence.system(lang,p):
                raise ValueError("Changed active instructions")
    for label,folder in [("previous",earlier),("current",a.OUT)]:
        d=read(folder)
        for line in ("checked","ready"):
            slot="JE_J_"+line
            keys=[(s,t) for s,t,p in d if p=="RT_XY" and d[s,t,p][slot] and d[s,t,"RT_YX"][slot]]
            x,y=[sum(d[s,t,p][slot]=="S" for s,t in keys) for p in ("RT_XY","RT_YX")]
            rows.append(dict(wave=label,line=line,n=len(keys),XY=x,YX=y,D=a.pp(y-x,len(keys))))
    a.save("revisit",rows)
    d=read(a.OUT)
    with (a.OUT/"focused.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            if r["order"]!="BA":
                continue
            arms=a.SCOPES[r["scope"]]
            keys=[(s,t) for s,t,p in d if p=="RT_XY" and
                  all(d[s,t,"RT_"+arm]["JE_J_"+q] for arm in arms for q in ("checked","ready"))]
            if len(keys)!=int(r["n"]):
                raise ValueError("Focused denominator")
            for arm in arms:
                if int(r[arm])!=sum(d[s,t,"RT_"+arm]["JE_J_"+r["sentence"]]=="S" for s,t in keys):
                    raise ValueError("Focused stop count")


if __name__=="__main__":
    main()
