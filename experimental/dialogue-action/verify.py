"""Verify portable slot coverage and recompute comparisons in SQLite."""
import csv
import itertools
import json
import math
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent


def table(name):
    with (HERE/'results'/name).open(newline='') as handle:
        return list(csv.DictReader(handle))


def close(recorded, computed):
    assert (recorded == '' if computed is None else
            math.isclose(float(recorded), computed, abs_tol=1e-10))


def main():
    protocol = json.loads((HERE/'protocol.json').read_text())
    slots = table('slots.csv')
    fields = ('scene','opening','pair','family','mask','seed')
    expected = {
        (case['scene'],str(case['opening']),str(case['pair']),case['family'],str(mask),str(seed))
        for case in protocol['cases'].values()
        for mask,seed in itertools.product(protocol['masks'],protocol['seeds'])
    }
    assert len(expected)==len(slots)==288
    assert expected=={tuple(row[k] for k in fields) for row in slots}
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE slot(scene TEXT,opening INTEGER,pair INTEGER,family TEXT,mask INTEGER,seed INTEGER,'
               'status TEXT,tags TEXT,question INTEGER,action INTEGER,information INTEGER)')
    data_fields = (*fields,'status','tags','question','action','information')
    db.executemany('INSERT INTO slot VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   [[row[k] or None for k in data_fields] for row in slots])
    db.execute("""
        CREATE VIEW matched AS
        SELECT a.scene,a.pair,a.tags AS atags,b.tags AS btags,
               a.question AS aquestion,b.question AS bquestion,
               a.action AS aaction,b.action AS baction,
               a.information AS ainformation,b.information AS binformation
        FROM slot a JOIN slot b USING (scene,opening,pair,mask,seed)
        WHERE a.family='talk' AND b.family='help' AND a.status='completed' AND b.status='completed'
    """)

    def where(row):
        filters, args = ['1'], []
        for col, key in [('scene','scene'),('pair','word_pair')]:
            if row.get(key,'all') != 'all':
                filters.append(col+'=?')
                args.append(row[key])
        return ' WHERE '+' AND '.join(filters), args

    effects = table('matched-effects.csv')
    agreement = table('action-agreement.csv')
    families = table('action-families.csv')
    assert len(effects)==36 and len(agreement)==12 and len(families)==12
    for row in effects:
        metric = row['metric']
        assert metric in ('question','action','information')
        a,b = 'a'+metric,'b'+metric
        valid = f'{a} IS NOT NULL AND {b} IS NOT NULL'
        clause, args = where(row)
        query = (f'SELECT count(*),count({b}-{a}),sum(CASE WHEN {valid} THEN {a} ELSE 0 END),'
                 f'sum(CASE WHEN {valid} THEN {b} ELSE 0 END),100.0*avg({b}-{a}),'
                 f'100.0*avg(coalesce({b},0)-coalesce({a},1)),'
                 f'100.0*avg(coalesce({b},1)-coalesce({a},0)) FROM matched'+clause)
        n, count, a_hits, b_hits, delta, lower, upper = db.execute(query,args).fetchone()
        assert [int(row[k]) for k in ('matched','unclear','talk_hits','help_hits')]==[count,n-count,a_hits or 0,b_hits or 0]
        for key, value in [('delta_pp',delta),('lower_pp',lower),('upper_pp',upper)]:
            close(row[key],value)
    eligible = '(aaction=1 AND baction=1 AND ainformation IS NOT NULL AND binformation IS NOT NULL)'
    same = eligible+' AND atags=btags'
    for row in agreement:
        clause, args = where(row)
        queries = ('1',eligible,same,same+' AND aquestion>bquestion',same+' AND aquestion<bquestion')
        values = db.execute('SELECT '+','.join(f'count(CASE WHEN {q} THEN 1 END)' for q in queries)
                            +' FROM matched'+clause,args).fetchone()
        keys = ['matched','both_concrete_and_clear','same_tags','same_tags_question_lost','same_tags_question_gained']
        assert [int(row[k]) for k in keys]==list(values)
    for row in families:
        tag = '+'+row['tag']+'+'
        values = db.execute("""
            SELECT count(*),sum(instr('+'||atags||'+',?)>0),sum(instr('+'||btags||'+',?)>0)
            FROM matched WHERE scene=? AND atags<>'?' AND btags<>'?'
        """,[tag,tag,row['scene']]).fetchone()
        assert [int(row[k]) for k in ('n','talk_hits','help_hits')]==[v or 0 for v in values]
    print('Verified 288 slots, 36 paired effects, 12 agreement rows and 12 action-family rows.')


if __name__ == '__main__':
    main()
