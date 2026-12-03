"""Independently check the eight-reply language interactions and their component gaps."""
from contextlib import closing
import csv
from math import isclose
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent


def rows(path):
    with path.open(encoding='utf-8', newline='') as f:
        yield from csv.DictReader(f)


def expect(row, key, value):
    if value is None:
        if row[key] != '':
            raise ValueError(f'Expected an unavailable {key}')
    elif not isclose(float(row[key]),value,abs_tol=1.1e-6):
        raise ValueError(f'{key}: {row[key]} differs from independent value {value}')


def check(conn):
    directories = {'en':HERE, 'ja':HERE.with_name('weather-wish-attribution')}
    published = {}
    conn.execute('CREATE TABLE vote(lang, forecast, wish, model, mask, seed, t, role, response)')
    for lang, directory in directories.items():
        for r in rows(directory/'results'/'matched.csv'):
            if r['contrast']=='luna_minus_mini':
                key = lang,r['forecast'],r['relation'],r['temperature'],r['role'],r['view']
                published[key] = r
        for r in rows(directory/'results'/'slots.csv'):
            for role in ('speaker_wish','responder_wish','unowned_wish'):
                a,b=(r[f'{label}_{role}'] for label in ('reader-41','reader-sol'))
                val=a if a==b and a not in ('','unclear') else None
                conn.execute('INSERT INTO vote VALUES(?,?,?,?,?,?,?,?,?)',
                             (lang,r['forecast'],r['wish'],r['model'],r['mask'],r['seed'],r['temperature'],role,val))
    conn.execute('CREATE INDEX conditions ON vote(forecast,wish,role,t)')
    computed = components = 0
    for r in rows(HERE/'results'/'language-contrasts.csv'):
        for lang in directories:
            other=published[lang,r['forecast'],r['relation'],r['temperature'],r['role'],r['view']]
            for suffix, src in (('matched','matched'),('pp','difference_pp'),('lo_pp','lower_pp'),('hi_pp','upper_pp')):
                expect(r,f'{lang}_gap_{suffix}',float(other[src]) if other[src] else None)
            components+=1
        if r['view']!='agree':
            continue
        wish = 'none' if r['relation']=='bare' else r['target']
        arms = 4 if wish=='none' else 8
        scale = 1.0 if wish=='none' else .5
        result = conn.execute("""
            WITH arms AS (
              SELECT mask,seed,t,(response=?) AS hit,
              (CASE WHEN (lang='en' AND model='luna') OR (lang='ja' AND model='mini') THEN ? ELSE -? END) AS w
              FROM vote WHERE forecast=? AND wish=? AND role=? AND (?='all' OR t=?)
            ), blocks AS (
              SELECT count(*) AS n, count(hit)=count(*) AS ok, sum(w*hit) AS diff,
                     sum(coalesce(w*hit,min(w,0))) AS lo, sum(coalesce(w*hit,max(w,0))) AS hi
              FROM arms GROUP BY mask,seed,t
            ) SELECT min(n),max(n),count(*),sum(ok),100.0*avg(CASE WHEN ok THEN diff END),
                     100.0*avg(lo),100.0*avg(hi) FROM blocks
        """,(r['target'],scale,scale,r['forecast'],wish,r['role'],r['temperature'],r['temperature'])).fetchone()
        if result[:2]!=(arms,arms):
            raise ValueError('Missing planned arm')
        keys=('planned','en_minus_ja_gap_matched','en_minus_ja_gap_pp','en_minus_ja_gap_lo_pp','en_minus_ja_gap_hi_pp')
        for key,value in zip(keys,result[2:],strict=True):
            expect(r,key,value)
        computed+=1
    if (computed,components)!=(90,540):
        raise ValueError('Unexpected number of verified comparisons')
    print(f'Independent SQL agrees on {computed} interactions, plus {components} reconciled within-language model gaps.')


if __name__=='__main__':
    with closing(sqlite3.connect(':memory:')) as conn:
        check(conn)
