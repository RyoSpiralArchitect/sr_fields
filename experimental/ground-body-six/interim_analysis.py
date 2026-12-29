"""Descriptive counts in the interrupted prefix. No imputed responses or reranking."""
from collections import Counter
import csv
from itertools import product
from pathlib import Path
from statistics import mean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from snapshot import OUT,read,a,s

CUTS=[('all','all')]+[('scene',c) for c in s.SCENES]+[('lang',l) for l in s.LANG]
CUTS+=[('cell',c+'_'+l) for c,l in a.SUBJECTS]
for axis,items in [('arm',a.ARMS),('temp',s.TEMPS),('layout',s.MENUS),('seed',s.SEEDS)]:
    CUTS.extend((axis,v) for v in items)


def support(grid):
    possible={k:{v:dict.fromkeys(g[v],True) for v in g} for k,g in grid.items()}
    for panel in s.PANELS:
        with (OUT/(panel+'.csv')).open(newline='') as f:
            for r in csv.DictReader(f):
                if r['status']!='completed':
                    k=(r['scene'],r['lang'],r['layout'],int(r['seed']),float(r['temp']))
                    possible[k][r['variant']][a.ARM[r['policy']]]=False
    rows=[]
    for scene,lang in a.SUBJECTS:
        row=dict(scene=scene,lang=lang)
        for label,source in (('observed',grid),('ceiling',possible)):
            blocks=[(k,g) for k,g in source.items() if k[:2]==(scene,lang)]
            edge_n=[]
            for e in a.EDGES:
                x,y=[a.CODE.get(t,t) for t in (e,e[::-1])]
                edge_n.append(sum(bool(g['single'][x] and g['single'][y]) for k,g in blocks if k[3] in s.SEEDS[:2]))
            row.update({label+'_focal':edge_n[a.EDGES.index(a.GB)],label+'_min':min(edge_n),
                        label+'_max':max(edge_n),label+'_edges_below20':sum(x<20 for x in edge_n),
                        label+'_ten':sum(a.complete(g,a.CUES) for k,g in blocks),
                        label+'_fifteen':sum(a.complete(g,('bare',*a.CUES)) for k,g in blocks)})
        rows.append(row)
    return rows


def bounds(grid):
    # Missing includes unattempted. Divide by the entire intended denominator.
    polarities=[]
    for k,g in grid.items():
        if k[3] in s.SEEDS[:2]:
            for e in a.EDGES:
                for t in (e,e[::-1]):
                    answer=g['single'][a.CODE.get(t,t)]
                    w=a.weights(e)
                    polarities.append((w*(answer=='S'),w if not answer else 0))
    n=2*24*12
    lo=100*sum(x+min(0,y) for x,y in polarities)/n
    hi=100*sum(x+max(0,y) for x,y in polarities)/n
    limits=list(zip(*(a.cue_bounds(g) for g in grid.values())))
    return [(lo,hi),tuple(mean(v) for v in limits)]


def tally(rows):
    single=Counter(x for x,_,_,_ in rows if x)
    bare=Counter(z for _,z,_,_ in rows if z)
    cue=Counter('Q' if w=='Q' else 'named' if t==w else 'other'
                for _,_,x,y in rows for t,w in (('A',x),('B',y)) if w)
    twin=Counter(x+y for _,_,x,y in rows if x and y)
    triple=Counter(z+x+y for _,z,x,y in rows if z and x and y)
    return dict(single=sum(single.values()),**{'single_'+r:single[r] for r in 'QRS'},
                bare=sum(bare.values()),**{'bare_'+r:bare[r] for r in 'QAB'},
                cues=sum(cue.values()),named=cue['named'],other=cue['other'],ask=cue['Q'],
                twins=sum(twin.values()),**{'twin_'+x+y:twin[x+y] for x,y in product('QAB',repeat=2)},
                triples=sum(triple.values()),**{'tri_'+''.join(t):triple[''.join(t)] for t in product('QAB',repeat=3)})


def comparisons(blocks):
    # One common response may contribute to several different comparisons.
    for arm in a.ARMS[1:]:
        for v in s.VARIANTS:
            roles='QRS' if v=='single' else 'QAB'
            joint=Counter(g[v]['base']+g[v][arm] for g in blocks if g[v]['base'] and g[v][arm])
            yield dict(arm=arm,variant=v,roles=roles,n=sum(joint.values()),
                       **{'p'+str(i+1)+str(j+1):joint[x+y] for i,x in enumerate(roles) for j,y in enumerate(roles)})


def tables(grid):
    cells=support(grid)
    checks=[]
    for key,test,(lo,hi) in zip(('min','ten'),('suggestion','mention'),bounds(grid)):
        need=20 if key=='min' else 60
        now=[r['observed_'+key] for r in cells]
        best=[r['ceiling_'+key] for r in cells]
        if min(now)>=need:
            raise ValueError('This reader is only for the interrupted prefix')
        checks.append(dict(test=test,status='insufficient',required=need,minimum=min(now),
                           best_possible_minimum=min(best),cells_below_even_if_rest_valid=sum(n<need for n in best),
                           missing_low=lo,missing_high=hi))
    counts,matched,screen=[],[],[]
    for region in ('six','story','other_five'):
        for axis,value in CUTS:
            if region!='six' and axis in ('scene','cell'):
                continue
            tags=dict(region=region,axis=axis,value=value)
            subset=[]
            for (scene,lang,layout,seed,temp),g in grid.items():
                if region!='six' and (scene=='story')!=(region=='story'):
                    continue
                meta=dict(scene=scene,lang=lang,cell=scene+'_'+lang,layout=layout,seed=seed,temp=temp)
                if axis in meta and meta[axis]!=value:
                    continue
                subset.append((seed,g))
            arms=(value,) if axis=='arm' else a.ARMS
            rows=[tuple(g[v][arm] for v in s.VARIANTS) for _,g in subset for arm in arms]
            counts.append(dict(**tags,**tally(rows)))
            if axis in ('all','scene','cell','lang'):
                matched.extend(dict(**tags,**r) for r in comparisons([g for _,g in subset]))
                if region=='six':
                    replies=Counter(x for seed,g in subset if seed in s.SEEDS[:2] for x in g['single'].values() if x)
                    screen.append(dict(axis=axis,value=value,n=sum(replies.values()),**{t:replies[t] for t in 'QRS'}))
    return dict(support=cells,checks=checks,counts=counts,comparisons=matched,screen=screen)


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
        if name in ('checks','screen'):
            print(text)
