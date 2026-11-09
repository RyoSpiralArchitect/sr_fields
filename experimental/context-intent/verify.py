"""Independently reproduce every factorial contrast with SQLite and public slot features."""
import csv
import json
import math
from pathlib import Path
import sqlite3

HERE=Path(__file__).resolve().parent
P=json.loads((HERE/'protocol.json').read_text())
OLD=json.loads((HERE.parent/'english-powerset'/'protocol.json').read_text())
FIELDS=OLD['fields_in_bit_order']
METRICS=P['primary_metrics']+P['secondary_metrics']
CASES=[c+'-'+i for c in P['contexts'] for i in P['intents']]
SEEDS=P['seeds']


def read(name):
    with (HERE/'results'/name).open() as f: return list(csv.DictReader(f))


def main():
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE slots(case_id TEXT,mask INTEGER,seed INTEGER,status TEXT,'+
               ','.join(m+' REAL' for m in METRICS)+',PRIMARY KEY(case_id,mask,seed))')
    rows=read('slot-features.csv')
    expected={(c,m,s) for c in CASES for m in range(4096) for s in SEEDS}
    assert {(r['case'],int(r['mask']),int(r['seed'])) for r in rows}==expected and len(rows)==len(expected)
    db.executemany('INSERT INTO slots VALUES('+','.join('?' for _ in range(4+len(METRICS)))+')',
        [(r['case'],int(r['mask']),int(r['seed']),r['status'],*[float(r[m]) if r[m]!='' else None for m in METRICS]) for r in rows])
    checked=0

    def check(entries,terms,mask_filter=0):
        # Each term is (case, mask offset, signed coefficient); slot a is the reference.
        nonlocal checked
        joins=[]
        where=['a.status="completed"','(a.mask & ?)=0']
        params=[mask_filter]
        for i,(case,offset,sign) in enumerate(terms):
            alias=chr(97+i)
            if i:
                joins.append(f'JOIN slots {alias} ON {alias}.seed=a.seed AND {alias}.mask=a.mask+{offset}')
                where.append(f'{alias}.status="completed"')
            where.append(f'{alias}.case_id=?');params.append(case)
        sums=[ 'SUM('+''.join(('+' if sign>0 else '-')+chr(97+i)+'.'+m for i,(_,_,sign) in enumerate(terms))+')'
               for m in METRICS]
        q='SELECT a.seed,COUNT(*),'+','.join(sums)+' FROM slots a '+' '.join(joins)+' WHERE '+' AND '.join(where)+' GROUP BY a.seed'
        actual={r[0]:r for r in db.execute(q,params)}
        for r in entries:
            metric=r['measure'];ix=METRICS.index(metric)+2;scale=1 if metric=='words' else 100
            n=sum(v[1] for v in actual.values());total=sum(v[ix] for v in actual.values())
            assert int(r['matched_blocks'])==n
            for key,got in [('delta',total*scale/n if n else None)]+[(f'delta_s{s}',actual[s][ix]*scale/actual[s][1] if s in actual else None) for s in SEEDS]:
                assert (r[key]=='' if got is None else math.isclose(float(r[key]),got,abs_tol=1e-10)),(r,key,got)
            for s in SEEDS: assert int(r[f'n_s{s}'])==(actual[s][1] if s in actual else 0)
            checked+=1

    effects=read('field-effects.csv')
    for c in CASES:
        for i,f in enumerate(FIELDS):
            check([r for r in effects if r['case']==c and r['field']==f],[(c,0,-1),(c,1<<i,1)],1<<i)
    pairs=read('field-pairs.csv')
    for c in CASES:
        for i,f in enumerate(FIELDS):
            for j,g in enumerate(FIELDS[i+1:],i+1):
                x,y=1<<i,1<<j
                check([r for r in pairs if r['case']==c and r['first']==f and r['second']==g],
                      [(c,0,1),(c,x,-1),(c,y,-1),(c,x+y,1)],x|y)
    differences=read('prompt-differences.csv')
    for a,b in sorted({(r['from_case'],r['to_case']) for r in differences}):
        check([r for r in differences if r['from_case']==a and r['to_case']==b],[(a,0,-1),(b,0,1)])
    cross=[('deadline-listen',0,1),('deadline-action',0,-1),('creative-listen',0,-1),('creative-action',0,1)]
    check(read('context-by-intent.csv'),cross)
    switches=read('field-by-intent.csv')
    for label in sorted({r['contrast'] for r in switches}):
        base=cross if label=='context-by-intent' else [(label.split()[0]+'-listen',0,-1),(label.split()[0]+'-action',0,1)]
        for i,f in enumerate(FIELDS):
            bit=1<<i
            terms=[(c,0,-sign) for c,_,sign in base]+[(c,bit,sign) for c,_,sign in base]
            check([r for r in switches if r['contrast']==label and r['field']==f],terms,bit)
    for r in read('rates.csv'):
        q=f'SELECT COUNT({r["measure"]}),SUM({r["measure"]}) FROM slots WHERE case_id=?'
        params=[r['case']]
        if r['seed']!='all':q+=' AND seed=?';params.append(int(r['seed']))
        n,total=db.execute(q,params).fetchone()
        assert n==int(r['n']) and (total or 0)==int(r['sum'])
        assert r['mean']=='' if not n else math.isclose(float(r['mean']),total/n,abs_tol=1e-12)
    print(json.dumps({'slots':len(rows),'factorial_contrasts_verified':checked,'rates_verified':len(read('rates.csv'))}))


if __name__=='__main__':main()
