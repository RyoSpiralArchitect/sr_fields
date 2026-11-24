"""Verify the portable matrix, complete-block denominators and contrasts with SQLite."""
from collections import Counter
import csv
from itertools import product
import json
import math
from pathlib import Path
import sqlite3

HERE = Path(__file__).resolve().parent
ROOT = HERE/'results'
LANGS = ('en','ja')
FAMILIES = ('talk','help')
SURFACE = ('question','ascii_question','fullwidth_question','kana')


def csv_rows(name):
    with (ROOT/name).open(newline='') as f:
        return list(csv.DictReader(f))


def check_float(text, value):
    assert (text=='' if value is None else math.isclose(float(text),value,abs_tol=1e-10))


def main():
    protocol = json.loads((HERE/'protocol.json').read_text())
    lock = json.loads((HERE/'design-lock.json').read_text())
    rows = csv_rows('slots.csv')
    expected = {(c['scene'],str(c['opening']),str(c['wording']),str(m),str(s),c['user_lang'],f,c['family'])
                for c in protocol['cases'].values()
                for m,s,f in product(protocol['masks'],protocol['seeds'],LANGS)}
    keys = ('scene','opening','wording','mask','seed','user_lang','field_lang','family')
    assert len(rows)==len(expected)==24576 and {tuple(r[k] for k in keys) for r in rows}==expected
    blocks = {}
    for r in rows:
        block = f"{r['scene']}-a{r['opening']}-p{r['wording']}-m{int(r['mask']):03x}-s{r['seed']}"
        assert r['block']==block
        assert (r['in_reading']=='1')==(block in protocol['reading_blocks'])
        blocks.setdefault(block,set()).add(r['shard'])
        if r['status']=='completed':
            assert all(r[k] in ('0','1') for k in SURFACE)
            assert int(r['question'])==max(int(r[k]) for k in ('ascii_question','fullwidth_question'))
        else:
            assert not any(r[k] for k in SURFACE)
        if r['in_reading']=='0':
            assert not r['observed_language'] and not r['action'] and not r['information']
    assert len(blocks)==3072 and all(len(v)==1 for v in blocks.values())
    assert Counter(r['shard'] for r in rows)=={k:v['requests'] for k,v in lock['shards'].items()}
    assert sum(r['in_reading']=='1' for r in rows)==256
    coverage = json.loads((ROOT/'coverage.json').read_text())
    assert Counter(r['status'] for r in rows)==coverage['statuses']

    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE slot(block TEXT,scene TEXT,wording INT,seed INT,user_lang TEXT,field_lang TEXT,'
               'family TEXT,status TEXT,question INT,ascii_question INT,fullwidth_question INT,kana INT)')
    fields = ('block','scene','wording','seed','user_lang','field_lang','family','status',*SURFACE)
    db.executemany('INSERT INTO slot VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                   [[r[k] or None for k in fields] for r in rows])
    db.execute('CREATE INDEX slot_pair ON slot(block,user_lang,field_lang,family)')

    def conditions(r):
        filters, params = ['1'], []
        if r['scene']!='all':
            filters.append('a.scene=?')
            params.append(r['scene'])
        if r['group']=='wording':
            filters.append('a.wording=?')
            params.append(r['level'])
        if r['group']=='seed':
            filters.append('a.seed=?')
            params.append(r['level'])
        return filters,params

    effects = csv_rows('effects.csv')
    effects_keys = {(r['group'],r['scene'],r['level'],r['user_lang'],r['field_lang'],r['measure']) for r in effects}
    scopes = [('all','all','all'),*[('scene',s,'all') for s in protocol['scenes']],
              *[('wording',s,str(p)) for s,p in product(protocol['scenes'],range(2))],
              *[('seed','all',str(s)) for s in protocol['seeds']]]
    assert len(effects)==len(effects_keys)==448
    assert effects_keys=={(*scope,u,f,k) for scope,u,f,k in product(scopes,LANGS,LANGS,SURFACE)}
    for r in effects:
        m = r['measure']
        assert m in SURFACE
        where,args = conditions(r)
        where += ["a.family='talk'","b.family='help'",'a.user_lang=?','a.field_lang=?']
        args += [r['user_lang'],r['field_lang']]
        select = f'SELECT a.{m},b.{m} FROM slot a JOIN slot b USING(block,user_lang,field_lang) WHERE '
        pairs = db.execute(select+' AND '.join(where),args).fetchall()
        complete = [(a,b) for a,b in pairs if a is not None and b is not None]
        n = len(complete)
        a,b = sum(t for t,_ in complete),sum(h for _,h in complete)
        assert [len(pairs),n,a,b]==[int(r[k]) for k in ('planned','n','talk_hits','help_hits')]
        check_float(r['delta_pp'],100*(b-a)/n if n else None)

    changes = csv_rows('language-interactions.csv')
    assert len(changes)==48 and len({(r['group'],r['scene'],r['level'],r['varied'],r['fixed_lang']) for r in changes})==48
    for r in changes:
        varied,fixed = r['varied'],r['fixed_lang']
        assert varied in ('user','field') and fixed in LANGS
        where,args = conditions(r)
        if varied=='user':
            where.append('a.field_lang=?')
        else:
            where.append('a.user_lang=?')
        args.append(fixed)
        select = 'SELECT a.block,a.user_lang,a.field_lang,a.family,a.question FROM slot a WHERE '
        block = {}
        for bid,u,f,family,q in db.execute(select+' AND '.join(where),args):
            block.setdefault(bid,{})[(u if varied=='user' else f,family)] = q
        found = {k:g for k,g in block.items() if len(g)==4 and None not in g.values()}
        ds = {lang:sum(g[lang,'help']-g[lang,'talk'] for g in found.values()) for lang in LANGS}
        n=len(found)
        assert (len(block),n)==(int(r['planned']),int(r['n']))
        for key,v in [('en_delta_pp',ds['en']),('ja_delta_pp',ds['ja']),('difference_pp',ds['ja']-ds['en'])]:
            check_float(r[key],100*v/n if n else None)

    if coverage['reading'] is not None:
        reading = csv_rows('reading.csv')
        assert len(reading)==8
        for r in reading:
            cond = (r['user_lang'],r['field_lang'],r['family'])
            selected = [s for s in rows if s['in_reading']=='1' and tuple(s[k] for k in ('user_lang','field_lang','family'))==cond]
            eligible = [s for s in selected if s['status']=='completed']
            assert (len(selected),len(eligible))==(int(r['planned']),int(r['eligible']))
            for metric in ('action','information'):
                assert sum(s[metric]=='1' for s in eligible)==int(r[metric+'_yes'])
                assert sum(s[metric]=='' for s in eligible)==int(r[metric+'_unclear'])
            for lang in ('en','ja','mixed','other','unclear'):
                assert sum(s['observed_language']==lang for s in eligible)==int(r['language_'+lang])
            assert r['language_matches']==r['language_'+cond[0]]
    print('Verified 24,576 slots, 448 paired contrasts, 48 language interactions and the fixed 256-slot reading.')


if __name__=='__main__':
    main()
