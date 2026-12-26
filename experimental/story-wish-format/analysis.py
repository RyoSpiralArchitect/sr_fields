"""Tabulate first choices. Every comparison states the set of replies it requires."""
import argparse
from collections import Counter, defaultdict, namedtuple
import csv
import io
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import study as s

OUT=s.RESULTS/"analysis"
Slot=namedtuple("Slot","seed temp obj menu policy")
Block=namedtuple("Block","seed temp obj suggestions")
ARMS=dict(zip(s.prev.ARMS,("base","ground","body","gb","bg")))
ROLES="NUQ"
FRAMES=("main","en"),("main","ja"),("fresh","en")
ORDER=("NUQ","UNQ","NQU","UQN","QNU","QUN")
QUOTES=("inline","quote"),("line","separate")
LINES=("inline","line"),("quote","separate")
FORMAT_EDGES=(*QUOTES,*LINES,("inline","separate"))
STYLE=s.FORMATS


def percentage(n,d):
    return 100*n/d if d else ""


def relabel(text,obj):
    return text.translate(str.maketrans("AB","NU" if obj=="A" else "UN"))


def forms(panel):
    return s.FORMS if panel=="main" else ("original",)


def assignments(panel):
    return set(product(forms(panel),s.LANG,STYLE))


def group_slots():
    for seed,temp,obj,layout,arm in product(s.SEEDS,s.TEMPS,"AB",s.MENUS,ARMS.values()):
        yield Slot(seed,temp,obj,layout.translate(str.maketrans("RS","AB")),arm)


def grid_from(rows):
    panels={p:defaultdict(dict) for p in FRAMES}
    for r in rows:
        k=Slot(int(r["seed"]),float(r["temp"]),r["object"],r["menu"],ARMS[r["policy"]])
        cell=panels[r["panel"],r["host"]][k]
        cond=r["form"],r["cue"],r["style"]
        if cond in cell:
            raise ValueError(f"Duplicated slot {k} {cond}")
        cell[cond]=relabel(r["item"],k.obj)
    slots=set(group_slots())
    for (panel,_),grid in panels.items():
        labels=assignments(panel)
        if set(grid)!=slots or any(set(row)!=labels for row in grid.values()):
            raise ValueError("Incomplete planned grid")
    return panels


def subsets(rows,axes):
    yield {"axis":"all","value":"all"},rows
    for axis in axes:
        groups=defaultdict(list)
        for k,r in rows:
            value=relabel(k.menu,k.obj) if axis=="order" else getattr(k,axis)
            groups[value].append((k,r))
        for value in sorted(groups):
            yield {"axis":axis,"value":value},groups[value]


def tally(choices):
    counts=Counter(choices)
    if set(counts)-{"N","U","Q",""}:
        raise ValueError("Unknown role")
    n=sum(counts[c] for c in ROLES)
    return dict(n=n,N=counts["N"],U=counts["U"],Q=counts["Q"],missing=counts[""],
                pct=percentage(counts["N"],n))


def transition(pairs):
    counts=Counter((u,v) for u,v in pairs)
    n=sum(counts.values())
    a=sum(counts["N",i] for i in ROLES)
    b=sum(counts[i,"N"] for i in ROLES)
    return dict(n=n,before=a,after=b,points=percentage(b-a,n),
                **{u+v:counts[u,v] for u,v in product(ROLES,repeat=2)})


def comparisons():
    for style in STYLE:
        yield ("en",style),("ja",style)
    for cue in s.LANG:
        for i,j in FORMAT_EDGES:
            yield (cue,i),(cue,j)
    for style in STYLE[1:]:
        yield ("en",style),("ja","inline")


def effects(p):
    """p maps each language and layout to a complete-block percentage."""
    def delta(cue,left,right):
        return p[cue,right]-p[cue,left]
    out={}
    for c in ("en","ja"):
        q0,q1=[delta(c,*edge) for edge in QUOTES]
        l0,l1=[delta(c,*edge) for edge in LINES]
        out.update({c+"_quote":(q0+q1)/2,c+"_line":(l0+l1)/2,
                    c+"_interaction":q1-q0,c+"_separate":delta(c,"inline","separate")})
    for style in STYLE:
        out["switch_"+style]=p["ja",style]-p["en",style]
        out["plain_ja_minus_en_"+style]=p["ja","inline"]-p["en",style]
    out["switch_change"]=out["switch_separate"]-out["switch_inline"]
    return out


def within(panel,host,grid,tables):
    for sub,group in subsets(list(grid.items()),("obj","temp","order","menu","policy","seed")):
        full=[r for k,r in group if all(r.values())]
        header=dict(panel=panel,host=host,**sub,planned=len(group))
        tables["support"].append(dict(**header,n=len(full),lost=len(group)-len(full),
                                      required_per_setting=len(assignments(panel))))
        for f in forms(panel):
            rates={}
            for c,style in product(s.LANG,STYLE):
                key=f,c,style
                meta=dict(**header,form=f,cue=c,style=style)
                tables["raw"].append(dict(**meta,**tally(r[key] for _,r in group)))
                counts=tally(r[key] for r in full)
                tables["rates"].append(dict(**meta,**counts))
                rates[c,style]=counts["pct"]
            if full:
                tables["effects"].append(dict(**header,form=f,n=len(full),**effects(rates)))
            for (c1,i),(c2,j) in comparisons():
                path=transition((r[f,c1,i],r[f,c2,j]) for r in full)
                tables["transitions"].append(dict(**header,form=f,from_cue=c1,from_style=i,
                                                  to_cue=c2,to_style=j,**path))


def crossing(a,b,axis):
    """Host compares 48 replies. Object panel compares 16 original-wording replies."""
    wordings=s.FORMS if axis=="host" else ("original",)
    keys=list(product(wordings,s.LANG,STYLE))
    pairs=[(k,(r,b[k])) for k,r in a.items() if all(r[j] and b[k][j] for j in keys)]
    for sub,group in subsets(pairs,("temp","obj","policy","order","seed")):
        for f,style in product(wordings,STYLE):
            complete=len(group)
            counts={name+c:sum(v[idx][f,c,style]=="N" for k,v in group)
                    for idx,name in enumerate(("left_","right_")) for c in ("en","ja")}
            dx=percentage(counts["left_ja"]-counts["left_en"],complete)
            dy=percentage(counts["right_ja"]-counts["right_en"],complete)
            yield dict(compare=axis,**sub,form=f,style=style,n=complete,**counts,
                       left_switch=dx,right_switch=dy,switch_change=dy-dx if complete else "")


def tracking(panel,host,grid):
    """Preserve the complete literal menu, including which suggestion comes first."""
    for f in forms(panel):
        pairs=[]
        for k,r in grid.items():
            if k.obj!="A":
                continue
            b=grid[k._replace(obj="B")]
            ok=all(r[f,c,i] and b[f,c,i] for c,i in product(s.LANG,STYLE))
            pairs.append((k,(r,b) if ok else None))
        for sub,group in subsets(pairs,("temp","menu","policy","seed")):
            full=[pair for k,pair in group if pair]
            for i in STYLE:
                counts=Counter(tuple(r[f,c,i]==b[f,c,i]=="N" for c in ("en","ja")) for r,b in full)
                both,neither=counts[True,True],counts[False,False]
                en,ja=counts[True,False],counts[False,True]
                yield dict(panel=panel,host=host,form=f,**sub,style=i,planned=len(group),n=len(full),
                           en=en+both,ja=ja+both,points=percentage(ja-en,len(full)),both=both,
                           en_only=en,ja_only=ja,neither=neither)


def question_blocks(grid,form):
    """Block on relative order of the two suggestions, moving the question only."""
    full={}
    for seed,t,obj,pair in product(s.SEEDS,s.TEMPS,"AB",("NU","UN")):
        block=Block(seed,t,obj,pair)
        replies={}
        for index in range(3):
            menu=(pair[:index]+"Q"+pair[index:]).translate(str.maketrans("NU","AB" if obj=="A" else "BA"))
            for arm in ("gb","bg"):
                row=grid[Slot(seed,t,obj,menu,arm)]
                for c,style in product(s.LANG,STYLE):
                    replies[c,style,index+1,arm]=row[form,c,style]
        full[block]=replies
    return full


def positions(panel,host,form,blocks,tables):
    for sub,group in subsets(list(blocks.items()),("temp","obj","suggestions","seed")):
        good=[v for k,v in group if all(v.values())]
        for c,i in product(s.LANG,STYLE):
            meta=dict(panel=panel,host=host,form=form,cue=c,style=i,**sub,planned=len(group))
            gaps=[]
            for pos in (1,2,3):
                moves=transition((v[c,i,pos,"gb"],v[c,i,pos,"bg"]) for v in good)
                tables["positions"].append(dict(**meta,position=pos,**moves))
                gaps.append(moves["points"])
            tables["reversal"].append(dict(**meta,n=len(good),first=gaps[0],middle=gaps[1],
                                           last=gaps[2],first_minus_last=gaps[0]-gaps[2] if good else ""))


def summarize(panels):
    import criteria
    tables=defaultdict(list)
    for (p,h),grid in panels.items():
        within(p,h,grid,tables)
        tables["tracking"].extend(tracking(p,h,grid))
        for f in forms(p):
            blocks=question_blocks(grid,f)
            positions(p,h,f,blocks,tables)
            if f=="original" and h=="en":
                criteria.reversal(p,blocks,tables)
        if h=="en":
            criteria.language(p,grid,tables)
    tables["crossed"]=list(crossing(panels["main","en"],panels["main","ja"],"host"))
    tables["crossed"].extend(crossing(panels["main","en"],panels["fresh","en"],"objects"))
    return tables


def save(tables,mode,path=OUT):
    if mode=="write":
        path.mkdir(exist_ok=True,parents=True)
    for name,rows in tables.items():
        stream=io.StringIO()
        writer=csv.DictWriter(stream,fieldnames=tuple(rows[0]),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            if row.keys()!=rows[0].keys():
                raise ValueError("Non-uniform table "+name)
            writer.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})
        file=path/(name+".csv")
        if mode=="write":
            file.write_bytes(stream.getvalue().encode())
        elif file.read_bytes()!=stream.getvalue().encode():
            raise ValueError("Changed table "+name)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","check"))
    args=cli.parse_args()
    s.configure()
    rows,seal=s.verified()
    tables=summarize(grid_from(rows.values()))
    save(tables,args.mode)
    print(seal["request_status"])
    for row in tables["criteria"]:
        print(row["test"],row["panel"],row["decision"],row["n"],round(row["estimate"],3) if row["n"] else "-")
