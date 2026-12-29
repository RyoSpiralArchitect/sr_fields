"""Reconstruct responses by matched setting, then evaluate the two frozen contrasts."""
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
from statistics import mean
import csv
import io
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import study as s

OUT=s.RESULTS/"analysis"
EDGES=list(combinations(s.NAMES,2))
GB=(s.G,s.B)
ARMS=("base","ground","body","gb","bg")
CODE=dict(zip(s.FOCUS,ARMS))
ARM={"+".join(t) or "none":CODE.get(t,t) for t in s.prior.ARMS}
CUES=("cueA","cueB")
SUBJECTS=list(product(s.SCENES,s.LANG))


def read():
    s.configure()
    grid={k:{v:{} for v in s.VARIANTS} for k in s.blocks()}
    coverage=[]
    for panel in s.PANELS:
        rows,seal=s.verified(panel)
        by_status=Counter()
        for row in rows.values():
            k=(row["scene"],row["lang"],row["layout"],int(row["seed"]),float(row["temp"]))
            group=grid[k][row["variant"]]
            arm=ARM[row["policy"]]
            if arm in group:
                raise ValueError(f"Duplicate {k} {arm}")
            group[arm]=row["item"]
            by_status[row["status"]]+=1
        coverage.append(dict(panel=panel,requests=len(rows),completed=by_status['completed'],
                            other=len(rows)-by_status['completed'],usd=seal['estimated_usd'],
                            reserve=seal['unmetered_cap_usd'],sha256=seal['observations_sha256']))
    for k,g in grid.items():
        for v in s.VARIANTS:
            if set(g[v])!={CODE.get(t,t) for t in s.arms(k[3],v)}:
                raise ValueError(f"Unexpected arms {k} {v}")
    return grid,coverage


def complete(g,variants):
    return all(g[v][a] for v in variants for a in ARMS)


def weights(edge):
    # 1 focal, 20 sharing one member, 45 disjoint.
    return (1/45,-1/10,1)[len(set(edge)&set(GB))]


def partner(blocks):
    """Average two directions on the same settings, separately for each edge."""
    rows=[g['single'] for g in blocks]
    xy=yx=low=high=0.
    counts=[]
    focal={}
    for e in EDGES:
        i,j=(CODE.get(t,t) for t in (e,e[::-1]))
        matching=[r for r in rows if r[i] and r[j]]
        n=len(matching)
        if not n:
            raise ValueError("No matching orientations")
        counts.append(n)
        x,y=(100*sum(r[t]=="S" for r in matching)/n for t in (i,j))
        w=weights(e)
        xy+=w*x
        yx+=w*y
        if e==GB:
            focal=dict(n=n,gb=x,bg=y,pair=(x+y)/2)
        ordered=[r[t] for t in (i,j) for r in rows]
        m=w*100/len(ordered)
        low+=m*ordered.count('S')+min(0,m)*ordered.count('')
        high+=m*ordered.count('S')+max(0,m)*ordered.count('')
    return dict(planned=len(rows),minimum=min(counts),**focal,contrast=(xy+yx)/2,
                forward=xy,reverse=yx,low=low,high=high)


def signed(cue,choice):
    return 0 if choice=="Q" else (1 if choice==cue[-1] else -1)


def cue_scores(g):
    return {a:50*sum(signed(v,g[v][a]) for v in CUES) for a in ARMS}


def cue_bounds(g):
    """Sharp limits on the pair minus baseline contrast for one setting."""
    low=high=0
    for v in CUES:
        for a,w in (("gb",25),("bg",25),("base",-50)):
            item=g[v][a]
            if item:
                low+=w*signed(v,item)
                high+=w*signed(v,item)
            else:
                low-=abs(w)
                high+=abs(w)
    return low,high


def interaction(r):
    return (r["gb"]+r["bg"])/2-r["ground"]-r["body"]+r["base"]


def cue_result(blocks):
    valid=[cue_scores(g) for g in blocks if complete(g,CUES)]
    scores={a:mean(v[a] for v in valid) for a in ARMS}
    pair=(scores['gb']+scores['bg'])/2
    lows,highs=zip(*(cue_bounds(g) for g in blocks))
    return dict(planned=len(blocks),n=len(valid),**scores,pair=pair,
                interaction=interaction(scores),contrast=pair-scores['base'],
                forward=scores['gb']-scores['base'],reverse=scores['bg']-scores['base'],
                low=mean(lows),high=mean(highs))


def average(results):
    if not results:
        raise ValueError("No cells")
    return {col:(sum if col in ('n','planned') else min if col=='minimum' else mean)
            (row[col] for row in results) for col in results[0]}


def aggregate(cells,scene=None,lang=None):
    return average([row for (c,l),row in cells.items() if (not scene or scene==c) and (not lang or lang==l)])


def slices(test,grouped):
    fn=partner if test=='suggestion' else cue_result
    seeds=s.SEEDS[:2] if test=='suggestion' else s.SEEDS
    subset={k:[(key,g) for key,g in group if key[3] in seeds] for k,group in grouped.items()}
    cells={k:fn([g for key,g in group]) for k,group in subset.items()}
    scene={c:aggregate(cells,scene=c) for c in s.SCENES}
    lang={l:aggregate(cells,lang=l) for l in s.LANG}
    overall=average(list(cells.values()))
    enough=(overall['minimum']>=20 if test=="suggestion" else min(r['n'] for r in cells.values())>=60)
    pos=sum(row['contrast']>1e-8 for row in scene.values())
    flag=(overall['contrast']>=5-1e-8 and pos>=4 and min(r["contrast"] for r in lang.values())>1e-8
          and min(overall['forward'],overall['reverse'])>1e-8)
    summary=dict(test=test,**{k:overall[k] for k in ('planned','n','contrast','forward','reverse','low','high')},
                 ja=lang['ja']['contrast'],en=lang['en']['contrast'],positive_scenes=pos,
                 gate=('pass' if flag else 'fail') if enough else 'insufficient')
    out=[dict(axis="all",value="all",**overall)]
    out.extend(dict(axis='scene',value=k,**v) for k,v in scene.items())
    out.extend(dict(axis='lang',value=k,**v) for k,v in lang.items())
    out.extend(dict(axis='cell',value=c+'_'+l,**v) for (c,l),v in cells.items())
    for c in s.SCENES:
        out.append(dict(axis='omit',value=c,**average([v for k,v in cells.items() if k[0]!=c])))
    for axis,index,values in [('layout',2,s.MENUS),('seed',3,seeds),('temp',4,s.TEMPS)]:
        for value in values:
            stats=[fn([g for key,g in rows if key[index]==value]) for rows in subset.values()]
            out.append(dict(axis=axis,value=value,**average(stats)))
    return summary,out


def transitions(grouped):
    rows=[]
    for (scene,lang),group in grouped.items():
        match=[g for _,g in group if complete(g,CUES)]
        full=[g for g in match if complete(g,("bare",))]
        single=[g for _,g in group if complete(g,("single",))]
        for a in ARMS:
            joint=Counter(g['cueA'][a]+g['cueB'][a] for g in match)
            path=Counter(g['bare'][a]+g['cueA'][a]+g['cueB'][a] for g in full)
            rows.append(dict(scene=scene,lang=lang,arm=a,n=len(match),full=len(full),single=len(single),
                **{"single_"+r:sum(g["single"][a]==r for g in single) for r in "QRS"},
                **{"cue_"+x+y:joint[x+y] for x,y in product('QAB',repeat=2)},
                **{"bare_"+x+y+z:path[x+y+z] for x,y,z in product("QAB",repeat=3)}))
    return rows


def cell_rates(rows):
    for r in rows:
        n,full=r['n'],r['full']
        def cue(u,v):
            return r["cue_"+u+v]
        q=sum(cue('Q',k)+cue(k,'Q') for k in 'QAB')
        named=sum(cue('A',k)+cue(k,'B') for k in 'QAB')
        other=2*n-named-q
        counts=Counter()
        for base,x,y in product('QAB',repeat=3):
            m=r["bare_"+base+x+y]
            for item,anchor in ((x,'A'),(y,'B')):
                counts["named" if item==anchor else "ask" if item=='Q' else "other"]+=m
                if base=='Q':
                    counts["ask0"]+=m
                    if item==anchor:
                        counts["ask_to_named"]+=m
                elif base==anchor:
                    counts['named0']+=m
                    if item!=anchor:
                        counts['lost_named']+=m
                elif item==anchor:
                    counts['other_to_named']+=m
        yield dict(scene=r['scene'],lang=r['lang'],arm=r['arm'],n=n,full=full,single=r['single'],
                   **{"single_"+x:100*r['single_'+x]/r['single'] for x in 'QRS'},
                   named=50*named/n,other=50*other/n,ask=50*q/n,D=50*(named-other)/n,
                   both_named=100*cue('A','B')/n,both_other=100*cue('B','A')/n,
                   **{"path_"+k:50*counts[k]/full for k in
                      ("ask0","named0","named","other","ask","ask_to_named","other_to_named","lost_named")})


def all_rates(rows):
    cells=list(cell_rates(rows))
    total=[]
    for scene,lang in [('all','all')]+[(c,'all') for c in s.SCENES]+[('all',l) for l in s.LANG]+SUBJECTS:
        out={}
        for arm in ARMS:
            subset=[r for r in cells if (scene in ("all",r['scene']) and lang in ("all",r['lang']) and arm==r['arm'])]
            out[arm]={k:(sum if k in ('n','full','single') else mean)(r[k] for r in subset)
                      for k in subset[0] if k not in ('scene','lang','arm')}
        out['pair']={k:(v if k in ('n','full','single') else (v+out['bg'][k])/2) for k,v in out['gb'].items()}
        total.extend(dict(scene=scene,lang=lang,arm=k,**r) for k,r in out.items())
    return total


def sensitivity(grouped):
    by_seed=[]
    for group in grouped.values():
        sub=[]
        for seed in s.SEEDS:
            vals=[cue_scores(g) for k,g in group if k[3]==seed and complete(g,CUES)]
            sub.append((sum((x['gb']+x['bg'])/2-x['base'] for x in vals),len(vals)))
        by_seed.append(sub)
    rng=random.Random(142060)
    values=[]
    for _ in range(4000):
        indices=[rng.randrange(6) for _ in range(6)]
        values.append(mean(sum(row[j][0] for j in indices)/sum(row[j][1] for j in indices) for row in by_seed))
    values.sort()
    return [dict(draws=len(values),lower=values[99],upper=values[3899])]


def tables(grid):
    grouped=defaultdict(list)
    for k,g in grid.items():
        grouped[k[:2]].append((k,g))
    one,partners=slices('suggestion',grouped)
    two,cues=slices('mention',grouped)
    paths=transitions(grouped)
    return dict(tests=[one,two],suggestion=partners,mention=cues,paths=paths,rates=all_rates(paths),
                bootstrap=sensitivity(grouped))


def render(rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader()
    for r in rows:
        w.writerow({k:round(x,6) if isinstance(x,float) else x for k,x in r.items()})
    return buf.getvalue()


if __name__=="__main__":
    if sys.argv[1:] not in (['--check'],['--write']):
        raise SystemExit('Specify --check or --write')
    grid,coverage=read()
    for name,rows in dict(coverage=coverage,**tables(grid)).items():
        text=render(rows)
        path=OUT/(name+'.csv')
        if sys.argv[1:] == ['--write']:
            OUT.mkdir(parents=True,exist_ok=True)
            path.write_text(text)
        elif path.read_text()!=text:
            raise ValueError('Mismatch in '+name)
        if name in ('tests','coverage','bootstrap'):
            print(text)
