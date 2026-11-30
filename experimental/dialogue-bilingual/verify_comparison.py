"""Check paired bilingual aggregates against the per-slot table with SQLite."""
from collections import Counter
import csv
from itertools import product
import json
import math
from pathlib import Path
import sqlite3
from statistics import median

HERE = Path(__file__).resolve().parent
BASE = HERE/'results'
RESULTS = BASE/'model-comparison'
LANGS = ('en','ja')
FAMILIES = ('talk','help')
MODELS = ('mini','luna')
MARKERS = ('question','ascii_question','fullwidth_question','kana')
SEMANTIC = ('action','information')
OBSERVED_LANGUAGES = ('en','ja','mixed','other','unclear')
KEYS = ('block','scene','opening','wording','mask','seed','user_lang','field_lang','family','shard','in_reading')


def read_csv(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def equals(row, **expected):
    for key, value in expected.items():
        text = row[key]
        assert (not text if value is None else math.isclose(float(text),value,abs_tol=1e-10)), (key,text,value)


def filter_scope(row):
    filters, args = [], []
    if row.get('scene','all')!='all':
        filters.append('t.scene=?')
        args.append(row['scene'])
    group = row.get('group','all')
    if group in ('wording','seed','mask'):
        filters.append(f't.{group}=?')
        args.append(int(row['level'],16 if group=='mask' else 10))
    return filters,args


def select_pairs(db, metric, filters, args, extra=()):
    assert metric in (*MARKERS,*SEMANTIC)
    columns = [*extra,*(f'{alias}.{model}_{metric}' for model,alias in product(MODELS,('t','h')))]
    where = ['t.family=\'talk\'','h.family=\'help\'',*filters]
    return db.execute(f"SELECT {','.join(columns)} FROM slots t JOIN slots h USING(block,user_lang,field_lang) "
                      f"WHERE {' AND '.join(where)}",args).fetchall()


def check_effect(row, pairs):
    valid = [v for v in pairs if None not in v]
    t0, h0, t1, h1 = (sum(v[i] for v in valid) for i in range(4))
    n = len(valid)
    equals(row,planned=len(pairs),n=n,mini_talk=t0,mini_help=h0,luna_talk=t1,luna_help=h1,
           mini_delta_pp=100*(h0-t0)/n if n else None,luna_delta_pp=100*(h1-t1)/n if n else None,
           shift_pp=100*(h1-t1-h0+t0)/n if n else None)


def main():
    protocol = json.loads((HERE/'protocol.json').read_text())
    coverage = json.loads((RESULTS/'coverage.json').read_text())
    slots = read_csv(RESULTS/'slots.csv')
    prior = {tuple(r[k] for k in KEYS):r for r in read_csv(BASE/'slots.csv')}
    assert len(slots)==len(prior)==coverage['planned_per_model']==24576
    assert {tuple(r[k] for k in KEYS) for r in slots}==prior.keys()
    assert sum(r['in_reading']=='1' for r in slots)==256
    for r in slots:
        baseline = prior[tuple(r[k] for k in KEYS)]
        for key in ('status',*MARKERS):
            assert baseline[key]==r[f'mini_{key}']
        for model in MODELS:
            measured = r[f'{model}_status']=='completed'
            if measured:
                assert all(r[f'{model}_{key}'] in ('0','1') for key in MARKERS)
                assert len(r[f'{model}_chars']) and int(r[f'{model}_chars'])>0
                assert r[f'{model}_question']==max(r[f'{model}_ascii_question'], r[f'{model}_fullwidth_question'])
            else:
                assert not any(r[f'{model}_{key}'] for key in (*MARKERS,'chars'))
            if measured and r['in_reading']=='1':
                assert r[f'{model}_observed_language'] in OBSERVED_LANGUAGES
            else:
                assert not any(r[f'{model}_{key}'] for key in (*SEMANTIC,'observed_language'))
    for model in MODELS:
        assert Counter(r[f'{model}_status'] for r in slots)==coverage['models'][model]['statuses']

    counts = ('opening','wording','mask','seed','in_reading',
              *(f'{m}_{key}' for m,key in product(MODELS,(*MARKERS,*SEMANTIC,'chars'))))
    names = [k+(' INTEGER' if k in counts else ' TEXT') for k in slots[0]]
    db = sqlite3.connect(':memory:')
    db.execute(f"CREATE TABLE slots({','.join(names)})")
    db.executemany(f"INSERT INTO slots VALUES ({','.join('?' for _ in names)})",
                   [tuple(v if v else None for v in r.values()) for r in slots])
    db.execute('CREATE UNIQUE INDEX by_cell ON slots(block,user_lang,field_lang,family)')

    effects = read_csv(RESULTS/'effects.csv')
    scope_keys = [('all','all','all'),*[('scene',s,'all') for s in protocol['scenes']],
                  *[('wording',s,str(p)) for s,p in product(protocol['scenes'],range(2))],
                  *[('seed','all',str(s)) for s in protocol['seeds']],
                  *[('mask','all',f'{m:03x}') for m in protocol['masks']]]
    expected = {(*scope,u,f,k) for scope,u,f,k in product(scope_keys,LANGS,LANGS,MARKERS)}
    assert len(effects)==len(expected)==960
    assert {tuple(r[k] for k in ('group','scene','level','user_lang','field_lang','measure')) for r in effects}==expected
    for row in effects:
        filters, args = filter_scope(row)
        filters.extend(['t.user_lang=?','t.field_lang=?'])
        args.extend([row['user_lang'],row['field_lang']])
        check_effect(row,select_pairs(db,row['measure'],filters,args))

    interactions = read_csv(RESULTS/'language-interactions.csv')
    expected = {(*scope,v,f) for scope,v,f in product(scope_keys,('user','field'),LANGS)
                if scope[0] in ('all','scene','seed')}
    assert len(interactions)==len(expected)==48
    assert {tuple(r[k] for k in ('group','scene','level','varied','fixed_lang')) for r in interactions}==expected
    for row in interactions:
        filters, args = filter_scope(row)
        varied = row['varied']+'_lang'
        fixed = 'field_lang' if varied=='user_lang' else 'user_lang'
        filters.append(f't.{fixed}=?')
        args.append(row['fixed_lang'])
        grouped = {}
        for block, lang, mt, mh, lt, lh in select_pairs(db,'question',filters,args,('t.block',f't.{varied}')):
            pair = grouped.setdefault(block,{})
            if None not in (mt,mh,lt,lh):
                pair[lang] = (mh-mt,lh-lt)
        common = [v for v in grouped.values() if set(v)==set(LANGS)]
        mini, luna = (sum(g['ja'][i]-g['en'][i] for g in common) for i in range(2))
        n = len(common)
        equals(row,n=n,planned=len(grouped),mini_interaction_pp=100*mini/n if n else None,
               luna_interaction_pp=100*luna/n if n else None,shift_pp=100*(luna-mini)/n if n else None)

    responses = read_csv(RESULTS/'response-levels.csv')
    reading = read_csv(RESULTS/'reading.csv')
    conditions = set(product(LANGS,LANGS,FAMILIES))
    assert len(responses)==9 and len(reading)==16
    assert {(r['user_lang'],r['field_lang'],r['family']) for r in responses}==conditions|{('all','all','all')}
    assert {(r['model'],r['user_lang'],r['field_lang'],r['family']) for r in reading}=={
        (m,*c) for m,c in product(MODELS,conditions)}
    for row in responses:
        q = ('user_lang','field_lang','family')
        selected = [r for r in slots if row['user_lang']=='all' or all(row[k]==r[k] for k in q)]
        eligible = [r for r in selected if r['mini_status']==r['luna_status']=='completed']
        counts = Counter((r['mini_question'],r['luna_question']) for r in eligible)
        equals(row,planned=len(selected),n=len(eligible),both_question=counts['1','1'],
               mini_only_question=counts['1','0'],luna_only_question=counts['0','1'],neither_question=counts['0','0'])
        for model in MODELS:
            equals(row,**{f'{model}_eligible':sum(r[f'{model}_status']=='completed' for r in selected),
                         f'{model}_median_chars':median(int(r[f'{model}_chars']) for r in eligible) if eligible else None})
    for row in reading:
        model = row['model']
        sample = [r for r in slots if r['in_reading']=='1'
                  and all(r[k]==row[k] for k in ('user_lang','field_lang','family'))]
        valid = [r for r in sample if r[f'{model}_status']=='completed']
        languages = Counter(r[f'{model}_observed_language'] for r in valid)
        equals(row,planned=len(sample),eligible=len(valid),language_matches=languages[row['user_lang']],
               **{f'language_{lang}':languages[lang] for lang in OBSERVED_LANGUAGES})
        for metric in SEMANTIC:
            counts = Counter(r[f'{model}_{metric}'] for r in valid)
            equals(row,**{f'{metric}_yes':counts['1'],f'{metric}_unclear':counts['']})
    semantic = read_csv(RESULTS/'reading-effects.csv')
    assert len(semantic)==12 and {(r['user_lang'],r['field_lang'],r['measure']) for r in semantic}==set(
        product(LANGS,(*LANGS,'all'),SEMANTIC))
    for row in semantic:
        filters, args = ['t.in_reading=1','t.user_lang=?'], [row['user_lang']]
        if row['field_lang']!='all':
            filters.append('t.field_lang=?')
            args.append(row['field_lang'])
        check_effect(row,select_pairs(db,row['measure'],filters,args))

    print('Verified 24,576 aligned slots, 960 matched contrasts, 48 language interactions and both reading arms.')


if __name__=='__main__':
    main()
