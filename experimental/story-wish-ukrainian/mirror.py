"""Post hoc comparison for the single negative cell. No new model requests."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_grid as g
import wish_tables as tables

SCOPES={"appear_only":("appear",),"all_words":g.FORMS}
POLICIES=tuple(g.ARMS.values())
TRIO=("body","gb","bg")
SIDES=("NU","UN")
NAMES={-1:"loss",0:"flat",1:"gain"}


def mirror_blocks(grid,forms):
    """Align the relative suggestion order after interchanging A and B."""
    grouped=defaultdict(dict)
    for k,data in grid.items():
        rank=g.order(k.menu,k.item)
        block=grouped[k.seed,k.temp,rank.index("Q")+1]
        pair=rank.replace("Q","")
        for form,cue,style in product(forms,g.LANG,g.STYLES):
            key=k.item,k.policy,pair,form,cue,style
            if key in block:
                raise ValueError("Duplicate mirrored coordinate")
            block[key]=data["uk",cue,form,style]
    width=2*5*2*len(forms)*3*4
    if len(grouped)!=72 or any(len(d)!=width for d in grouped.values()):
        raise ValueError("Incomplete mirror inventory")
    return g.complete(grouped)


def picks(u,rank,arm,item,form,cue,style):
    return tuple(u[item,arm,rank,form,c,style]=="N" for c in ("uk",cue))


def step(u,rank,arm,*condition):
    before,after=picks(u,rank,arm,*condition)
    return after-before


def changes(blocks,policies,item,form,cue,style):
    pairs=Counter(picks(u,rank,a,item,form,cue,style)
                  for u,rank,a in product(blocks.values(),SIDES,policies))
    n=sum(pairs.values())
    gain,loss,both=pairs[False,True],pairs[True,False],pairs[True,True]
    return dict(blocks=len(blocks),n=n,before=both+loss,after=both+gain,gain=gain,loss=loss,
                points=100*(gain-loss)/n if n else None)


def alignment(blocks,item,form,cue,style):
    vectors=Counter(tuple(step(u,rank,a,item,form,cue,style) for a in TRIO)
                    for u,rank in product(blocks.values(),SIDES))
    hist={"_".join(NAMES[x] for x in k):vectors[k] for k in product(NAMES,repeat=3)}
    return dict(n=sum(vectors.values()),any_loss=sum(v for k,v in vectors.items() if -1 in k),
                any_gain=sum(v for k,v in vectors.items() if 1 in k),**hist)


def summarize(grid):
    estimates=[]
    joint=[]
    for scope,forms in SCOPES.items():
        blocks=mirror_blocks(grid,forms)
        for form,style,cue,item in product(forms,g.STYLES,("en","ja"),"AB"):
            meta=dict(scope=scope,form=form,style=style,cue=cue,item=item)
            joint.append(dict(**meta,**alignment(blocks,item,form,cue,style)))
            subsets=[("all","all",blocks)]
            if form=="appear" and style=="separate":
                for axis,idx,values in (("position",2,(1,2,3)),("temp",1,g.study.TEMPS)):
                    for value in values:
                        subsets.append((axis,value,{k:u for k,u in blocks.items() if k[idx]==value}))
            for axis,value,group in subsets:
                for arm in ("all",*POLICIES):
                    active=POLICIES if arm=="all" else (arm,)
                    estimates.append(dict(**meta,axis=axis,value=value,policy=arm,
                                          **changes(group,active,item,form,cue,style)))
    return {"mirror":estimates,"mirror_joint":joint}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("write","check"))
    args=cli.parse_args()
    rows,_=g.read_public()
    out=summarize(g.grid(rows)["main"])
    for name,records in out.items():
        tables.save(name,records,args.action)
    print("Post hoc mirrored rows", {k:len(v) for k,v in out.items()})
