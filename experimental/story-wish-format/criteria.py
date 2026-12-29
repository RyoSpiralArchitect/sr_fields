"""Prospective decision rules and fixed-design sensitivity calculations."""
from collections import Counter, defaultdict
from functools import lru_cache
import random


@lru_cache(None)
def draws(labels):
    rng=random.Random(144100)
    return [rng.choices(labels,k=len(labels)) for _ in range(4000)]


def bounds(row,terms):
    """Terms are signed integer multiples of the named-choice indicator."""
    combined=Counter()
    for key,weight in terms:
        combined[key]+=weight
    known=sum(w for key,w in combined.items() if row[key]=="N")
    missing=[w for key,w in combined.items() if row[key]==""]
    return known+sum(min(w,0) for w in missing),known+sum(max(w,0) for w in missing)


def measure(grid,terms,divisor):
    groups=defaultdict(lambda:[0,0])
    low=high=0
    by_axis=defaultdict(lambda:[0,0])
    for k,row in grid.items():
        lo,hi=bounds(row,terms)
        low+=lo
        high+=hi
        bag=groups[k.seed]
        if all(row.values()):
            bag[0]+=lo
            bag[1]+=1
            for key in (k.obj,k.temp):
                by_axis[key][0]+=lo
                by_axis[key][1]+=1
    labels=tuple(sorted(groups))
    def score(subset):
        a,b=zip(*(groups[i] for i in subset))
        n=sum(b)
        return 100*sum(a)/(divisor*n) if n else None
    estimate=score(labels)
    n=sum(v[1] for v in groups.values())
    samples=sorted(x for x in map(score,draws(labels)) if x is not None)
    leave=[score(labels[:k]+labels[k+1:]) for k in range(len(labels))]
    omit=[x for x in leave if x is not None]
    minimum=min((100*a/(divisor*b) for a,b in by_axis.values()),default=None)
    return dict(planned=len(grid),n=n,estimate=estimate,missing_min=100*low/(divisor*len(grid)),
                missing_max=100*high/(divisor*len(grid)),
                resample_low=samples[99] if len(samples)==4000 else None,
                resample_high=samples[3899] if len(samples)==4000 else None,
                valid_draws=len(samples),omit_min=min(omit) if len(omit)==len(labels) else None,
                omit_max=max(omit) if len(omit)==len(labels) else None,
                min_split=minimum if len(by_axis)==4 else None)


def estimate(tables,panel,measure_id,grid,terms,divisor=1):
    stats=measure(grid,tuple(terms),divisor)
    tables["sensitivity"].append(dict(panel=panel,contrast=measure_id,**stats))
    return stats


def decide(tables,panel,test,row,label,description):
    required=(95*row["planned"]+99)//100
    status=label if row["n"]>=required else "insufficient"
    tables["criteria"].append(dict(panel=panel,test=test,planned=row["planned"],n=row["n"],
                                   required=required,estimate=row["estimate"],decision=status,
                                   definition=description))


def paired(forms,c1,i1,c0,i0):
    return [((f,c,i),m) for f in forms for c,i,m in ((c1,i1,1),(c0,i0,-1))]


def passed(ok):
    return "met" if ok else "missed"


def language(panel,grid,tables):
    raw=estimate(tables,panel,"plain_repeat",grid,paired(("original",),"ja","inline","en","inline"))
    ok=raw["n"] and raw["estimate"]>=10 and raw["min_split"] is not None and raw["min_split"]>0
    decide(tables,panel,"plain_repeat",raw,passed(ok),"JA minus EN in plain original wish")
    if panel=="fresh":
        return
    forms=("original","like","appear")
    per_cell=[]
    means=[]
    for fmt in ("inline","quote","line","separate"):
        for f in forms:
            y=estimate(tables,panel,"switch_"+f+"_"+fmt,grid,paired((f,),"ja",fmt,"en",fmt))
            per_cell.append(y["estimate"])
        z=estimate(tables,panel,"switch_mean_"+fmt,grid,paired(forms,"ja",fmt,"en",fmt),len(forms))
        means.append(z)
    weakest=min(means,key=lambda r:r["estimate"] if r["n"] else 0)
    ok=raw["n"] and min(per_cell)>0 and weakest["estimate"]>=10
    decide(tables,panel,"consistent",weakest,passed(ok),"minimum of four format means, all 12 cells must be positive")
    gap=estimate(tables,panel,"combined_gap",grid,paired(forms,"ja","inline","en","separate"),len(forms))
    d=gap["estimate"]
    label="remaining" if gap["n"] and d>=10 else "opposite" if gap["n"] and d<=-10 else "within_10"
    decide(tables,panel,"combined_gap",gap,label,"plain JA minus EN on own line in quotes, equal wording weight")
    for f in forms:
        estimate(tables,panel,"combined_gap_"+f,grid,paired((f,),"ja","inline","en","separate"))
    for c in ("en","ja"):
        estimate(tables,panel,c+"_format_total",grid,paired(forms,c,"separate",c,"inline"),len(forms))
        for name,edges in (("quote",(("inline","quote"),("line","separate"))),
                           ("line",(("inline","line"),("quote","separate")))):
            terms=[term for i,j in edges for term in paired(forms,c,j,c,i)]
            estimate(tables,panel,c+"_"+name,grid,terms,2*len(forms))


def reversal(panel,blocks,tables):
    def contrast(c,pos):
        return [((c,"inline",pos,"bg"),1),((c,"inline",pos,"gb"),-1)]
    for cue in ("en","ja"):
        first=estimate(tables,panel,cue+"_q_first",blocks,contrast(cue,1))
        last=estimate(tables,panel,cue+"_q_last",blocks,contrast(cue,3))
        terms=contrast(cue,1)+[(k,-v) for k,v in contrast(cue,3)]
        gap=estimate(tables,panel,cue+"_first_minus_last",blocks,terms)
        if cue=="en":
            ok=gap["n"] and first["estimate"]>0 and last["estimate"]<0 and gap["estimate"]>=10
            decide(tables,panel,"reversal",gap,passed(ok),"Field order gap with Q first minus Q last, plain English")
