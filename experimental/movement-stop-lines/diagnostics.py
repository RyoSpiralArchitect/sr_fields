"""Bounds under missing responses and exploratory sentence-by-menu comparisons."""
from collections import defaultdict
from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import summarize as a


def bounds(group,x,y):
    low=high=0
    for _,d in group:
        # Missing stop status is allowed to range from zero to one independently.
        low += int(d[y]=="S") - int(d[x] in ("","S"))
        high += int(d[y] in ("","S")) - int(d[x]=="S")
    return a.pct(low,len(group)),a.pct(high,len(group))


def contrasts(blocks):
    sensitivity=[]
    for (mode,scope,level),group in sorted(a.groupings(blocks).items()):
        if scope not in ("total","menu","policy","half","temperature","menu_half"):
            continue
        for x,y in a.s.CONTRASTS:
            lo,hi=bounds(group,x,y)
            sensitivity.append(dict(order=mode,scope=scope,value=level,before=x,after=y,
                                    n_planned=len(group),paired=sum(bool(d[x] and d[y]) for _,d in group),
                                    min_S_pp=lo,max_S_pp=hi))
    a.save("bounds",sensitivity)


def crossed(blocks):
    # Keep only complete 2 x 2 sets for each interaction. No pooling of unpaired rates.
    grouped=defaultdict(dict)
    for (p,t,seed,o),d in blocks.items():
        grouped[p,t,seed][o]=d
    output=[]
    for x,y in combinations(a.LINES,2):
        for o1,o2 in [("AA","AB"),("BA","BB"),("AA","BA"),("AB","BB"),("AB","BA")]:
            for p in ("both","all","baseline"):
                cells=[]
                for (policy,_,_),d in grouped.items():
                    if p not in ("both",policy):
                        continue
                    codes=(d[o1][x],d[o1][y],d[o2][x],d[o2][y])
                    if all(codes):
                        cells.append([int(c=="S") for c in codes])
                cnt=[sum(row[i] for row in cells) for i in range(4)]
                first,second=cnt[1]-cnt[0],cnt[3]-cnt[2]
                n=len(cells)
                output.append(dict(x=x,y=y,menu1=o1,menu2=o2,policy=p,n=n,
                                   x1_S=cnt[0],y1_S=cnt[1],x2_S=cnt[2],y2_S=cnt[3],
                                   y_minus_x_1=a.pct(first,n),y_minus_x_2=a.pct(second,n),
                                   change_pp=a.pct(second-first,n)))
    a.save("crossed",output)


def reversal(blocks):
    """Compare the number-to-action contrast in AB and BA within the same setting."""
    blocks_by_setting=defaultdict(dict)
    for (p,t,seed,o),d in blocks.items():
        blocks_by_setting[p,t,seed][o]=d
    out=[]
    sets=defaultdict(list)
    for (p,t,seed),menus in sorted(blocks_by_setting.items()):
        cells=[menus[o][k] for o in ("AB","BA") for k in ("number","action")]
        half="early" if seed<=a.s.SEEDS[31] else "late"
        for label in [("total","all"),("half",half),("policy",p),("temperature",t),
                      ("policy_temp",p+"_"+t),("policy_half",p+"_"+half),
                      ("policy_temp_half",p+"_"+t+"_"+half)]:
            sets[label].append(cells)
    for (scope,value),cells in sorted(sets.items()):
        valid=[c for c in cells if all(c)]
        n=len(valid)
        row=dict(scope=scope,value=value,planned=len(cells),n=n)
        changes=[]
        for order,j in [("AB",0),("BA",2)]:
            pairs=[(c[j],c[j+1]) for c in valid]
            d=a.compare(pairs)
            changes.append(d["gain_S"]-d["loss_S"])
            for key in ("before_S","after_S","gain_S","loss_S","delta_S_pp"):
                row[order+"_"+key]=d[key]
        row["AB_minus_BA_pp"]=a.pct(changes[0]-changes[1],n)
        row["both_directions"]=sum(x!="S" and y=="S" and u=="S" and v!="S" for x,y,u,v in valid)
        row["opposite_both"]=sum(x=="S" and y!="S" and u!="S" and v=="S" for x,y,u,v in valid)
        out.append(row)
    a.save("reversal",out)
    matched=[]
    for (policy,temp,seed),menus in sorted(blocks_by_setting.items()):
        if not all(d[k] for d in menus.values() for k in ("number","action")):
            continue
        matched.append(dict(policy=policy,temperature=temp,seed=seed,
                            **{o+"_"+k:menus[o][k] for o in ("AA","AB","BA","BB")
                               for k in ("number","action")}))
    a.save("all-menus",matched)


def run(rows):
    d=a.match(rows)
    contrasts(d)
    crossed(d)
    reversal(d)


if __name__=="__main__":
    run(a.s.verified()[0])
