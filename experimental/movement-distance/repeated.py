"""Supplementary repetition and cross-system checks from public exports."""
from collections import Counter
import csv
from itertools import groupby
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a
o=a.o


def compare():
    with (o.OUT/"paths.csv").open(newline="") as stream:
        rows=list(csv.DictReader(stream))
    with (o.OUT/"pairs.csv").open(newline="") as stream:
        pairs=list(csv.DictReader(stream))
    seen,shifts,reliability,split=[],[],[],[]
    for lang,line in o.product(o.f.LANG,o.f.LINES):
        label=dict(system=lang,line=line)
        use=[x for x in rows if x["system"]==lang and x["line"]==line and x["matched"]=="1"]
        halves={}
        for side in (0,1):
            g=[list(group) for _,group in groupby(
                sorted((x for x in use if int(x["seed"]) in o.SEEDS[side*6:side*6+6]),
                       key=lambda x:(x["menu"],x["insert"],x["position"])),
                key=lambda x:(x["menu"],x["insert"],x["position"]))]
            if len(g)!=16:
                raise ValueError("Missing seed-half context")
            for w in a.WAVES:
                r=[[sum(x[w+"_"+m]=="6" for x in cell)/len(cell) for m in o.NAMES[:8]] for cell in g]
                halves[side,w]=[round(a.mean(abs(v[i]-v[j]) for v in r),12)
                               for i,j in a.select(o.EDGES,o.REAL)]
        for x,y in o.product(a.WAVES,repeat=2):
            split.append(dict(**label,first_six=x,last_six=y,
                              rho=a.fmt(a.corr(halves[0,x],halves[1,y]))))
        for m in o.NAMES:
            for temp in ("all",*o.TEMPS):
                cases=[x for x in use if temp=="all" or x["temp"]==temp]
                codes=["".join(x[w+"_"+m] for w in a.WAVES) for x in cases]
                n=len(codes)
                seen.append(dict(**label,name=m,temp=temp,n=n,
                                 same_digit=sum(len(set(s))==1 for s in codes),
                                 same_stop=sum(s.count("6") in (0,3) for s in codes),
                                 stop_forward_stop=codes.count("676"),
                                 forward_stop_forward=codes.count("767")))
        for scope in ("full","AA","AB","BA","BB","XY","YX","ja","en"):
            p=[x for x in pairs if x["system"]==lang and x["line"]==line and
               x["subset"]==scope and x["b"]!="Veln"]
            if len(p)!=28:
                raise ValueError("Pair coverage")
            gaps=[[round(float(x[w]),8) for x in p] for w in a.WAVES]
            for i,j in o.TIME_PAIRS:
                reliability.append(dict(**label,subset=scope,start=a.WAVES[i],end=a.WAVES[j],
                    rho=a.fmt(a.corr(gaps[i],gaps[j])),
                    mean_abs_change=a.fmt(a.mean(abs(x-y) for x,y in zip(gaps[i],gaps[j])))))
    # Match 54 outcomes per setting to compare instructions on the same rows.
    both={(x["system"],x["line"],x["menu"],x["insert"],x["position"],x["seed"],x["temp"]):x
          for x in rows if x["matched"]=="1"}
    semantic=a.select(a.predictors()["word"],o.REAL)
    for line in o.f.LINES:
        for menu in ("full","AA","AB","BA","BB"):
            keys=[k[1:] for k in both if k[0]=="ja" and k[1]==line and
                  (menu=="full" or k[2]==menu) and ("en",*k[1:]) in both]
            groups=[list(g) for _,g in groupby(sorted(keys),lambda k:k[:4])]
            if len(groups)!=(16 if menu=="full" else 4):
                raise ValueError("Cross-language coverage")
            mats={}
            for lang in o.f.LANG:
                mats[lang]=[]
                for w in a.WAVES:
                    rates=[[sum(both[lang,*k][w+"_"+m]=="6" for k in g)/len(g)
                            for m in o.NAMES[:8]] for g in groups]
                    mats[lang].append([a.mean(abs(r[i]-r[j]) for r in rates)
                                       for i,j in a.select(o.EDGES,o.REAL)])
            for t,w in enumerate((*a.WAVES,"mean")):
                x,y=[a.average(mats[l]) if w=="mean" else mats[l][t] for l in o.f.LANG]
                rho_j,rho_e=a.corr(semantic,x),a.corr(semantic,y)
                shifts.append(dict(line=line,menu=menu,wave=w,n=len(keys),minimum=min(map(len,groups)),
                                   ja=a.fmt(rho_j),en=a.fmt(rho_e),
                                   ja_minus_en=a.fmt(rho_j-rho_e if None not in (rho_j,rho_e) else None),
                                   behavior_agreement=a.fmt(a.corr([round(z,12) for z in x],y))))
    # Sensitivity to the interrupted late1 panel. Remove its labels at all three times.
    remaining=[]
    for l,line in o.product(o.f.LANG,o.f.LINES):
        cs=[c for c in o.CONTEXTS if c[:2]==(l,line)]
        data={(tuple(r[x] for x in ("system","line","menu","insert","position")),
               (int(r["seed"]),r["temp"])):tuple(r[w+"_"+m] for w,m in o.SLOTS)
              for r in rows if r["system"]==l and r["line"]==line}
        keys=[[k for k in a.joint(data,c) if k[0]>140003] for c in cs]
        gap,_=a.behavioral([a.dist(data,c,k) for c,k in zip(cs,keys)])
        def score(v):
            return a.fmt(a.corr(semantic,a.select(v,o.REAL)))
        remaining.append(dict(system=l,line=line,n=sum(map(len,keys)),rho=score(a.average(gap)),
                              **{w:score(x) for w,x in zip(a.WAVES,gap)}))
    o.save("panel-sensitivity",remaining)
    o.save("seed-halves",split)
    o.save("repeated",seen)
    o.save("repeatability",reliability)
    o.save("systems",shifts)


if __name__=="__main__":
    compare()
