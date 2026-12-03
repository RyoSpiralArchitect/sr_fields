"""Check the portable sweep measurements and paired tables independently with SQLite."""
from collections import Counter, defaultdict
import csv
from itertools import product
import json
import math
from pathlib import Path
import sqlite3
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prepare import load_frozen, slot_rows

RESULTS = HERE/'results'
MODELS = ('mini','luna')
LANGS = ('en','ja')
WEIGHTS = {'help_minus_talk':(.25,.25,.25,.25),'scope':(-.5,.5,-.5,.5),'cue':(-.5,-.5,.5,.5),
           'scope_at_now':(-1,1,0,0),'scope_at_first':(0,0,-1,1),'cue_at_what':(-1,0,1,0),
           'cue_at_part':(0,-1,0,1),'cue_by_scope':(1,-1,-1,1)}


def rows(name):
    with (RESULTS/name).open(newline='') as f:
        return list(csv.DictReader(f))


def check(row, **expected):
    for column,value in expected.items():
        actual = row[column]
        assert actual=='' if value is None else math.isclose(float(actual),value,abs_tol=1e-10), (column,actual,value)


def percent(x):
    return 100*sum(x)/len(x) if x else None


def main():
    p,lock = load_frozen()
    planned = {r['id']:r for r in slot_rows(p)}
    features = rows('slots.csv')
    assert len(features)==len(planned)==lock['requests']==49152
    assert {r['id'] for r in features}==planned.keys()
    cohorts = {s:k for k,v in p['cohorts'].items() for s in v}
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE states(id TEXT PRIMARY KEY,block TEXT,scene TEXT,cohort TEXT,u TEXT,f TEXT,model TEXT,'
               'temp INT,cue TEXT,scope TEXT,family TEXT,status TEXT,q INT,chars INT)')
    columns = ('id','block','scene','user_lang','field_lang','model','temp','cue','scope','family')
    records = []
    for feature in features:
        slot = planned[feature['id']]
        q,n = feature['question'],feature['chars']
        if feature['status']=='completed':
            assert q in ('0','1') and int(n)>0
        else:
            assert not q and not n
        record = [slot[k] for k in columns]
        record.insert(3,cohorts[slot['scene']])
        records.append((*record,feature['status'],q or None,n or None))
    db.executemany('INSERT INTO states VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',records)
    support = json.loads((RESULTS/'coverage.json').read_text())
    assert support['requests_sha256']==lock['requests_sha256']
    for model in MODELS:
        actual = dict(db.execute('SELECT status,COUNT(*) FROM states WHERE model=? GROUP BY status',(model,)))
        assert actual==support['models'][model]['statuses']

    terms = [f"SUM(CASE WHEN cue='{cue}' AND scope='{scope}' THEN q*"
             "(CASE WHEN family='help' THEN 1 ELSE -1 END) ELSE 0 END)"
             for cue,scope in product(('now','first'),('what','part'))]
    query = 'SELECT block, model, temp, '+','.join(terms)+' FROM states GROUP BY block,model,temp HAVING COUNT(q)=8'
    complete = {(b,m,t):ds for b,m,t,*ds in db.execute(query)}
    groups = defaultdict(list)
    for b,s,c,u,f in db.execute('SELECT DISTINCT block,scene,cohort,u,f FROM states'):
        for view,label in [('overall','all'),('cohort',c),('scene',s)]:
            groups[view,label,u,f].append(b)
            groups[view,label,u,'all'].append(b)
    indices = {str(value):i for i,value in enumerate(p['temperature'])}

    def score(block,model,temp,measure):
        return sum(x*w for x,w in zip(complete[block,model,temp],WEIGHTS[measure],strict=True))

    estimates = rows('matched-effects.csv')
    identifiers = ('view','label','user_lang','field_lang')
    expected = {(*group,t,m) for group,t,m in product(groups,indices,WEIGHTS)}
    assert len(estimates)==len(expected) and {tuple(r[k] for k in (*identifiers,'temp','measure')) for r in estimates}==expected
    for r in estimates:
        possible = groups[tuple(r[k] for k in identifiers)]
        temp = indices[r['temp']]
        common = [b for b in possible if all((b,m,temp) in complete for m in MODELS)]
        a,b = ([score(k,m,temp,r['measure']) for k in common] for m in MODELS)
        check(r,n=len(common),planned=len(possible),mini_pp=percent(a),luna_pp=percent(b),
              mini_complete=sum((k,'mini',temp) in complete for k in possible),
              luna_complete=sum((k,'luna',temp) in complete for k in possible),
              luna_minus_mini_pp=percent([y-x for x,y in zip(a,b)]))
    changes = rows('temperature-changes.csv')
    expected = {key for key in expected if key[-2]!='0.8'}
    assert len(changes)==len(expected) and {tuple(r[k] for k in (*identifiers,'temp','measure')) for r in changes}==expected
    for r in changes:
        possible = groups[tuple(r[k] for k in identifiers)]
        temp, ref = indices[r['temp']],indices['0.8']
        common = [b for b in possible if all((b,m,t) in complete for m,t in product(MODELS,(temp,ref)))]
        a,b = ([score(k,m,temp,r['measure'])-score(k,m,ref,r['measure']) for k in common] for m in MODELS)
        check(r,n=len(common),planned=len(possible),reference_temp=0.8,mini_change_pp=percent(a),luna_change_pp=percent(b),
              gap_change_pp=percent([y-x for x,y in zip(a,b)]))

    surface = rows('response-levels.csv')
    assert len(surface)==96
    for r in surface:
        params = [r['model'],indices[r['temp']],r['user_lang'],r['field_lang']]
        expr = 'model=? AND temp=? AND u=? AND f=?'
        if r['cohort']!='all':
            expr += ' AND cohort=?'
            params.append(r['cohort'])
        found = db.execute('SELECT q,chars FROM states WHERE '+expr,params).fetchall()
        valid = [(q,n) for q,n in found if q is not None]
        check(r,planned=len(found),eligible=len(valid),question=sum(q for q,_ in valid),
              question_rate_pp=percent([q for q,_ in valid]),median_chars=median(n for _,n in valid) if valid else None)

    seed_groups = defaultdict(list)
    for block,model,i,u,f,cue,scope,family,q in db.execute('SELECT block,model,temp,u,f,cue,scope,family,q FROM states'):
        seed_groups[model,i,u,f,block.rsplit('-s',1)[0],cue,scope,family].append(q)
    repetition = defaultdict(Counter)
    for key,g in seed_groups.items():
        assert len(g)==3
        counts = repetition[key[:4]]
        counts['planned']+=1
        if None not in g:
            counts['eligible']+=1
            counts['mixed_question']+=int(len(set(g))>1)
    repeated = rows('repeated-draws.csv')
    assert len(repeated)==len(repetition)==32
    for r in repeated:
        observed = repetition[r['model'],indices[r['temp']],r['user_lang'],r['field_lang']]
        check(r,**observed)
        assert sum(int(r[f'distinct_{i}']) for i in range(1,4))==observed['eligible']

    if (RESULTS/'reading-slots.csv').exists():
        selected = rows('reading-slots.csv')
        assert len(selected)==1024 and {r['id'] for r in selected}=={
            key for key,r in planned.items() if r['block'] in p['reading_blocks']}
        reading = json.loads((RESULTS/'reading.json').read_text())
        paired = defaultdict(dict)
        for r in selected:
            s = planned[r['id']]
            b = tuple(s[k] for k in ('model','temp','user_lang','block','cue','scope'))
            paired[b][s['family']] = r
        strata = defaultdict(list)
        for b,cells in paired.items():
            assert set(cells)=={'talk','help'}
            strata[b[:3]].append((cells['talk'],cells['help']))
        measures = ('information','action','open_action')
        readers = ('reader-41','reader-sol','agree')
        for metric in reading['agreement']:
            name = metric['metric']
            assert name in measures
            actual = Counter((r['reader-41_'+name] or 'missing')+'_'+(r['reader-sol_'+name] or 'missing') for r in selected)
            assert actual==metric['category_counts']
            for r in selected:
                a,b = r['reader-41_'+name],r['reader-sol_'+name]
                assert r['agree_'+name]==(a if a==b and a in ('yes','no') else '')
        semantic = rows('reading-effects.csv')
        expected = {(*key,reader,measure) for key,reader,measure in product(strata,readers,measures)}
        assert len(semantic)==len(expected) and {
            (r['model'],indices[r['temp']],r['user_lang'],r['reader'],r['measure']) for r in semantic}==expected
        for r in semantic:
            group = strata[r['model'],indices[r['temp']],r['user_lang']]
            key = r['reader']+'_'+r['measure']
            usable = [(t[key]=='yes',h[key]=='yes') for t,h in group if {t[key],h[key]}<={'yes','no'}]
            check(r,planned=len(group),n=len(usable),talk=sum(a for a,_ in usable),help=sum(b for _,b in usable),
                  help_minus_talk_pp=percent([b-a for a,b in usable]))
    print(f'Verified {len(features):,} slots, {len(estimates):,} model contrasts and {len(changes):,} temperature contrasts.')


if __name__=='__main__':
    main()
