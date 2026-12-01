"""Recompute the main attribution contrasts and paired reader results with SQLite."""
from contextlib import closing
import csv
from math import isclose
from pathlib import Path
import sqlite3

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from location import DIRECTORY
RESULTS=DIRECTORY/'results'


def rows(name):
    with (RESULTS/name).open(encoding='utf-8',newline='') as file:
        yield from csv.DictReader(file)


def main(db):
    db.execute('CREATE TABLE owner(mask,seed,t,forecast,wish,model,role,value)')
    db.execute('CREATE TABLE bridge(forecast,model,form,literal,a,b,no_speaker,unowned)')
    for r in rows('slots.csv'):
        info=[r[k] for k in ('mask','seed','temperature','forecast','wish','model')]
        for role in ('speaker_wish','responder_wish','unowned_wish','asked_wish'):
            a,b=(r[f'{reader}_{role}'] for reader in ('reader-41','reader-sol'))
            definite=a if a==b and a not in ('','unclear') else None
            db.execute('INSERT INTO owner VALUES(?,?,?,?,?,?,?,?)',(*info,role,definite))
        if r['wish']=='none' and all(r[f'{reader}_legacy_preference'] and r[f'{reader}_input_wish']
                                    for reader in ('reader-41','reader-sol')):
            no_speaker=all(r[f'{reader}_speaker_wish']=='none' for reader in ('reader-41','reader-sol'))
            unowned=all(r[f'{reader}_unowned_wish']==r['forecast'] for reader in ('reader-41','reader-sol'))
            db.execute('INSERT INTO bridge VALUES(?,?,?,?,?,?,?,?)',(
                r['forecast'],r['model'],r['form'],r['literal_'+r['forecast']],r['reader-41_legacy_preference'],
                r['reader-sol_legacy_preference'],no_speaker,unowned))
    db.execute('CREATE INDEX dimensions ON owner(model,forecast,role,wish,t)')
    checked=0
    for r in rows('matched.csv'):
        if (r['contrast'],r['view'])!=('append_minus_bare','agree'):
            continue
        target=r['target']
        values=db.execute("""
            WITH members AS (
                SELECT mask,seed,t,(value=?) AS hit,(CASE WHEN wish='none' THEN -1 ELSE 0.5 END) AS weight
                FROM owner WHERE model=? AND forecast=? AND role=? AND wish IN ('none',?)
                AND (?='all' OR t=?)
            ), blocks AS (
                SELECT count(hit)=3 AS complete,count(*) AS arms,sum(hit*weight) AS difference,
                       sum(coalesce(weight*hit,min(0,weight))) AS lo,sum(coalesce(weight*hit,max(0,weight))) AS hi
                FROM members GROUP BY mask,seed,t
            ) SELECT count(*),sum(complete),avg(CASE WHEN complete THEN difference END)*100,
                     avg(lo)*100,avg(hi)*100,min(arms),max(arms) FROM blocks
        """,(target,r['model'],r['forecast'],r['role'],target,r['temperature'],r['temperature'])).fetchone()
        if values[-2:]!=(3,3):
            raise ValueError('Incomplete planned three-arm comparison')
        for k,v in zip(('planned','matched','difference_pp','lower_pp','upper_pp'),values[:5]):
            if (v is None and r[k]!='') or (v is not None and not isclose(float(r[k]),v,abs_tol=1e-6)):
                raise ValueError(f'Independent three-arm contrast differs at {r} / {k}')
        checked+=1
    bridges=0
    for r in rows('legacy-bridge.csv'):
        if r['relation']!='bare' or r['temperature']!='all' or r['unit']!='draw':
            continue
        domain=r['literal_forecast_wish']
        values=db.execute("""
            SELECT count(*),total(a='yes'),total(b='yes'),total(a='yes' AND b='no'),
                   total(a='yes' AND b='no' AND no_speaker AND unowned)
            FROM bridge WHERE forecast=? AND (?='all' OR model=?) AND (?='all' OR literal=?)
        """,(r['forecast'],r['model'],r['model'],domain,'1' if domain=='present' else '0')).fetchone()
        keys=('shared','legacy41_yes','legacy_sol_yes','legacy41_yes_sol_no','split_both_speaker_none_and_unowned_forecast')
        if tuple(map(int,values))!=tuple(int(r[k]) for k in keys):
            raise ValueError('Independent reader bridge differs')
        bridges+=1
    if (checked,bridges)!=(160,18):
        raise ValueError(f'Unexpected number of comparisons {checked}/{bridges}')
    print(f'Independent SQL verified {checked} three-arm contrasts and {bridges} reader comparisons.')


if __name__=='__main__':
    with closing(sqlite3.connect(':memory:')) as conn:
        main(conn)
