"""Exploratory comparisons, separate from the preselected criteria."""
import argparse
from collections import Counter
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retake as b
from retake import a,s,x


def table_stats(pairs):
    counts=a.transition(pairs)
    n=counts["n"]
    first=sum(counts['N'+k] for k in 'NUQ')
    second=sum(counts[k+'N'] for k in 'NUQ')
    return dict(**counts,before=first,after=second,points=100*(second-first)/n if n else "")


def mixture(grid):
    """Match both hosts, both sentence languages, all frames, policy, seed, order & noun."""
    full=[]
    for k in grid["ja","ja"]:
        row={h+c:grid[h,c][k] for h,c in a.HOSTS}
        if all(all(cell.values()) for cell in row.values()):
            full.append((k,row))
    for axis,value,group in a.subgroups(full):
        for f in a.FRAMES:
            for start,end in (("jaja","jaen"),("enen","enja")):
                stats=table_stats((r[start][f],r[end][f]) for k,r in group)
                yield dict(axis=axis,value=value,frame=f,before_lang=start,after_lang=end,**stats)


def paired_mixtures(grid):
    """Paired contrast per setting with both diagonal corners versus both off-diagonal ones."""
    rows=[]
    for k in grid['ja','ja']:
        d={h+c:grid[h,c][k] for h,c in a.HOSTS}
        if all(all(v.values()) for v in d.values()):
            rows.append((k,d))
    for axis,value,group in a.subgroups(rows):
        for f in a.FRAMES:
            def hits(v,i,j):
                return int(v[i][f]=="N")+int(v[j][f]=="N")
            diag=sum(hits(r,"jaja","enen") for k,r in group)
            off=sum(hits(r,"jaen","enja") for k,r in group)
            dist=Counter(hits(r,"jaen","enja")-hits(r,"jaja","enen") for k,r in group)
            n=len(group)
            yield dict(axis=axis,value=value,frame=f,n=n,both_same=diag,both_mixed=off,
                       points=50*(off-diag)/n,increased=dist[1]+dist[2],unchanged=dist[0],
                       decreased=dist[-1]+dist[-2])


def tracking_changes(grid):
    """Does the chosen suggestion follow *both* objects, keeping the literal lines fixed?"""
    for host in x.s.LANG:
        rows=[]
        for k,r in grid[host,host].items():
            if k.obj!='A':
                continue
            other=k._replace(obj="B",order=k.order.translate(str.maketrans("NU","UN")))
            rows.append((k,[(grid[host,c][k],grid[host,c][other]) for c in ("en","ja")]))
        for axis,value,group in a.subgroups(rows,("temp","arm","seed","order")):
            if axis=="order":
                axis="literal_menu"
                value=value.translate(str.maketrans("NU","AB"))
            for f in a.FRAMES:
                pairs=[tuple(u[f]+v[f] for u,v in row) for _,row in group]
                complete=[(u=="NN",v=="NN") for u,v in pairs if len(u)==len(v)==2]
                n=len(complete)
                cnt=Counter(complete)
                yield dict(host=host,axis=axis,value=value,frame=f,planned=len(pairs),n=n,
                           en=cnt[True,True]+cnt[True,False],ja=cnt[True,True]+cnt[False,True],
                           both=cnt[True,True],en_only=cnt[True,False],
                           ja_only=cnt[False,True],neither=cnt[False,False])


def question_positions(grid):
    """Keep suggestion order fixed when moving Q. Match all 24 replies per frame."""
    for frame in a.FRAMES:
        rows=[]
        for k in grid["en","en"]:
            if k.arm!="gb" or not k.order.startswith("Q"):
                continue
            pair=k.order[1:]
            replies={}
            for h,c in a.HOSTS:
                for pos in range(3):
                    menu=pair[:pos]+"Q"+pair[pos:]
                    replies[h,c,pos]=tuple(grid[h,c][k._replace(order=menu,arm=p)][frame]
                                           for p in ("gb","bg"))
            rows.append((k._replace(order=pair),replies))
        for axis,value,group in a.subgroups(rows,("temp","obj","seed","order")):
            complete=[r for _,r in group if all(all(pair) for pair in r.values())]
            for h,c in a.HOSTS:
                for pos in range(3):
                    yield dict(host=h,cue=c,frame=frame,axis="suggestions" if axis=="order" else axis,
                               value=value,position=pos+1,planned=len(group),
                               **table_stats(r[h,c,pos] for r in complete))


def sequence(source,langs):
    for lang,g in langs.items():
        for order in a.ORDERS:
            for ref,other in (('gb','bg'),('base','bg'),('base','ground'),('ground','gb')):
                pairs=[]
                for k,r in g.items():
                    if k.order!=order or k.arm!=ref:
                        continue
                    alt=g.get(k._replace(arm=other),{})
                    pairs.append((k,r[a.FACT],alt.get(a.FACT,'')))
                for axis,value,group in a.subgroups(pairs,("obj","temp")):
                    yield dict(source=source,lang=lang,order=order,axis=axis,value=value,
                               reference=ref,target=other,**table_stats((u,v) for _,u,v in group))


def previous_subset(old,new):
    for lang,g in new.items():
        for order,arm in product(a.ORDERS,a.ARMS):
            rows=[(k,old[lang].get(k,{}).get(a.FACT,''),r[a.FACT]) for k,r in g.items()
                  if k.order==order and k.arm==arm]
            for axis,value,group in a.subgroups(rows,("obj",)):
                extra=[v for _,u,v in group if not u and v]
                yield dict(lang=lang,order=order,arm=arm,axis=axis,value=value,
                           previous_n=sum(bool(u) for _,u,_ in group),
                           previous_N=sum(u=="N" for _,u,_ in group),
                           new_extra=len(extra),new_extra_N=extra.count('N'),
                           **table_stats((u,v) for _,u,v in group))


def recovered(old,new):
    """Match the exact order/Field comparisons observable at both dates."""
    for lang,n in new.items():
        g=old[lang]
        for kind in ("order","field","reverse"):
            before,after=[],[]
            for k in g:
                if k.order!="NUQ" or (kind!="order" and k.arm!="bg"):
                    continue
                other=k._replace(order="UNQ") if kind=="order" else k._replace(arm="base" if kind=="field" else "gb")
                if other not in g:
                    continue
                v=[t[slot][a.FACT] for t in (g,n) for slot in (other,k)]
                if all(v):
                    before.append(v[:2])
                    after.append(v[2:])
            for time,rows in (("interim",before),("retake",after)):
                yield dict(lang=lang,comparison=kind,wave=time,**table_stats(rows))


def original_eight(before,after):
    """The specific eight originally observed Japanese Body → Ground choices."""
    for k,row in sorted(before["ja"].items()):
        if k.order!="NUQ" or k.arm!="bg" or not row[a.FACT]:
            continue
        menu="ABQ" if k.obj=="A" else "BAQ"
        base=f"story-ja-{menu.translate(str.maketrans('AB','RS'))}-{k.seed}-{k.temp:g}-cue{k.obj}-"
        yield dict(seed=k.seed,temp=k.temp,item=k.obj,menu=menu,previous=row[a.FACT],
                   **{p:after["ja"][k._replace(arm=p)][a.FACT] for p in a.ARMS},
                   original_id=base+"BodyField+GroundField")


def alternatives(source,by_language):
    # Literal menu and cue identity make selection of U fully inspectable.
    for (host,cue),g in by_language.items():
        groups={}
        for k,r in g.items():
            literal=k.order.replace("N",k.obj).replace("U","B" if k.obj=="A" else "A")
            rev=k.order.translate(str.maketrans("NU","UN"))
            alt=g[k._replace(order=rev)]
            for f,choice in r.items():
                counts=groups.setdefault((f,k.obj,literal),Counter())
                counts[choice]+=1
                if choice=="U":
                    counts["to_"+alt[f]]+=1
        for (frame,obj,menu),c in sorted(groups.items()):
            yield dict(source=source,host=host,cue=cue,frame=frame,object=obj,menu=menu,
                       valid=sum(c[z] for z in "NUQ"),N=c["N"],U=c["U"],Q=c["Q"],missing=c[""],
                       U_to_N=c["to_N"],U_to_U=c["to_U"],U_to_Q=c["to_Q"],U_to_missing=c["to_"])


def parts(grid):
    return dict(cue_changes=list(mixture(grid)),mixed_gap=list(paired_mixtures(grid)),
                tracking_changes=list(tracking_changes(grid)),
                question_position=list(question_positions(grid)),
                alternatives=list(alternatives("fresh",grid)))


def tables(grid,focal):
    before=b.opening_grid(b.historical().values())
    after=b.opening_grid(focal.values())
    fresh={l:grid[l,l] for l in s.LANG}
    return dict(**parts(grid),original_eight=list(original_eight(before,after)),
                sequence=[r for source,g in (("fresh",fresh),("retake",after)) for r in sequence(source,g)],
                repeated_slots=list(previous_subset(before,after)),repeated_pairs=list(recovered(before,after)),
                retake_alternatives=list(alternatives("retake",{(l,l):g for l,g in after.items()})))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("write","check"))
    parser.add_argument("--story-only",action="store_true")
    args=parser.parse_args()
    x.configure()
    grid=a.grid_from(x.verified("exchange")[0].values())
    data=parts(grid) if args.story_only else tables(grid,x.verified("focal")[0])
    a.write_tables(data,args.mode)
