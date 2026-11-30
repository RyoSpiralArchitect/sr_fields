"""Recount each comparison with a relational join over the portable slot table."""
import csv
import itertools
import json
import math
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
RESULTS = HERE/'results'


def table(name):
    with (RESULTS/name).open(newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    current = json.loads((HERE/'protocol.json').read_text())
    previous = json.loads((HERE.parent/'dialogue-action/protocol.json').read_text())
    assert all(current[key]==previous[key] for key in ('cases','model','masks'))
    assert len(set(current['seeds']))==12 and not set(current['seeds']) & set(previous['seeds'])
    expected = {(r['scene'],str(r['opening']),str(r['pair']),r['family'],str(m),str(s))
                for r in current['cases'].values()
                for m,s in itertools.product(current['masks'],current['seeds'])}
    slots = table('slots.csv')
    fields = ('scene','opening','pair','family','mask','seed')
    assert len(slots)==len(expected)==1152
    assert {tuple(r[field] for field in fields) for r in slots}==expected
    for row in slots:
        block = f"{row['scene']}-a{row['opening']}-p{row['pair']}-m{int(row['mask']):03x}-s{row['seed']}"
        assert row['block']==block
        assert (row['in_reading']=='1')==(block in current['reading_blocks'])
        if row['in_reading']=='0' or row['status']!='completed':
            assert not row['action'] and not row['information']
        if row['status']=='completed':
            assert row['question'] in ('0','1')
    assert sum(r['in_reading']=='1' for r in slots)==288

    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE slots(scene TEXT,opening INT,pair INT,family TEXT,mask INT,seed INT,'
               'status TEXT,in_reading INT,question INT,action INT,information INT)')
    columns = (*fields,'status','in_reading','question','action','information')
    db.executemany('INSERT INTO slots VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   [[r[k] or None for k in columns] for r in slots])
    effects = table('effects.csv')
    keys = {(r['group'],r['scene'],r['level'],r['metric']) for r in effects}
    expected_keys = {(g,s,v,m) for g,s,v in [('overall','all','all'),
            *[('scene',s,'all') for s in ('deadline','guitar')],
            *[('wording',s,str(p)) for s,p in itertools.product(('deadline','guitar'),range(3))]]
            for m in ('question','action','information')}
    expected_keys |= {('seed','all',str(s),'question') for s in current['seeds']}
    expected_keys |= {('mask','all',str(m),'question') for m in current['masks']}
    assert len(keys)==len(effects)==43 and keys==expected_keys
    for r in effects:
        metric = r['metric']
        where = ["t.family='talk'","h.family='help'","t.status='completed'","h.status='completed'"]
        args = []
        if r['scene']!='all':
            where.append('t.scene=?')
            args.append(r['scene'])
        if r['group'] in ('wording','seed','mask'):
            column = {'wording':'pair','seed':'seed','mask':'mask'}[r['group']]
            where.append(f't.{column}=?')
            args.append(r['level'])
        if metric!='question':
            where.append('t.in_reading=1')
        select = f'SELECT t.{metric},h.{metric} FROM slots t JOIN slots h USING(scene,opening,pair,mask,seed) WHERE '
        pairs = list(db.execute(select+' AND '.join(where),args))
        clean = [(a,b) for a,b in pairs if a is not None and b is not None]
        counts = [len(pairs),len(clean),len(pairs)-len(clean),sum(a for a,b in clean),sum(b for a,b in clean)]
        assert counts==[int(r[k]) for k in ('eligible_pairs','scored_pairs','unclear_pairs','talk_hits','help_hits')]
        if clean:
            assert math.isclose(float(r['delta_pp']),100*(counts[-1]-counts[-2])/len(clean),abs_tol=1e-10)
        else:
            assert r['delta_pp']==''
    print('Verified 1,152 slots, the 288-slot reading sample and all 43 comparisons in SQLite.')


if __name__ == '__main__':
    main()
