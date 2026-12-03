"""Independently verify primary estimates with SQL and optional prior request receipts."""
import argparse
import csv
from math import isclose
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from crossed import SECOND_FACTOR, REPLY_STUDY, CONFIG, HERE, RESULTS, frozen, sha


def match_archived_requests():
    daughters={'en':'weather-wish-english','ja':'weather-wish-attribution'}
    inventory,_=frozen()
    for lang,d in daughters.items():
        path=HERE.parents[1]/'.runs'/d/'generation.sqlite3'
        with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
            old=dict(db.execute('SELECT id, request_sha256 FROM attempt'))
        count=0
        for r,j in inventory:
            if r['utterance']!=lang or r['field']!=lang:
                continue
            ti=CONFIG['temperature'].index(r['temperature'])
            key=f"rain-sun-{r['wording']}-m{r['mask']}-s{r['seed']}-{r['model']}-t{ti}"
            if old.get(key)!=sha(j[2]):
                raise ValueError(f'Prior payload differs at {key}')
            count+=1
        if count!=2048:
            raise ValueError('Prior cell size changed')
        print(f'{lang}: all {count} diagonal request bodies match the earlier study')


def independent():
    # Integer coefficients (scaled by 1/4) on each of the two preference constructions.
    weights={
        'utterance':(-1,-1,1,1),'field':(-1,1,-1,1),
        'utterance_minus_field':(0,-2,2,0),'utterance_plus_field':(-2,0,0,2),
        'interaction':(2,-2,-2,2),
        'utterance_at_ja_field':(-2,0,2,0),'utterance_at_en_field':(0,-2,0,2),
        'field_at_ja_utterance':(-2,2,0,0),'field_at_en_utterance':(0,0,-2,2),
    }
    if REPLY_STUDY:
        weights={k.replace('field',SECOND_FACTOR):w for k,w in weights.items()}
        weights['reply_language_minus_utterance']=(0,2,-2,0)
        del weights['utterance_minus_reply_language']
    with sqlite3.connect(':memory:') as db:
        db.execute('CREATE TABLE arm(t,mask,seed,model,cell,hit)')
        with (RESULTS/'slots.csv').open(newline='') as f:
            for r in csv.DictReader(f):
                a,b=r['reader-41_responder_wish'],r['reader-sol_responder_wish']
                hit=None if a!=b or a in ('','unclear') else int(a=='sun')
                cell=2*int(r['utterance']=='en')+int(r[SECOND_FACTOR]=='en')
                db.execute('INSERT INTO arm VALUES(?,?,?,?,?,?)',(r['temperature'],r['mask'],r['seed'],r['model'],cell,hit))
        checked=0
        with (RESULTS/'contrasts.csv').open(newline='') as f:
            for r in csv.DictReader(f):
                if (r['reader'],r['role'],r['wording'])!=('agree','responder_wish','both'):
                    continue
                m,t=r['model'],r['temperature']
                row=db.execute("""
                    WITH scored AS (
                        SELECT t,mask,seed,hit,(CASE cell WHEN 0 THEN ? WHEN 1 THEN ? WHEN 2 THEN ? ELSE ? END)
                        *(CASE WHEN ?='luna-minus-mini' AND model='mini' THEN -1 ELSE 1 END) AS w
                        FROM arm WHERE (?='all' OR t=?) AND (?='luna-minus-mini' OR model=?)
                    ), block AS (
                        SELECT count(*)=count(hit) AS ok, sum(w*hit) AS v,
                               sum(coalesce(w*hit,min(w,0))) AS lo,sum(coalesce(w*hit,max(w,0))) AS hi
                        FROM scored WHERE w!=0 GROUP BY t,mask,seed
                    ) SELECT count(*),sum(ok),25.*avg(CASE WHEN ok THEN v END),25.*avg(lo),25.*avg(hi) FROM block
                """,(*weights[r['effect']],m,t,t,m,m)).fetchone()
                for k,v in zip(('planned','complete','pp','lower_pp','upper_pp'),row,strict=True):
                    if (v is None and r[k]!='') or (v is not None and not isclose(float(r[k]),v,abs_tol=.000001)):
                        raise ValueError(f'Primary contrast differs: {r} {k}')
                checked+=1
    assert checked==135
    print('Independent SQL verified 135 primary factorial contrasts, support and full-plan bounds.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archived-requests',action='store_true')
    args=p.parse_args()
    if args.archived_requests:
        match_archived_requests()
    else:
        independent()
