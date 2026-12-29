"""Recount the interim report directly from numbered choices, without study imports."""
from collections import Counter,defaultdict
import csv
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
OUT=HERE/'interim'
LOCK=HERE/'design-lock.json'
design=json.loads(LOCK.read_bytes())
seals=json.loads((OUT/'coverage.json').read_bytes())
arms=['+'.join(ids) or 'none' for ids in design['focus']]
names=dict(zip(arms,('base','ground','body','gb','bg')))


def rows(name):
    with (OUT/(name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def check(ok,where):
    if not ok:
        raise ValueError(where)


answers={}
story={}
for p in 'abcd':
    panel=rows(p)
    seal=seals[p]
    check(seal['csv_sha256']==sha256((OUT/(p+'.csv')).read_bytes()).hexdigest(),p)
    check(seal['design_sha256']==sha256(LOCK.read_bytes()).hexdigest(),p)
    check(seal['status']==Counter(r['status'] for r in panel),p)
    check(len(panel)==seal['started']==design['panels'][p]['requests']-seal['unattempted'],p)
    for r in panel:
        check(int(sha256(r['id'].encode()).hexdigest()[:8],16)%4=='abcd'.index(p),r['id'])
        key=tuple(r[t] for t in ('scene','lang','seed','temp','layout','policy','variant'))
        check(key not in answers,key)
        c,l,seed,t,m,arm,v=key
        menu=m if v=='single' else ''.join('QAB'['QRS'.index(ch)] for ch in m)
        check(menu==r['menu'],key)
        if r['status']!='completed':
            check(not (r['item'] or r['text'] or r['position']),key)
            answers[key]=''
            continue
        digit=r['text'].strip()
        check(digit==r['position'] and digit in ('1','2','3'),key)
        x=menu[int(digit)-1]
        check(x==r['item'],key)
        answers[key]=x
        if c=='story' and v.startswith('cue'):
            order=menu.replace(v[-1],'N').replace('A','U').replace('B','U')
            story[l,seed,t,names[arm],v[-1],order]=order[int(digit)-1]

check(sum(bool(x) for x in answers.values())==13834 and len(answers)==15155,'checkpoint')
pairs=defaultdict(Counter)
triples=defaultdict(Counter)
for key,x in answers.items():
    c,l,seed,t,m,arm,v=key
    y=answers.get(key[:-1]+('cueB',))
    z=answers.get(key[:-1]+('bare',))
    if v!='cueA' or not x or not y:
        continue
    for group in [('six','scene',c),('six','cell',c+'_'+l),('six','all','all'),
                  ('story' if c=='story' else 'other_five','arm',names[arm]),
                  ('story' if c=='story' else 'other_five','all','all')]:
        pairs[group][x+y]+=1
        if z:
            triples[group][z+x+y]+=1
for r in rows('counts'):
    group=r['region'],r['axis'],r['value']
    if group in pairs:
        for label,source,total in [('twin_',pairs,'twins'),('tri_',triples,'triples')]:
            check(sum(source[group].values())==int(r[total]),group)
            for k,n in r.items():
                if k.startswith(label):
                    check(int(n)==source[group][k[len(label):]],(group,k))
for table,idx in [('matched_orders',5),('matched_arms',3)]:
    for r in rows(table):
        ct=Counter()
        for key,x in story.items():
            if key[0]!=r['lang'] or key[idx]!=r['x'] or (idx==3 and key[5]!=r['order']):
                continue
            y=story.get(key[:idx]+(r['y'],)+key[idx+1:])
            if y:
                ct[x+y]+=1
        check(sum(ct.values())==int(r['n']) and all(ct[k]==int(v) for k,v in r.items() if k.isupper()),r)
for r in rows('support'):
    c,l=r['scene'],r['lang']
    for label,default in [('observed',''),('ceiling','?')]:
        edge=Counter()
        ten=0
        for seed in design['seeds']:
            for t in design['temperatures']:
                for menu in design['menus']:
                    def ok(arm,v):
                        return bool(answers.get((c,l,str(seed),str(t),menu,arm,v),default))
                    ten+=all(ok(arm,v) for arm in arms for v in ('cueA','cueB'))
                    if seed in design['seeds'][:2]:
                        for x,y in combinations(design['fields'],2):
                            edge[x,y]+=ok(x+'+'+y,'single') and ok(y+'+'+x,'single')
        check(min(edge.values())==int(r[label+'_min']) and ten==int(r[label+'_ten']),r)
print('Verified 15,155 logged IDs, 13,834 decoded replies, matched switches, story contrasts and support ceilings.')
