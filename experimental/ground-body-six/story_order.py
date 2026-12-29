"""Exploratory follow-up after observing the story exception. No primary test."""
import csv
from collections import Counter,defaultdict
from itertools import permutations, product, combinations
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from snapshot import OUT,read,a,s

ORDERS=[''.join(o) for o in permutations('NUQ')]


def classify(menu,cue):
    return ''.join('Q' if z=='Q' else 'N' if z==cue else 'U' for z in menu)


def score(x):
    count=Counter(x)
    return dict(n=sum(count.values()),named=count['N'],other=count['U'],ask=count['Q'])


def matrix(responses,x,y):
    counts=Counter(r[x]+r[y] for r in responses if x in r and y in r)
    return dict(n=sum(counts.values()),**{u+v:counts[u+v] for u,v in product('NUQ',repeat=2)})


def tables(grid):
    rows=[]
    for (scene,lang,layout,seed,temp),g in grid.items():
        if scene!='story':
            continue
        menu=layout.translate(str.maketrans('RS','AB'))
        for v in a.CUES:
            order=classify(menu,v[-1])
            for arm,x in g[v].items():
                if x:
                    rows.append(dict(lang=lang,seed=seed,temp=temp,arm=arm,cue=v[-1],menu=menu,
                                     order=order,choice=order[menu.index(x)],position=menu.index(x)+1))
    by_order,across_orders,across_arms=[],[],[]
    for l in s.LANG:
        subset=[r for r in rows if r['lang']==l]
        same_arm=defaultdict(dict)
        same_order=defaultdict(dict)
        for r in subset:
            key=r['seed'],r['temp'],r['cue']
            same_arm[key+(r['arm'],)][r['order']]=r['choice']
            same_order[key+(r['order'],)][r['arm']]=r['choice']
        for order in ORDERS:
            block=[r for r in subset if r['order']==order]
            for axis,values in [('all',['all']),('arm',a.ARMS),('cue','AB'),('temp',s.TEMPS),('seed',s.SEEDS)]:
                for value in values:
                    by_order.append(dict(lang=l,order=order,axis=axis,value=value,
                                         **score(r['choice'] for r in block if axis=='all' or r[axis]==value)))
            for x,y in combinations(a.ARMS,2):
                across_arms.append(dict(lang=l,order=order,x=x,y=y,
                    **matrix((r for k,r in same_order.items() if k[-1]==order),x,y)))
        for x,y in combinations(ORDERS,2):
            across_orders.append(dict(lang=l,x=x,y=y,**matrix(same_arm.values(),x,y)))
    return dict(story_rows=rows,story_orders=by_order,matched_orders=across_orders,matched_arms=across_arms)


if __name__=='__main__':
    if sys.argv[1:] not in (['--check'],['--write']):
        raise SystemExit('Specify --check or --write')
    grid,_=read()
    for name,rows in tables(grid).items():
        text=a.render(rows)
        path=OUT/(name+'.csv')
        if sys.argv[1:]==['--write']:
            path.write_text(text)
        elif path.read_bytes()!=text.encode():
            raise ValueError('Mismatch in '+name)
