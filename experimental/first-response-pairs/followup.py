"""Post hoc screens. These comparisons use both sets and never change nominations."""
from pathlib import Path
import sys
from statistics import mean
sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a


def results(grid):
    cells,groups=a.panels(grid)
    samples=[a.pool(cells,split) for split in a.SPLITS]
    keys=[]
    for k in samples[0]:
        if frozenset(k[0]) in a.EXCLUDED:
            continue
        x,y=[sample[k]["partner"] for sample in samples]
        if x*y>0 and min(abs(x),abs(y))>=5:
            keys.append(k)
    ranking=[]
    for k in keys:
        for split,stats in zip(a.SPLITS,samples):
            nomination=a.nominate(samples[0])
            ranking.append(dict(**a.label(k),split=split,nominated=int(k in nomination),**stats[k]))
    breakdown=[]
    for (split,c,l),rs in groups.items():
        for k in keys:
            breakdown.append(dict(**a.label(k),split=split,axis='scene_language',value=c+'_'+l,**cells[split,c,l][k]))
    for f in a.SPLITS:
        for k in keys:
            for scene in a.s.SCENES[f]:
                records=[t for (g,c,l),t in cells.items() if f==g and c!=scene]
                breakdown.append(dict(**a.label(k),split=f,axis='omit_scene',value=scene,**a.average(records)[k]))
            for lang in a.s.LANG:
                breakdown.append(dict(**a.label(k),split=f,axis='lang',value=lang,**a.pool(cells,f,lang=lang)[k]))
        for slot,axis,levels in [(4,'seed',a.s.SEEDS[f]),(5,'temperature',a.s.TEMPS),(3,'menu',a.s.MENUS)]:
            for value in levels:
                summary=a.average([a.cells([g for block,g in rows if block[slot]==value])
                                   for (split,c,l),rows in groups.items() if split==f])
                for k in keys:
                    breakdown.append(dict(**a.label(k),split=f,axis=axis,value=value,**summary[k]))
    members=[]
    for f,stats in zip(a.SPLITS,samples):
        for name in a.s.NAMES:
            row=dict(split=f,name=name)
            for role in a.ROLES:
                row[role]=mean(stats[e,role]['pair'] for e in a.PAIRS if name in e)
            members.append(row)
    baseline=[]
    for (f,c,l),rs in groups.items():
        z=[v["none"] for _,v in rs]
        baseline.append(dict(split=f,scene=c,lang=l,valid=len(z)-z.count(''),
                             **{role:z.count(role) for role in a.ROLES}))
    return dict(posthoc=ranking,posthoc_slices=breakdown,members=members,baseline=baseline)


if __name__=="__main__":
    for key,rows in results(a.load()).items():
        path=a.OUT/(key+'.csv')
        text=a.render(rows)
        if sys.argv[1:]==["--write"]:
            path.write_text(text)
        elif sys.argv[1:]!=["--check"] or path.read_text()!=text:
            raise SystemExit("Specify --write or --check")
        print(key,len(rows))
