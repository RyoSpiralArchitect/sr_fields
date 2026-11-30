"""Independently reconstruct coverage and the paired results from the slot table."""
from collections import Counter
import csv
import itertools
import json
import math
from pathlib import Path
import sqlite3
import statistics

HERE = Path(__file__).resolve().parent


def csv_rows(name):
    with (HERE/'results'/name).open(newline='') as handle:
        return list(csv.DictReader(handle))


def close(text, value):
    assert text=='' if value is None else math.isclose(float(text), value, abs_tol=1e-10)


def main():
    protocol = json.loads((HERE/'protocol.json').read_text())
    prior = json.loads((HERE.parent/'dialogue-action/protocol.json').read_text())
    fields = ('scene','opening','pair','family','mask','seed')
    new_scenes = protocol['new_scenes']
    references = protocol['reference_scenes']
    assert len(new_scenes)==6 and set(references)=={'deadline','guitar'}
    assert all(protocol['cases'][k]==v for k,v in prior['cases'].items())
    known_endings = {
        (case['pair'],case['family']):case['input'].splitlines()[1:]
        for case in prior['cases'].values()
    }
    assert all(case['input'].splitlines()[1:]==known_endings[case['pair'],case['family']]
               for case in protocol['cases'].values())
    expected = {(c['scene'],str(c['opening']),str(c['pair']),c['family'],str(mask),str(seed))
                for c in protocol['cases'].values()
                for mask,seed in itertools.product(protocol['masks'],protocol['seeds'])}
    slots = csv_rows('slots.csv')
    assert len(expected)==len(slots)==2304
    assert {tuple(row[k] for k in fields) for row in slots}==expected
    selection = set(protocol['reading_blocks'])
    selected_cells = Counter()
    selected_seeds = Counter()
    for row in slots:
        block = f"{row['scene']}-a{row['opening']}-p{row['pair']}-m{int(row['mask']):03x}-s{row['seed']}"
        assert row['block']==block
        assert (row['in_reading']=='1')==(block in selection)
        if block in selection:
            assert row['scene'] in new_scenes
            if row['family']=='talk':
                selected_cells[block.rsplit('-s',1)[0]] += 1
                selected_seeds[row['scene'],row['seed']] += 1
        elif row['action'] or row['information']:
            raise ValueError('Unsampled reply has a semantic label')
    assert len(selected_cells)==144 and set(selected_cells.values())=={1}
    assert len(selected_seeds)==36 and set(selected_seeds.values())=={4}

    saved = json.loads((HERE/'results/coverage.json').read_text())
    assert saved['statuses']==dict(Counter(row['status'] for row in slots))
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE slot(scene TEXT,opening INT,pair INT,family TEXT,mask INT,seed INT,'
               'status TEXT,in_reading INT,question INT,action INT,information INT)')
    fields += ('status','in_reading','question','action','information')
    db.executemany('INSERT INTO slot VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   [[row[k] or None for k in fields] for row in slots])

    def matched(scenes, level, seed, metric):
        assert metric in ('question','information','action')
        where = ["a.family='talk'","b.family='help'","a.status='completed'","b.status='completed'"]
        where.append('a.scene IN ('+','.join('?' for _ in scenes)+')')
        args = list(scenes)
        if level!='all':
            where.append('a.pair=?')
            args.append(level)
        if seed!='all':
            where.append('a.seed=?')
            args.append(seed)
        if metric!='question':
            where.append('a.in_reading=1')
        query = f'SELECT a.scene,a.{metric},b.{metric} FROM slot a JOIN slot b USING(scene,opening,pair,mask,seed) WHERE '
        return db.execute(query+' AND '.join(where),args).fetchall()

    def check(row, pairs):
        complete = [(a,b) for _,a,b in pairs if a is not None and b is not None]
        n = len(complete)
        talk,help_ = sum(a for a,_ in complete),sum(b for _,b in complete)
        fields = ('eligible_pairs','scored_pairs','unclear_pairs','talk_hits','help_hits')
        assert [int(row[k]) for k in fields]==[len(pairs),n,len(pairs)-n,talk,help_]
        delta = 100*(help_-talk)/n if n else None
        close(row['delta_pp'],delta)
        return delta

    scene_rows = csv_rows('scene-effects.csv')
    means = csv_rows('new-scene-summary.csv')
    assert len(scene_rows)==80 and len(means)==9
    assert len({(r['scene'],r['wording'],r['metric']) for r in scene_rows})==80
    assert len({(r['seed'],r['metric']) for r in means})==9
    for row in scene_rows:
        check(row,matched([row['scene']],row['wording'],'all',row['metric']))
    for row in means:
        pairs = matched(new_scenes,'all',row['seed'],row['metric'])
        check(row,pairs)
        deltas = []
        for scene in new_scenes:
            complete = [(a,b) for s,a,b in pairs if s==scene and a is not None and b is not None]
            if complete:
                deltas.append(100*statistics.fmean(b-a for a,b in complete))
        assert [int(row[k]) for k in ('scenes_observed','negative','zero','positive')]==[
            len(deltas),sum(d<0 for d in deltas),sum(d==0 for d in deltas),sum(d>0 for d in deltas)]
        close(row['mean_pp'],statistics.fmean(deltas) if len(deltas)==len(new_scenes) else None)
        close(row['min_scene_pp'],min(deltas) if deltas else None)
        close(row['max_scene_pp'],max(deltas) if deltas else None)
    print('Verified 2,304 slots, 288 reading slots, 80 scene contrasts and 9 equal-scene summaries.')


if __name__=='__main__':
    main()
