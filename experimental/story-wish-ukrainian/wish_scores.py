"""Frozen contrasts for the three-language wish. No network or provider scoring."""
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
import random

import wish_grid as g

LANG, FORMS, STYLES = g.LANG, g.FORMS, g.STYLES
DIRECTIONS = tuple((h,c) for h in LANG for c in LANG if h!=c)
UKRAINIAN = tuple(d for d in DIRECTIONS if "uk" in d)
PAIRS = (("en","ja"),("en","uk"),("ja","uk"))


def pct(count,n):
    return 100*count/n if n else None


def count(values):
    tally = Counter(values)
    if set(tally)-{"N","U","Q",""}:
        raise ValueError("Invalid role")
    n = sum(tally[v] for v in g.ROLES)
    return dict(n=n,missing=tally[""],N=tally["N"],U=tally["U"],Q=tally["Q"],pct=pct(tally["N"],n))


def flow(pairs):
    tab = Counter(pairs)
    if any(x not in tuple(g.ROLES) or y not in tuple(g.ROLES) for x,y in tab):
        raise ValueError("Incomplete comparison")
    n = sum(tab.values())
    before = sum(tab["N",i] for i in g.ROLES)
    after = sum(tab[i,"N"] for i in g.ROLES)
    return dict(n=n,before=before,after=after,points=pct(after-before,n),
                **{x+y:tab[x,y] for x,y in product(g.ROLES,repeat=2)})


def pair(u,h,c,f,s):
    return u[h,h,f,s],u[h,c,f,s]


def step(a,b):
    return int(b=="N")-int(a=="N")


@lru_cache(None)
def draws(labels):
    rng = random.Random(145100)
    return tuple(rng.choices(labels,k=len(labels)) for _ in range(4000))


def seed_ranges(changes):
    # The same draws apply to all contrasts. Sum signed changes and denominators
    # jointly so a label keeps all its matched observations.
    labels=tuple(sorted(changes))
    def score(sub):
        return pct(sum(changes[x][0] for x in sub),sum(changes[x][1] for x in sub))
    sampled=sorted(v for v in map(score,draws(labels)) if v is not None)
    leave=[score(labels[:k]+labels[k+1:]) for k in range(len(labels))]
    return dict(resample_low=sampled[99] if len(sampled)==4000 else None,
                resample_high=sampled[3899] if len(sampled)==4000 else None,
                valid_draws=len(sampled),
                omit_min=min(leave) if None not in leave else None,
                omit_max=max(leave) if None not in leave else None)


def sensitivity(grid,full,h,c,f,s):
    """Preserve each known endpoint even when unrelated cells are missing."""
    by_seed = {k.seed:[0,0] for k in grid}
    lo=hi=matched=pair_total=pair_n=0
    for k,u in grid.items():
        a,b = pair(u,h,c,f,s)
        d=step(a,b)
        lo+=d-int(not a)
        hi+=d+int(not b)
        if a and b:
            pair_total+=d
            pair_n+=1
        if k in full:
            matched+=d
            by_seed[k.seed][0]+=d
            by_seed[k.seed][1]+=1
    return dict(planned=len(grid),n=len(full),points=pct(matched,len(full)),
                pair_n=pair_n,pair_points=pct(pair_total,pair_n),
                missing_min=pct(lo,len(grid)),missing_max=pct(hi,len(grid)),**seed_ranges(by_seed))


def directions(panel):
    return tuple((h,c) for h in g.study.hosts(panel) for c in LANG if h!=c)


def contrasts(panel,full):
    # Integer marginal differences preserve exact comparisons at zero and 10 pp.
    return {(h,c,f,s):sum(step(*pair(u,h,c,f,s)) for u in full.values())
            for (h,c),f,s in product(directions(panel),g.study.forms(panel),STYLES)}


def decisions(panel,grid,full,delta):
    n=len(full)
    required=(95*len(grid)+99)//100
    def report(test,h,c,value,ok,positive,terms):
        return dict(panel=panel,test=test,host=h,cue=c,planned=len(grid),required=required,
                    n=n,estimate=value,positive=positive,terms=terms,
                    decision="insufficient" if n<required else "met" if ok else "missed")
    if panel=="main":
        bilingual=[v for (h,c,f,s),v in delta.items() if "uk" not in (h,c)]
        yield report("bilingual","en+ja","ja+en",pct(min(bilingual),n),min(bilingual)>0,
                     sum(x>0 for x in bilingual),len(bilingual))
    for h,c in (UKRAINIAN if panel=="main" else (("en","uk"),)):
        value=delta[h,c,"original","inline"]
        splits=defaultdict(int)
        for k,u in full.items():
            d=step(*pair(u,h,c,"original","inline"))
            splits[k.item]+=d
            splits[k.temp]+=d
        positive=sum(x>0 for x in splits.values())
        yield report("plain",h,c,pct(value,n),10*value>=n and positive==4,positive,4)
        if panel=="main":
            values=[delta[h,c,f,s] for f,s in product(FORMS,STYLES)]
            smallest=min(sum(delta[h,c,f,s] for f in FORMS) for s in STYLES)
            yield report("formats",h,c,pct(smallest,n*len(FORMS)),
                         min(values)>0 and 10*smallest>=len(FORMS)*n,
                         sum(v>0 for v in values),len(values))


def reciprocal(full,h,c,f,s):
    """English host then Japanese host, for example. Both point away from home."""
    hist = Counter()
    for u in full.values():
        hist[step(*pair(u,h,c,f,s)),step(*pair(u,c,h,f,s))]+=1
    x=sum(a*v for (a,b),v in hist.items())
    y=sum(b*v for (a,b),v in hist.items())
    n=len(full)
    names={1:"gain",0:"flat",-1:"loss"}
    return dict(first=h,second=c,form=f,style=s,n=n,
                first_switch=pct(x,n),second_switch=pct(y,n),
                mixed_minus_same=pct(x+y,2*n),second_minus_first=pct(x-y,2*n),
                **{v+"_"+w:hist[i,j] for i,v in names.items() for j,w in names.items()})


def all_languages(full,f,s):
    """Mixing as a mean across directions and as a per-setting pattern."""
    hist = Counter()
    delta=Counter()
    for u in full.values():
        same=sum(u[h,h,f,s]=="N" for h in LANG)
        switched=sum(u[h,c,f,s]=="N" for h,c in DIRECTIONS)
        hist[same,switched]+=1
        for h,c in DIRECTIONS:
            delta[h,c]+=step(*pair(u,h,c,f,s))
    a=sum(x*v for (x,y),v in hist.items())
    b=sum(y*v for (x,y),v in hist.items())
    n=len(full)
    return dict(form=f,style=s,n=n,same_n=a,mixed_n=b,same_pct=pct(a,3*n),
                mixed_pct=pct(b,6*n),mixed_minus_same=pct(b-2*a,6*n),
                positive=sum(delta[d]>0 for d in DIRECTIONS),
                minimum=pct(min(delta[d] for d in DIRECTIONS),n),
                maximum=pct(max(delta[d] for d in DIRECTIONS),n),
                all_mixed_only=hist[0,6],all_same_only=hist[3,0],
                **{f"same_{i}_mixed_{j}":hist[i,j] for i,j in product(range(4),range(7))})


def format_effects(full,h,c):
    """Two crossed formatting factors with all three wordings equally weighted."""
    den=len(full)*len(FORMS)
    out={}
    values=[]
    for label,lang in (("same",h),("switched",c)):
        nums=[sum(u[h,lang,f,s]=="N" for f in FORMS for u in full.values()) for s in STYLES]
        values.append(nums)
        a,b,d,e=nums
        out.update({label+"_quote":pct(b+e-a-d,2*den),
                    label+"_line":pct(d+e-a-b,2*den),
                    label+"_both":pct(e-a,den),
                    label+"_interaction":pct(e-d-b+a,den)})
    own,other=values
    out.update({"switch_"+s:pct(y-x,den) for s,x,y in zip(STYLES,own,other)})
    out["plain_switched_minus_both_same"]=pct(other[0]-own[-1],den)
    return dict(host=h,cue=c,n=len(full),**out)
