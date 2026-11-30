"""Independently check all paired estimates from the portable slot table."""
import csv
import json
import math
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
protocol = json.loads((HERE/'protocol.json').read_text())
coverage = json.loads((HERE/'results/coverage.json').read_text())

def table(name):
    with (HERE/'results'/name).open() as handle:
        return list(csv.DictReader(handle))

rows = table('slots.csv')
expected = {(c['scene'],str(c['a']),str(c['b']),str(c['intent']),str(m),str(s))
            for c in protocol['cases'].values() for m in protocol['masks'] for s in protocol['seeds']}
keys = ('scene','a','b','intent','mask','seed')
assert len(rows) == len(expected) == 4608
assert {tuple(r[k] for k in keys) for r in rows} == expected
assert sum(coverage['statuses'].values()) == len(rows)
db = sqlite3.connect(':memory:')
metrics = {'question','invitation','uncertainty','words'}
db.execute('CREATE TABLE slot(scene TEXT,a INT,b INT,intent INT,mask INT,seed INT,status TEXT,question INT,invitation INT,uncertainty INT,words INT,PRIMARY KEY(scene,a,b,intent,mask,seed))')
columns = [*keys,'status','question','invitation','uncertainty','words']
db.executemany('INSERT INTO slot VALUES(?,?,?,?,?,?,?,?,?,?,?)',
               [[r[k] or None for k in columns] for r in rows])
contrasts = table('contrasts.csv')
assert len(contrasts)==704
assert len({tuple(r[k] for k in ('contrast','a','b','seed','measure')) for r in contrasts})==704
for r in contrasts:
    measure = r['measure']
    assert measure in metrics
    conditions = ['status=?','a=?']
    args = ['completed',int(r['a'])]
    if r['seed']!='all':
        conditions.append('seed=?')
        args.append(int(r['seed']))
    kind = r['contrast']
    b = int(r['b'])
    if kind.endswith('_action_minus_listen'):
        conditions.append('scene=?')
        args.append(kind.split('_')[0])
        sign = '(2*intent-1)'
        cells = 2
    else:
        sign = "(2*intent-1)*(CASE WHEN scene='guitar' THEN 1 ELSE -1 END)"
        cells = 4
    if kind=='change_in_scene_gap_from_b0':
        conditions.append('b IN (0,?)')
        sign += '*(CASE WHEN b=0 THEN -1 ELSE 1 END)'
        cells = 8
    else:
        conditions.append('b=?')
    args.append(b)
    q = f'SELECT count(*),avg(d) FROM (SELECT sum({measure}*{sign}) d FROM slot WHERE '
    q += ' AND '.join(conditions)+' GROUP BY mask,seed HAVING count(*)=?)'
    n, delta = db.execute(q,[*args,cells]).fetchone()
    assert n==int(r['n'])
    if n:
        assert math.isclose(float(r['delta']),delta*(1 if measure=='words' else 100),abs_tol=1e-10)
    else:
        assert not r['delta']

rates = table('question-rates.csv')
assert len(rates)==48
for r in rates:
    n, hits = db.execute('SELECT count(*),coalesce(sum(question),0) FROM slot WHERE scene=? AND a=? AND b=? AND intent=? AND status=?',
                         [r['scene'],r['a'],r['b'],r['intent'],'completed']).fetchone()
    assert (n,hits)==(int(r['n']),int(r['questions']))
print('Verified 4,608 slots, 704 contrasts and 48 rates with SQLite.')
