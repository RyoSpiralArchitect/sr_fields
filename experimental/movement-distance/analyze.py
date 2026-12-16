"""Compute behavioral distances and test the two predeclared Ready correlations."""
from pathlib import Path
import sys,random,json
from itertools import product
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parent))
import observations as o
import ranks

WORDS=o.NAMES
EDGES=o.EDGES
WAVES=o.f.WAVES
FULL=tuple(range(36))
SCOPES={"real":o.REAL,"heart":o.HEART,"nine":FULL,"heart8":tuple(range(8))}


def edit(a,b):
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        new=[i]
        for j,y in enumerate(b,1):
            new.append(min(row[j]+1,new[-1]+1,row[j-1]+int(x!=y)))
        row=new
    return row[-1]/max(len(a),len(b))


def predictors():
    pairs=json.loads(o.f.semantics.PATH.read_bytes())["pairs"]
    if [(r["a"],r["b"]) for r in pairs]!=[(WORDS[i],WORDS[j]) for i,j in EDGES]:
        raise ValueError("Embedding order")
    values={k:[r[k] for r in pairs] for k in ("word","literal")}
    values["series"]=[b-a for a,b in EDGES]
    values["spelling"]=[edit(WORDS[a].lower(),WORDS[b].lower()) for a,b in EDGES]
    return values


def select(x,indices):
    return [x[i] for i in indices]


def fmt(v):
    return round(v,9) if v is not None else ""


def pct(v):
    return fmt(v*100) if v is not None else ""


def mean(values):
    vals=list(values)
    return sum(vals)/len(vals) if vals and None not in vals else None


def corr(x,y):
    return ranks.rho(x,[round(v,12) for v in y]) if None not in y else None


def joint(data,c,temp=None):
    return [k for k in o.SETTINGS if (temp is None or k[1]==temp) and all(data[c,k])]


def dist(data,c,keys):
    # Each vector contains one normalized seven-action histogram per wave and name.
    if not keys:
        return None
    hist=[]
    for j in range(27):
        counts=Counter(data[c,k][j] for k in keys)
        hist.append(tuple(counts[d]/len(keys) for d in "1234567"))
    return hist


def behavioral(histograms):
    if None in histograms:
        return [[None]*36 for _ in WAVES],[[None]*36 for _ in WAVES]
    stop,tv=[],[]
    for i in (0,9,18):
        stop.append([mean(abs(h[i+a][5]-h[i+b][5]) for h in histograms) for a,b in EDGES])
        tv.append([mean(.5*sum(abs(x-y) for x,y in zip(h[i+a],h[i+b]))
                        for h in histograms) for a,b in EDGES])
    return stop,tv


def alternate(data,contexts):
    # Use only the two names of each edge, with both retained for all three times.
    # Also report all available responses without matching for a separate check.
    paired,available,bounds=[],[],[]
    for a,b in EDGES:
        p,u,limits=[],[],[]
        for c in contexts:
            ok=[k for k in o.SETTINGS if all(data[c,k][a::9]) and all(data[c,k][b::9])]
            for i in (0,9,18):
                p.append(abs(sum((data[c,k][i+a]=="6")-(data[c,k][i+b]=="6") for k in ok))/len(ok)
                         if ok else None)
                x,y=([data[c,k][i+j] for k in o.SETTINGS] for j in (a,b))
                ax,bx=x.count("6"),y.count("6")
                na,nb=x.count(""),y.count("")
                u.append(abs(ax/(48-na)-bx/(48-nb)) if max(na,nb)<48 else None)
                low,high=ax-bx-nb,ax-bx+na
                limits.append((max(0,low,-high)/48,max(abs(low),abs(high))/48))
        paired.append(mean(p))
        available.append(mean(u))
        bounds.append(tuple(map(mean,zip(*limits))))
    return paired,available,bounds


def average(matrix):
    return [mean(col) for col in zip(*matrix)]


def seed_checks(data,cs,sem):
    groups=[]
    for s in o.SEEDS:
        group=[]
        for c in cs:
            keys=[k for k in joint(data,c) if k[0]==s]
            group.append((len(keys),*(sum(data[c,k][j]=="6" for k in keys)
                                       for j in range(27))))
        groups.append(group)
    edges=select(EDGES,o.REAL)
    def score(sample):
        # Each context uses its own sample size. The common factor 1/48 cancels in ranks.
        scores=[0.0]*28
        for cell in zip(*sample):
            n,*counts=map(sum,zip(*cell))
            if not n:
                return None
            for j,(a,b) in enumerate(edges):
                scores[j]+=(abs(counts[a]-counts[b])+abs(counts[9+a]-counts[9+b])
                            +abs(counts[18+a]-counts[18+b]))/n
        return corr(sem,[x/48 for x in scores])
    rng=random.Random(142013)
    samples=sorted(v for _ in range(4000) if (v:=score(rng.choices(groups,k=12))) is not None)
    lo,hi=(samples[99],samples[3899]) if len(samples)==4000 else (None,None)
    return dict(seed_low=fmt(lo),seed_high=fmt(hi),draws=len(samples),
                first=fmt(score(groups[:6])),last=fmt(score(groups[6:])))


def subsets(base):
    yield "full",base,None
    for i in (2,3,4):
        for v in sorted(set(c[i] for c in base)):
            yield v,[c for c in base if c[i]==v],None
    for t in o.TEMPS:
        yield "temp_"+t,base,t


def run(data):
    axes=predictors()
    pairs,tests,checks,omits,diagnostics,profiles=[],[],[],[],[],[]
    for lang,line in product(o.f.LANG,o.f.LINES):
        base=[c for c in o.CONTEXTS if c[:2]==(lang,line)]
        tag=dict(system=lang,line=line)
        for label,cs,temp in subsets(base):
            keys=[joint(data,c,temp) for c in cs]
            h=[dist(data,c,k) for c,k in zip(cs,keys)]
            info=dict(**tag,subset=label,contexts=len(cs),n=sum(map(len,keys)),
                      minimum=min(map(len,keys)),maximum=max(map(len,keys)))
            gap,tv=behavioral(h)
            stop=average(gap)
            total=average(tv)
            for m,name in enumerate(WORDS):
                rates=[mean(x[9*i+m][5] for x in h) if None not in h else None for i in range(3)]
                drift=mean(abs(x[9*i+m][5]-x[9*j+m][5]) for x in h for i,j in o.TIME_PAIRS) if None not in h else None
                profiles.append(dict(**info,name=name,rate=pct(mean(rates)),drift=pct(drift),
                                     **dict(zip(WAVES,map(pct,rates)))))
            for j,(a,b) in enumerate(EDGES):
                pairs.append(dict(**info,a=WORDS[a],b=WORDS[b],**{k:axis[j] for k,axis in axes.items()},
                                  stop=pct(stop[j]),tv=pct(total[j]),
                                  **{w:pct(gap[i][j]) for i,w in enumerate(WAVES)}))
            for scope,idx in SCOPES.items():
                for axis,values in axes.items():
                    x,y=select(values,idx),select(stop,idx)
                    val=corr(x,y)
                    exact=(label=="full" and scope in ("real","heart") and axis in ("word","literal","series"))
                    p=ranks.exact(x,[round(v,12) for v in y],8,scope=="heart") if exact and val is not None else None
                    tests.append(dict(**info,scope=scope,axis=axis,pairs=len(idx),rho=fmt(val),p=fmt(p),
                                      tv_rho=fmt(corr(x,select(total,idx))),
                                      **{w:fmt(corr(x,select(g,idx))) for w,g in zip(WAVES,gap)}))
                    if (label,scope,axis)==("full","real","word"):
                        primary=tests[-1]
            if label!="full":
                continue
            omitted=[]
            for j,word in enumerate(WORDS[:8]):
                indices=[k for k in o.REAL if j not in EDGES[k]]
                val=corr(select(axes["word"],indices),select(stop,indices))
                omits.append(dict(**tag,omit=word,rho=fmt(val)))
                omitted.append(val)
            sem=select(axes["word"],o.REAL)
            paired,available,bounds=alternate(data,cs)
            for j,(a,b) in enumerate(EDGES):
                diagnostics.append(dict(**tag,a=WORDS[a],b=WORDS[b],matched=pct(stop[j]),
                                        pair_only=pct(paired[j]),all_valid=pct(available[j]),
                                        lower=pct(bounds[j][0]),upper=pct(bounds[j][1])))
            omit_ok=None not in omitted
            row=dict(**primary,**seed_checks(data,cs,sem),omit_min=fmt(min(omitted)) if omit_ok else "",
                     omit_max=fmt(max(omitted)) if omit_ok else "",
                     pair_only=fmt(corr(sem,select(paired,o.REAL))),
                     all_valid=fmt(corr(sem,select(available,o.REAL))),adjusted="",stable="")
            checks.append(row)
    ready=[x for x in checks if x["line"]=="ready"]
    if all(x["p"]!="" for x in ready):
        for r,p in zip(ready,ranks.holm([r["p"] for r in ready])):
            r["adjusted"]=fmt(p)
            fields=(*WAVES,"first","last","seed_low","seed_high","omit_min","omit_max")
            r["stable"]=int(p<=.05 and all(r[k]!="" and r[k]*r["rho"]>0 for k in fields))
    for key,rows in (("pairs",pairs),("correlations",tests),("checks",checks),
                     ("leave-name-out",omits),("sensitivity",diagnostics),("profiles",profiles)):
        o.save(key,rows)


if __name__=="__main__":
    o.f.configure()
    data,prior=o.load()
    o.local(data,prior)
    run(data)
