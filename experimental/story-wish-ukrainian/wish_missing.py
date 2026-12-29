"""Supplementary loss accounting on the full planned inventory."""
from collections import Counter, defaultdict
from itertools import product

import wish_grid as g


def losses(rows):
    groups=defaultdict(Counter)
    for r in rows:
        k=tuple(r[x] for x in ("panel","seed","temp","object","menu","policy"))
        status=r["status"]
        label="valid" if status=="completed" else "invalid" if status=="invalid_output" else "other"
        groups[k][label]+=1
    counts=Counter((k[0],x["invalid"],x["other"]) for k,x in groups.items())
    for (p,invalid,other),n in sorted(counts.items()):
        size=len(list(g.study.conditions(p)))
        lost=invalid+other
        yield dict(panel=p,missing_each=lost,invalid_each=invalid,other_each=other,settings=n,
                   missing_replies=n*lost,valid_replies=n*(size-lost))


def interval(panel,grid,test,h,c,form,style,axis="all",value="all",cutoff=0):
    """Bounds are achieved jointly by reversing the two missing endpoint assignments."""
    forms=g.FORMS if form=="mean" else (form,)
    tally=Counter()
    for k,data in grid.items():
        if axis!="all" and getattr(k,axis)!=value:
            continue
        for f in forms:
            before=data[h,h,f,style]
            after=data[h,c,f,style]
            tally[bool(before),bool(after)]+=1
            tally["a"]+=before=="N"
            tally["b"]+=after=="N"
    both,a,b,none=(tally[i,j] for i,j in ((1,1),(1,0),(0,1),(0,0)))
    n=both+a+b+none
    diff=tally["b"]-tally["a"]
    return dict(panel=panel,test=test,host=h,cue=c,form=form,style=style,axis=axis,value=value,
                planned=n,observed_pairs=both,before_only=a,after_only=b,neither=none,
                observed_before_N=tally["a"],observed_after_N=tally["b"],
                lower_points=100*(diff-b-none)/n,upper_points=100*(diff+a+none)/n,
                operator=">=" if cutoff else ">",cutoff=cutoff)


def components(panels):
    for p,d in panels.items():
        if p=="main":
            for (h,c),f,s in product((("en","ja"),("ja","en")),g.FORMS,g.STYLES):
                yield interval(p,d,"bilingual",h,c,f,s)
        directions=(("en","uk"),("ja","uk"),("uk","en"),("uk","ja")) if p=="main" else (("en","uk"),)
        for h,c in directions:
            yield interval(p,d,"plain",h,c,"original","inline",cutoff=10)
            for axis,values in (("item","AB"),("temp",g.study.TEMPS)):
                for value in values:
                    yield interval(p,d,"plain",h,c,"original","inline",axis,value)
            if p=="main":
                for s in g.STYLES:
                    for f in g.FORMS:
                        yield interval(p,d,"formats",h,c,f,s)
                    yield interval(p,d,"formats",h,c,"mean",s,cutoff=10)
