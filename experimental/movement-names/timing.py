"""Reconcile private timing and input hashes without exporting provider identifiers."""
from collections import Counter
from contextlib import closing
from datetime import datetime,timezone
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a
f=a.f


def receipt_rows(path):
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        yield from db.execute("SELECT id,request_sha256,started,seconds,body,model FROM attempt")


def utc(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec="seconds")


def run():
    waves={}
    lengths={}
    for wave in f.WAVES:
        by_key={}
        for i in range(1,5):
            panel=wave+str(i)
            jobs,maps,_=f.schedule(panel)
            hashes={job[0]:f.live.sha(job[2]) for job in jobs}
            for key,digest,start,seconds,body,model in receipt_rows(f.RAW/panel/"generation.sqlite3"):
                if hashes.pop(key)!=digest:
                    raise ValueError("Request hash mismatch")
                m=maps[key]
                k=(int(m["seed"]),str(m["temperature"]),m["arm"]+m["second"],
                   m["system"],m["first_menu"],m["insert"],m["question"],m["condition"],m["policy"][3:])
                if k in by_key:
                    raise ValueError("Duplicate within wave")
                by_key[k]=(digest,start,start+(seconds or 0))
                meter=f.live.transport.meter(body,f.old.RATES[model])
                if meter:
                    lengths.setdefault((wave,*k[:-1]),{})[k[-1]]=meter[0]["input"]
            if hashes:
                raise ValueError("Incomplete journal")
        waves[wave]=by_key
    if waves["early"].keys()!=waves["late"].keys():
        raise ValueError("Temporal keys")
    old={}
    historical={}
    for prev in (f.sequence,f.placement):
        for panel in prev.PANELS:
            for _,digest,start,seconds,_,_ in receipt_rows(prev.RAW/panel/"generation.sqlite3"):
                old[digest]=(start,start+(seconds or 0))
    counts=Counter()
    for (wave,seed,temp,o,l,*_),lookup in lengths.items():
        for direction in ("XY","YX"):
            for mode in f.MODES[1:]:
                ref=direction+"_true"
                alt=direction+"_"+mode
                if ref in lookup and alt in lookup:
                    counts[wave,l,direction,mode,lookup[alt]-lookup[ref]]+=1
    a.save("token-deltas",[dict(wave=w,system=l,direction=d,comparison=mode,
                                 tokens_minus_true=delta,n=n)
                            for (w,l,d,mode,delta),n in sorted(counts.items())])
    gaps={}
    for key,(digest,t,end) in waves["early"].items():
        if digest!=waves["late"][key][0]:
            raise ValueError("Repeat inputs differ")
        gaps.setdefault("early_late",[]).append(waves["late"][key][1]-t)
        if key[2][0]=="B" and key[-1].endswith("_true"):
            cohort=str(key[0]//1000)
            historical.setdefault("old_"+cohort,{})[key]=old[digest]
            gaps.setdefault(cohort+"_early",[]).append(t-old[digest][0])
    if sorted(map(len,gaps.values()))!=[768,768,18432]:
        raise ValueError("Missing historical comparisons")
    rows=[]
    for w,records in sorted(historical.items()):
        rows.append(dict(wave=w,n=len(records),start_utc=utc(min(x[0] for x in records.values())),
                         end_utc=utc(max(x[1] for x in records.values()))))
    for w,records in waves.items():
        start=min(v[1] for v in records.values())
        end=max(v[2] for v in records.values())
        rows.append(dict(wave=w,n=len(records),start_utc=utc(start),end_utc=utc(end)))
    margin=min(x[1] for x in waves["late"].values())-max(x[2] for x in waves["early"].values())
    if margin<600:
        raise ValueError("Insufficient gap")
    a.save("wave-times",rows)
    a.save("request-matches",[dict(comparison=k,n=len(g),min_seconds=round(min(g),2),
                                   max_seconds=round(max(g),2)) for k,g in sorted(gaps.items())])
    print("Seconds between early close and late start",round(margin,1))


if __name__=="__main__":
    run()
