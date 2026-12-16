"""Exploratory menu differences and average stop rates, separate from registered K tests."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


def avg(groups):
    return a.pp(sum(y for y,n in groups),sum(n for y,n in groups))


def comparisons(data):
    menu,raw,details=[],[],[]
    policies=["HC_"+x for x in a.CORE]
    for l in a.f.LANG:
        for first in "AB":
            left,right=first+"A",first+"B"
            joint=a.selection(data,[left,right],[l],policies)
            for c in ("name","symbol","excess","fit_excess","aligned","coded"):
                def effect(o):
                    vals={p[3:]:a.K(a.shifts(a.count(data,o,l,joint,p))) for p in policies}
                    return a.pp(a.value(vals,c),len(joint))
                menu.append(dict(system=l,change=right+"-"+left,left=effect(left),right=effect(right),
                                 **a.diagnosis(data,"HC",l,[(right,1),(left,-1)],joint,c)))
        for o in a.ORDERS:
            tags=dict(system=l,order=o)
            keys=a.selection(data,[o],[l],policies)
            totals={p[3:]:sum(a.count(data,o,l,keys,p)) for p in policies}
            for p in policies:
                details.append(dict(**tags,arm=p[3:],n=len(keys),stops=totals[p[3:]],
                                    pct=a.pp(totals[p[3:]],16*len(keys))))
            def contribution(k,c):
                return a.value({p[3:]:data[o,l,*k,p].count("S") for p in policies},c)
            for c,w in a.CONTRASTS.items():
                if not w.keys()<=set(totals):
                    continue
                by_seed=[]
                for s in a.SEEDS:
                    kk=[k for k in keys if k[0]==s]
                    by_seed.append((sum(contribution(k,c) for k in kk),16*len(kk)))
                rng=a.random.Random(140013)
                draws=sorted(v for _ in range(4000) if (v:=avg(rng.choices(by_seed,k=12)))!="")
                lo=hi=0
                for p,weight in w.items():
                    for k in a.SETTINGS:
                        actions=data[o,l,*k,"HC_"+p]
                        v=actions.count("S")
                        u=actions.count("")
                        lo+=weight*v+min(0,weight*u)
                        hi+=weight*v+max(0,weight*u)
                raw.append(dict(**tags,contrast=c,n=len(keys),points=avg(by_seed),
                                seed_low=draws[99] if len(draws)==4000 else "",
                                seed_high=draws[3899] if len(draws)==4000 else "",
                                missing_low=a.pp(lo,16*len(a.SETTINGS)),
                                missing_high=a.pp(hi,16*len(a.SETTINGS))))
    languages=[]
    for o in a.ORDERS:
        joint=a.selection(data,[o],a.f.LANG,policies)
        for contrast in ("name","symbol","excess","fit_excess"):
            def points(l,keys):
                return a.value({p[3:]:sum(a.count(data,o,l,keys,p)) for p in policies},contrast)
            by_seed=[]
            for s in a.SEEDS:
                keys=[k for k in joint if k[0]==s]
                by_seed.append((points("ja",keys)-points("en",keys),16*len(keys)))
            rng=a.random.Random(140013)
            draws=sorted(v for _ in range(4000) if (v:=avg(rng.choices(by_seed,k=12)))!="")
            languages.append(dict(order=o,contrast=contrast,n=len(joint),
                                  ja=a.pp(points("ja",joint),16*len(joint)),
                                  en=a.pp(points("en",joint),16*len(joint)),ja_minus_en=avg(by_seed),
                                  seed_low=draws[99] if len(draws)==4000 else "",
                                  seed_high=draws[3899] if len(draws)==4000 else ""))
    a.save("language-change",languages)
    a.save("menu-change",menu)
    a.save("mean-stops",details)
    a.save("mean-change",raw)


if __name__=="__main__":
    a.f.configure()
    comparisons(a.profiles(a.observations("main",[])))
