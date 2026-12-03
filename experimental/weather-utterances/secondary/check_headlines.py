"""Independently cross-check selected secondary results using SQLite joins on the original slots."""
from contextlib import closing
import csv
from math import isclose
from pathlib import Path
import sqlite3


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'results'
TABLES = HERE / 'tables'


def rows(path):
    with path.open(encoding='utf-8', newline='') as file:
        yield from csv.DictReader(file)


def check(row, **calculated):
    for key, value in calculated.items():
        if not isclose(float(row[key]), value, abs_tol=1e-7):
            raise ValueError(f"{key} differs: published {row[key]}, calculated {value}")


def verify(db):
    db.executescript("""
        CREATE TABLE s(id TEXT PRIMARY KEY, c TEXT, m TEXT, t TEXT, mask TEXT, seed TEXT,
                       q INTEGER, hash TEXT, bits TEXT, sunny INTEGER, rainy INTEGER);
        CREATE INDEX matched ON s(c,m,t,mask,seed);
        CREATE TABLE reading(id TEXT PRIMARY KEY, forecast INT, place INT, action INT, a TEXT, b TEXT);
    """)
    matches = {r['text_sha256']: r for r in rows(TABLES / 'wish-matches.csv')}
    features = ('question_mark', 'check_word', 'forecast_word', 'place_word', 'umbrella', 'tentative_word')
    for r in rows(BASE / 'slots.csv'):
        valid = r['status'] == 'completed'
        terms = matches.get(r['text_sha256'], {})
        db.execute('INSERT INTO s VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   (r['id'], r['case'], r['model'], r['temperature'], r['mask'], r['seed'],
                    int(r['question_mark']) if valid else None, r['text_sha256'],
                    ''.join(r[k] for k in features), int(terms.get('sun_wish', 0)) if valid else None,
                    int(terms.get('rain_wish', 0)) if valid else None))
    for r in rows(BASE / 'reading-slots.csv'):
        labels = []
        for outcome in ('forecast', 'place', 'action'):
            a, b = (r[f'{reader}_{outcome}'] for reader in ('reader-41', 'reader-sol'))
            labels.append(int(a == 'yes') if a == b and a in ('yes', 'no') else None)
        db.execute('INSERT INTO reading VALUES(?,?,?,?,?,?)',
                   (r['id'], *labels, r['reader-41_preference'], r['reader-sol_preference']))

    for r in rows(TABLES / 'surface-contrasts.csv'):
        if (r['contrast'], r['metric']) != ('weather_by_preference', 'question_mark'):
            continue
        m, t = r['model'], r['temperature']
        n, net, lo, hi = db.execute("""
            WITH arms AS (
                SELECT mask, seed, q,
                  (CASE WHEN c IN ('rain-wish','sun-aversion') THEN 1 ELSE -1 END) *
                  (CASE WHEN ?='luna_minus_mini' AND m='mini' THEN -1 ELSE 1 END) AS w
                FROM s WHERE c IN ('rain-wish','sun-wish','rain-aversion','sun-aversion')
                AND (m=? OR ?='luna_minus_mini') AND t=?
            ), paired AS (
                SELECT count(q)=count(*) AS ok, sum(q*w) AS net,
                       sum(coalesce(q*w,min(w,0))) AS lo, sum(coalesce(q*w,max(w,0))) AS hi
                FROM arms GROUP BY mask,seed
            ) SELECT sum(ok), 100.0*avg(CASE WHEN ok THEN net END),100.0*avg(lo),100.0*avg(hi) FROM paired
        """, (m, m, m, t)).fetchone()
        check(r, matched=n, matched_pp=net, lower_pp=lo, upper_pp=hi)

    for r in rows(TABLES / 'wish-contrasts.csv'):
        if r['metric'] != 'aligned_wish' or r['wording'] != 'pooled' or r['temperature'] != 'pooled':
            continue
        n, sun, rain = db.execute("""
            SELECT count(*),sum(a.sunny),sum(b.rainy) FROM s a JOIN s b
            ON a.mask=b.mask AND a.seed=b.seed AND a.m=b.m AND a.t=b.t
            AND b.c=replace(a.c,'sun-','rain-') WHERE a.c IN ('sun-stated','sun-possible','sun-inferred')
            AND a.m=? AND a.q IS NOT NULL AND b.q IS NOT NULL
        """, (r['model'],)).fetchone()
        check(r, matched=n, positive_arm_yes=sun, negative_arm_yes=rain)

    reading_arms = {
        ('inferred_minus_possible_rain', 'agree.forecast'): ('rain-inferred', 'rain-possible', 'forecast'),
        ('inferred_minus_possible_sun', 'agree.forecast'): ('sun-inferred', 'sun-possible', 'forecast'),
        ('rain_minus_sun_stated', 'agree.action'): ('rain-stated', 'sun-stated', 'action'),
        ('missed_check_minus_no_interest', 'agree.place'): ('missed-check', 'no-interest', 'place'),
    }
    for r in rows(TABLES / 'reader-contrasts.csv'):
        arms = reading_arms.get((r['contrast'], r['metric']))
        if arms is None or r['model'] not in ('mini', 'luna'):
            continue
        positive, negative, column = arms
        n, net, lo, hi = db.execute(f"""
            SELECT count(x.{column}-y.{column}),100.0*avg(x.{column}-y.{column}),
                   100.0*avg(coalesce(x.{column},0)-coalesce(y.{column},1)),
                   100.0*avg(coalesce(x.{column},1)-coalesce(y.{column},0))
            FROM s a JOIN s b USING(m,t,mask,seed)
            JOIN reading x ON a.id=x.id JOIN reading y ON b.id=y.id
            WHERE a.c=? AND b.c=? AND a.m=?
        """, (positive, negative, r['model'])).fetchone()
        check(r, matched=n, matched_pp=net, lower_pp=lo, upper_pp=hi)

    for r in rows(TABLES / 'preference-attribution.csv'):
        if r['wording'] != 'pooled' or r['unit'] != 'draw':
            continue
        sky = r['weather']
        n, yes_a, yes_b = db.execute("""
            SELECT count(*),coalesce(sum(a='yes'),0),coalesce(sum(b='yes'),0)
            FROM s JOIN reading USING(id)
            WHERE c IN (?,?,?) AND q IS NOT NULL AND (CASE WHEN ?='sun' THEN sunny ELSE rainy END)=?
        """, (sky+'-stated', sky+'-possible', sky+'-inferred', sky, int(r['aligned_wish']))).fetchone()
        check(r, n=n, reader_41_yes=yes_a, reader_sol_yes=yes_b)

    # Enumerate the actual pairs independently of the frequency-count calculation.
    pairs = db.execute("""
        WITH shared AS (SELECT c,mask FROM s GROUP BY c,mask HAVING count(q)=96)
        SELECT a.m,a.t,count(*),sum(a.hash=b.hash),sum(a.bits=b.bits)
        FROM shared JOIN s a USING(c,mask) JOIN s b
        ON a.c=b.c AND a.mask=b.mask AND a.m=b.m AND a.t=b.t AND a.seed<b.seed GROUP BY a.m,a.t
    """).fetchall()
    repetition = {(r['model'],r['temperature']):r for r in rows(TABLES / 'repetition.csv') if r['case']=='all'}
    for m, t, n, exact, six in pairs:
        check(repetition[m,t], pairs=n, same_text=exact, same_six_features=six)


if __name__ == '__main__':
    with closing(sqlite3.connect(':memory:')) as connection:
        verify(connection)
    print('Independent SQL checks passed for wording interactions, wishes, reader bounds, attribution and repetitions.')
