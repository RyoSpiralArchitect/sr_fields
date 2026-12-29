"""Recount raw digits and independently reconstruct all scene-level pair contrasts."""
import csv
import hashlib
from collections import Counter, defaultdict
from itertools import combinations, permutations, product
import json
from pathlib import Path
from statistics import mean

HERE=Path(__file__).resolve().parent
RESULTS=HERE/'results'
LOCK=json.loads((HERE/'design-lock.json').read_text())
NAMES=LOCK['fields']
ROLES='QRS'
EDGES=list(combinations(NAMES,2))
SCENES=json.loads((HERE/'prompts.json').read_text())
PRIOR={frozenset(v) for v in LOCK['prior_pairs'].values()}


def read(path):
    with path.open(newline='') as f:
        yield from csv.DictReader(f)


def check(test,detail):
    if not test:
        raise ValueError(detail)


def close(x,y):
    check(abs(float(x)-y)<0.0000006,(x,y))


def responses():
    data=defaultdict(dict)
    for panel,receipt in LOCK['panels'].items():
        folder=RESULTS/panel
        seal=json.loads((folder/'coverage.json').read_text())
        source=folder/'observations.csv'
        check(hashlib.sha256(source.read_bytes()).hexdigest()==seal['observations_sha256'],panel)
        check(receipt['inventory_sha256']==seal['inventory_sha256'],panel)
        states=Counter()
        for row in read(source):
            states[row['status']]+=1
            key=row['split'],row['scene'],row['lang'],row['menu'],int(row['seed']),float(row['temp'])
            arm=tuple(row['policy'].split('+')) if row['policy']!='none' else ()
            check(arm not in data[key],key)
            choice=None
            if row['status']=='completed':
                pos=int(row['text'].strip())
                check(pos in (1,2,3) and int(row['position'])==pos,key)
                choice=row['menu'][pos-1]
            check((choice or "")==row['item'],key)
            data[key][arm]=choice
        check(states==seal['request_status'] and states.total()==receipt['requests']==seal['attempted'],panel)
    keys={(f,c,l,''.join(m),seed,t) for f in SCENES for c,l,m,seed,t in product(
        SCENES[f],('ja','en'),permutations(ROLES),LOCK['seeds'][f],LOCK['temperatures'])}
    arms={()}|set(permutations(NAMES,1))|set(permutations(NAMES,2))
    check(data.keys()==keys and len(keys)==288 and all(g.keys()==arms for g in data.values()),'inventory')
    return data


def cell_check(data):
    groups=defaultdict(list)
    for k,g in data.items():
        groups[k[:3]].append(g)
    table={}
    for r in read(RESULTS/'analysis/cells.csv'):
        key=(r['split'],r['scene'],r['lang'])
        edge=(r['x_field'],r['y_field'])
        slot=(key,edge,r['role'])
        check(slot not in table,slot)
        table[slot]=r
    check(len(table)==2376,'cell coverage')
    for key,rows in groups.items():
        for role in ROLES:
            rates={}
            for edge in EDGES:
                x,y=edge
                arms=[edge,edge[::-1],(x,),(y,),()]
                m=[[g[a] for a in arms] for g in rows]
                paired=[v for v in m if None not in v[:2]]
                full=[v for v in m if None not in v]
                r=table[key,edge,role]
                close(r['n'],len(paired))
                close(r['five'],len(full))
                check(len(paired)>=20,key)
                for j,col in enumerate(('xy','yx')):
                    rates[edge,j]=100*mean(v[j]==role for v in paired)
                    close(r[col],rates[edge,j])
                close(r['order'],rates[edge,1]-rates[edge,0])
                close(r['pair'],(rates[edge,0]+rates[edge,1])/2)
                five=[100*mean(v[j]==role for v in full) for j in range(5)]
                for col,val in zip(('both','x','y','base'),[mean(five[:2]),*five[2:]]):
                    close(r[col],val)
                close(r['interaction'],mean(five[:2])-sum(five[2:4])+five[4])
            for edge in EDGES:
                r=table[key,edge,role]
                def coefficient(other):
                    return (1/45,-1/10,1)[len(set(edge)&set(other))]
                components=[sum(coefficient(other)*rates[other,j] for other in EDGES) for j in (0,1)]
                for col,val in zip(('partner_xy','partner_yx','partner'),components+[mean(components)]):
                    close(r[col],val)
                for col,extreme in [('low',min),('high',max)]:
                    result=0
                    for other in EDGES:
                        w=coefficient(other)*100/48
                        for seq in [other,other[::-1]]:
                            values=[g[seq] for g in rows]
                            result+=w*values.count(role)+extreme(0,w)*values.count(None)
                    close(r[col],result)
    return table


def nominations(table):
    def score(f,e,t,col='partner',scene=None,lang=None):
        return mean(float(r[col]) for ((split,c,l),edge,role),r in table.items()
                    if f==split and e==edge and t==role and (not scene or c==scene) and (not lang or l==lang))
    picks=[]
    for e in EDGES:
        if frozenset(e) in PRIOR:
            continue
        vals=[score('discover',e,t) for t in ROLES]
        i=max(range(3),key=lambda j:round(abs(vals[j]),5))
        picks.append((e,ROLES[i],vals[i]))
    picks.sort(key=lambda t:round(abs(t[-1]),5),reverse=True)
    for (e,t,d),r in zip(picks[:3],read(RESULTS/'analysis/selected.csv'),strict=True):
        check((r['x_field'],r['y_field'],r['role'])==(*e,t),'nomination')
        y=score('transfer',e,t)
        check(abs(d-float(r['discover']))<1e-5 and abs(y-float(r['transfer']))<1e-5,'held-out values')
        directions=[score('transfer',e,t,col) for col in ('partner_xy','partner_yx')]
        langs=[score('transfer',e,t,lang=l) for l in ('ja','en')]
        scenes=[score('transfer',e,t,scene=c) for c in SCENES['transfer']]
        passed=(abs(d)>=5-1e-6 and abs(y)>=5-1e-6 and d*y>0 and
                all(d*v>1e-5 for v in directions+langs) and sum(d*v>1e-5 for v in scenes)>=2)
        check(int(r['lead'])==int(passed),'held-out flag')


if __name__=='__main__':
    nominations(cell_check(responses()))
    print('Reconstructed 41,760 slots, 2,376 scene contrasts, bounds, nomination and transfer flags.')
