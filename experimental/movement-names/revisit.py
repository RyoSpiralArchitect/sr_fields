"""Paired repeated measurements. All counts refer to the same keys within a row."""
import csv
from collections import Counter
from pathlib import Path
import sys
import random

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a
f=a.f
TRUE=("XY_true","YX_true")
COHORTS=("138","139")
WAVES=("old","early","late")


def old_rows():
    for prev in (f.sequence,f.placement):
        for panel in prev.PANELS:
            folder=prev.RESULTS/panel
            path=folder/"observations.csv"
            seal=f.json.loads((folder/"coverage.json").read_text())
            if f.live.sha(path.read_bytes())!=seal["observations_sha256"]:
                raise ValueError("Changed historical export")
            with path.open(newline="") as stream:
                for r in csv.DictReader(stream):
                    if (r["policy"] in ("RT_XY","RT_YX") and r["first_menu"]==r["question"]=="ja"
                            and r["system"]==r["insert"] and r["arm"]=="B"):
                        yield dict(r,policy=r["policy"]+"_true")


def index(rows):
    data={}
    for r in rows:
        k=(r["arm"]+r["second"],r["system"],r["condition"],r["policy"][3:],
           int(r["seed"]),r["temperature"])
        if k in data:
            raise ValueError(k)
        data[k]=r["text"].strip() if r["status"]=="completed" else ""
    return data


def paired_range(changes):
    # Cluster all four temperatures (and any paired response changes) by label.
    seeds=sorted(set(s for s,t in changes))
    clusters=[(sum(changes[k] for k in changes if k[0]==s),
               sum(k[0]==s for k in changes)) for s in seeds]
    rng=random.Random(140013)
    draws=[]
    for _ in range(4000):
        sample=rng.choices(clusters,k=len(clusters))
        draws.append(a.pp(sum(x for x,n in sample),sum(n for x,n in sample)))
    draws.sort()
    return draws[99],draws[3899]


def compute(data):
    triples,transitions,paired,effects,paths=[],[],[],[],[]
    drift=[]
    for cohort in COHORTS:
        settings=list(a.product(range(int(cohort)*1000+1,int(cohort)*1000+13),a.TEMPS))
        for order,lang,line in a.product(a.ORDERS,f.LANG,f.LINES):
            def digit(w,arm,k):
                return data[w][order,lang,line,arm,*k]
            def complete(waves,arms):
                return [k for k in settings if all(digit(w,p,k) for w,p in a.product(waves,arms))]
            def count(w,arm,keys):
                return sum(digit(w,arm,k)=="6" for k in keys)
            def d(w,k):
                return int(digit(w,TRUE[1],k)=="6")-int(digit(w,TRUE[0],k)=="6")
            tag=dict(cohort=cohort,order=order,system=lang,line=line)
            for key,arm in a.product(settings,TRUE):
                paths.append(dict(**tag,arm=arm,seed=key[0],temp=key[1],
                                  **{w:digit(w,arm,key) if w!="old" or order[0]=="B" else ""
                                     for w in WAVES}))
            for waves in ([WAVES, WAVE_PAIR] if order[0]=="B" else [WAVE_PAIR]):
                scope="triple" if len(waves)==3 else "repeat"
                keys=complete(waves,TRUE)
                row=dict(**tag,scope=scope,n=len(keys))
                for w in WAVES:
                    for arm in TRUE:
                        row[w+"_"+arm[:2]]=count(w,arm,keys) if w in waves else ""
                    row[w+"_gap"]=a.pp(sum(d(w,k) for k in keys),len(keys)) if w in waves else ""
                for start,end in (("old","early"),("old","late"),WAVE_PAIR):
                    name=start+"_"+end
                    changes={k:d(end,k)-d(start,k) for k in keys} if start in waves else {}
                    row[name]=a.pp(sum(changes.values()),len(changes))
                    lo,hi=paired_range(changes) if changes else ("","")
                    row[name+"_lo"],row[name+"_hi"]=lo,hi
                    if changes:
                        for arm in TRUE:
                            records=Counter((digit(start,arm,k),digit(end,arm,k)) for k in keys)
                            for (before,after),n in sorted(records.items()):
                                transitions.append(dict(**tag,scope=scope,comparison=name,arm=arm,
                                                        before=before,after=after,count=n))
                triples.append(row)
            for p in f.ARMS:
                keys=complete(WAVE_PAIR,[p])
                before=count("early",p,keys)
                after=count("late",p,keys)
                paired.append(dict(**tag,arm=p,n=len(keys),early=before,late=after,
                                   delta=a.pp(after-before,len(keys)),
                                   gained=sum(digit("early",p,k)!="6" and digit("late",p,k)=="6" for k in keys),
                                   lost=sum(digit("early",p,k)=="6" and digit("late",p,k)!="6" for k in keys),
                                   same_digit=sum(digit("early",p,k)==digit("late",p,k) for k in keys)))
            for scope,arms in a.SCOPES.items():
                keys=complete(WAVE_PAIR,arms)
                if scope=="core":
                    weights=a.CONTRASTS["excess"]
                    def observation(w,k):
                        return sum(v*(digit(w,p,k)=="6") for p,v in weights.items())
                    delta={k:observation("late",k)-observation("early",k) for k in keys}
                    lo,hi=paired_range(delta) if delta else ("","")
                    lower=upper=0
                    for k,w,(p,v) in a.product(settings,WAVE_PAIR,weights.items()):
                        coeff=v if w=="late" else -v
                        x=digit(w,p,k)
                        lower+=coeff*(x=="6") if x else min(0,coeff)
                        upper+=coeff*(x=="6") if x else max(0,coeff)
                    drift.append(dict(**tag,n=len(keys),change=a.pp(sum(delta.values()),len(keys)),
                                      seed_low=lo,seed_high=hi,missing_low=a.pp(lower,48),
                                      missing_high=a.pp(upper,48)))
                for wave in WAVE_PAIR:
                    c={arm:count(wave,arm,keys) for arm in arms}
                    effects.append(dict(**tag,scope=scope,wave=wave,n=len(keys),
                                        **{arm:c.get(arm,"") for arm in f.ARMS},
                                        **{k:a.pp(a.value(c,k),len(keys)) if v.keys()<=c.keys() else ""
                                           for k,v in a.CONTRASTS.items()}))
    for key,rows in [("drift",drift),("paths",paths),("revisit",triples),("transitions",transitions),
                     ("repeated-arms",paired),("time-effects",effects)]:
        a.save(key,rows)


WAVE_PAIR=("early","late")
if __name__=="__main__":
    f.configure()
    coverage=[]
    data={w:index(a.observations(w,coverage)) for w in WAVE_PAIR}
    data["old"]=index(old_rows())
    if {w:len(d) for w,d in data.items()}!={"early":18432,"late":18432,"old":1536}:
        raise ValueError("Wrong temporal inventory")
    a.save("time-coverage",coverage)
    compute(data)
