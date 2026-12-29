"""Offline checkpoint of an interrupted study. Never write into final results/."""
from collections import Counter
from contextlib import closing
from pathlib import Path
import csv
import json
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a
from analyze import s

OUT=s.HERE/"interim"
COLUMNS=('position','item','text')


def extract(panel,limit=None):
    jobs,maps,_=s.schedule(panel)
    inventory=s.live.inventory(jobs)
    path=s.RAW/panel/'generation.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute('select value from meta where name=?',('request_inventory_sha256',)).fetchone()!=(inventory,):
            raise ValueError('Wrong journal')
        db.row_factory=sqlite3.Row
        records={r['id']:dict(r) for r in db.execute('select * from attempt')}
    # Reconstruct the same historical prefix even after a later continuation.
    n=len(records) if limit is None else limit
    prefix=jobs[:n]
    if set(records)!={j[0] for j in jobs[:len(records)]} or n>len(records):
        raise ValueError('Expected an uninterrupted inventory prefix')
    records={k:records[k] for k,*_ in prefix}
    s.collect.m.prior.validate_records(prefix,records)
    rows=[]
    usage=Counter()
    cost=cap=0.
    for k,model,_,_,max_cost in prefix:
        r=records[k]
        status,answer=s.prior.parse(panel,maps[k],r)
        if status=="http_429":
            err=json.loads(r['body'])['error']
            if err.get("code")!="credit_balance_exhausted":
                raise ValueError("Unexpected 429")
            status="credit_balance_exhausted"
        metered=s.live.transport.meter(r['body'],s.old.RATES[model])
        if metered:
            tokens,price=metered
            usage.update(tokens)
            cost+=price
        else:
            cap+=max_cost
        rows.append(dict(id=k,**maps[k],status=status,**{f:answer.get(f,'') for f in COLUMNS}))
    text=a.render(rows)
    seal=dict(panel=panel,planned=len(jobs),started=n,unattempted=len(jobs)-n,
              status=Counter(r['status'] for r in rows),inventory_sha256=inventory,
              design_sha256=s.live.sha(s.LOCK.read_bytes()),csv_sha256=s.live.sha(text.encode()),
              receipts_sha256=s.collect.m.prior.receipts_hash(prefix,records),usage=usage,
              estimated_usd=round(cost,8),unmetered_cap_usd=round(cap,8))
    return text,seal


def read():
    s.configure()
    summary=json.loads((OUT/'coverage.json').read_text())
    grid={k:{v:{a.CODE.get(t,t):'' for t in s.arms(k[3],v)} for v in s.VARIANTS} for k in s.blocks()}
    for panel in s.PANELS:
        jobs,maps,_=s.schedule(panel)
        seal=summary[panel]
        file=OUT/(panel+'.csv')
        with file.open(newline='') as f:
            rows=list(csv.DictReader(f))
        if (seal['csv_sha256']!=s.live.sha(file.read_bytes()) or seal['panel']!=panel
            or seal['inventory_sha256']!=s.live.inventory(jobs) or seal['planned']!=len(jobs)
            or seal['design_sha256']!=s.live.sha(s.LOCK.read_bytes()) or len(rows)!=seal['started']
            or seal['unattempted']!=len(jobs)-len(rows)
            or Counter(r['status'] for r in rows)!=seal['status']):
            raise ValueError('Invalid seal')
        for (k,*_),r in zip(jobs,rows):
            if k!=r['id'] or any(str(v)!=r[f] for f,v in maps[k].items()):
                raise ValueError('Inventory mismatch')
            if r['status']=='completed':
                p=r['position']
                if p not in ('1','2','3') or p!=r['text'].strip() or r['item']!=r['menu'][int(p)-1]:
                    raise ValueError('Decode')
            elif any(r[c] for c in COLUMNS):
                raise ValueError('Invalid answer on failure')
            m=maps[k]
            key=tuple(m[f] for f in ('scene','lang','layout','seed','temp'))
            grid[key][m['variant']][a.ARM[m['policy']]]=r['item']
    return grid,summary


if __name__=='__main__':
    if sys.argv[1:] not in (['--capture'],['--replay']):
        raise SystemExit('Choose --capture once or --replay to verify the original prefix.')
    s.configure()
    capture=sys.argv[1]=='--capture'
    path=OUT/'coverage.json'
    if capture:
        OUT.mkdir(exist_ok=False)
    reference={} if capture else json.loads(path.read_text())
    seals={}
    for p in s.PANELS:
        text,seals[p]=extract(p,None if capture else reference[p]['started'])
        target=OUT/(p+'.csv')
        if capture:
            target.write_text(text)
        elif target.read_bytes()!=text.encode() or reference[p]!=seals[p]:
            raise ValueError('Historical replay differs')
        print(p,seals[p]['status'])
    if capture:
        path.write_text(json.dumps(seals,indent=2,sort_keys=True)+'\n')
    read()
    for col in ('started','unattempted','estimated_usd','unmetered_cap_usd'):
        print(col,sum(x[col] for x in seals.values()))
