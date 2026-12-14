"""Check dispatch and metering from private journals, export only aggregate timing."""
from pathlib import Path
import sys
from datetime import datetime, timezone
from collections import Counter
from contextlib import closing
import sqlite3

sys.path.insert(0,str(Path(__file__).resolve().parent))
import lexicon as f


def stamp(t):
    return datetime.fromtimestamp(t,timezone.utc).isoformat(timespec="milliseconds")


def save(name,rows):
    out=f.RESULTS/"analysis"
    out.mkdir(parents=True,exist_ok=True)
    (out/(name+".csv")).write_bytes(f.old.readers.csv_bytes(rows))


def receipts(path):
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
        yield from db.execute("SELECT id,request_sha256,started,seconds,body,model FROM attempt")


def run():
    data={}
    meters={}
    for panel in f.PANELS:
        wave=panel[:-1]
        jobs,maps,_=f.schedule(panel)
        expected={j[0]:f.live.sha(j[2]) for j in jobs}
        for key,digest,start,seconds,body,model in receipts(f.RAW/panel/"generation.sqlite3"):
            if expected.pop(key)!=digest:
                raise ValueError("Journal input differs")
            arm=maps[key]["policy"].split("_")[-1]
            group=key.split("-",1)[1].replace(arm,"X")
            d=data.setdefault(wave,{})
            if (group,arm) in d:
                raise ValueError("Duplicate time point")
            d[group,arm]=(digest,start,start+(seconds or 0))
            usage=f.live.transport.meter(body,f.old.RATES[model])
            if usage:
                meters.setdefault((wave,maps[key]["system"],group),{})[arm]=usage[0]["input"]
        if expected:
            raise ValueError("Incomplete")
    prior=[]
    for w in f.WAVES:
        label="prior_"+w
        prior.append(label)
        sought={v[0]:k for k,v in data[w].items() if k[1] in f.prior_run.MODES}
        past={}
        for i in "1234":
            for _,h,t,d,_,_ in receipts(f.prior_run.RAW/(w+i)/"generation.sqlite3"):
                past[sought.pop(h)]=(h,t,t+(d or 0))
        if sought or len(past)!=12288:
            raise ValueError("Past requests")
        data[label]=past
    timeline=[]
    for wave in (*prior,*f.WAVES):
        items=data[wave]
        start=min(row[1] for row in items.values())
        end=max(row[2] for row in items.values())
        if wave in ("middle","late") and start-last<f.GAP:
            raise ValueError("Interval")
        timeline.append(dict(wave=wave,n=len(items),start_utc=stamp(start),end_utc=stamp(end),
                             pause_s=round(start-last,3) if timeline else ""))
        last=end
    pairs=[]
    for a,b in (*zip(prior,f.WAVES),("early","middle"),("middle","late"),("early","late")):
        if a in f.WAVES and data[a].keys()!=data[b].keys():
            raise ValueError("Non-matching sets")
        intervals=[]
        for k,(digest,t,_) in data[a].items():
            if digest!=data[b][k][0]:
                raise ValueError("Non-matching bytes")
            intervals.append(data[b][k][1]-t)
        pairs.append(dict(source=a,target=b,matches=len(intervals),min_s=round(min(intervals),3),
                          max_s=round(max(intervals),3)))
    lengths=Counter()
    for (w,l,_),d in meters.items():
        for m in f.MODES[1:]:
            if "HeartField" in d and m in d:
                lengths[w,l,m,d[m]-d["HeartField"]]+=1
    offsets=[]
    for w in f.WAVES:
        start=min(t for _,t,_ in data[w].values())
        for name in f.MODES:
            series=[t-start for (_,m),(_,t,_) in data[w].items() if m==name]
            offsets.append(dict(wave=w,name=name,n=len(series),mean_start_s=round(sum(series)/len(series),3),
                                earliest_s=round(min(series),3),latest_s=round(max(series),3)))
    save("dispatch",offsets)
    save("intervals",pairs)
    save("times",timeline)
    save("lengths",[dict(wave=w,system=l,name=m,tokens_minus_heart=v,n=n)
                    for (w,l,m,v),n in sorted(lengths.items())])
    print(timeline)
    print(pairs)


if __name__=="__main__":
    f.configure()
    run()
