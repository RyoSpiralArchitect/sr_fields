"""Materialize trilingual tables and diagnostics. Only project-digits reads private data."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
import io
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import wish_grid as g
import wish_missing
import wish_scores as score
import wish_structure

AXES=("item","temp","policy","seed","menu","order")
OUT=g.OUT


def subsets(grid,axes):
    yield {"axis":"all","value":"all"},grid
    for axis in axes:
        groups=defaultdict(dict)
        for k,r in grid.items():
            value=g.order(k.menu,k.item) if axis=="order" else getattr(k,axis)
            groups[value][k]=r
        for value in sorted(groups):
            yield {"axis":axis,"value":value},groups[value]


def one_host(tables,p,panel,matched):
    for sub,group in subsets(panel,AXES):
        ok=[r for k,r in group.items() if k in matched]
        base=dict(panel=p,**sub,planned=len(group))
        tables["support"].append(dict(**base,n=len(ok),lost=len(group)-len(ok),
                                      responses_per_setting=len(list(g.study.conditions(p)))))
        for a in g.study.conditions(p):
            h,c,f,s=a
            label=dict(**base,host=h,cue=c,form=f,style=s)
            if sub["axis"]=="all":
                tables["raw"].append(dict(**label,**score.count(r[a] for r in group.values())))
            tables["rates"].append(dict(**label,**score.count(r[a] for r in ok)))
        for h,f,s in product(g.study.hosts(p),g.study.forms(p),g.STYLES):
            x,y=[c for c in g.LANG if c!=h]
            for a,b in ((h,x),(h,y),(x,y)):
                meta=dict(**base,host=h,form=f,style=s,source=a,target=b)
                moves=score.flow((u[h,a,f,s],u[h,b,f,s]) for u in ok)
                tables["transitions"].append(dict(**meta,**moves))


def track(p,grid,h,f):
    pairs=g.paired_mentions(grid,h,f)
    for sub,group in subsets(pairs,("temp","policy","menu","seed")):
        good=g.complete(group)
        for s in g.STYLES:
            hits={c:{k for k,u in good.items() if u[c,s,0]==u[c,s,1]=="N"} for c in g.LANG}
            for c in g.LANG:
                if h==c:
                    continue
                a,b=hits[h],hits[c]
                yield dict(panel=p,host=h,cue=c,form=f,style=s,**sub,planned=len(group),n=len(good),
                           before=len(a),after=len(b),both=len(a&b),gain=len(b-a),loss=len(a-b),
                           neither=len(good)-len(a|b),points=score.pct(len(b)-len(a),len(good)))


def question(tables,p,grid,h,f):
    blocks=g.order_blocks(grid,h,f)
    for sub,group in subsets(blocks,("pair","item","temp","seed")):
        good=g.complete(group)
        for c,s in product(g.LANG,g.STYLES):
            meta=dict(panel=p,host=h,cue=c,form=f,style=s,**sub,planned=len(group))
            def pair(u,pos):
                return u[c,s,pos,"gb"],u[c,s,pos,"bg"]
            gaps=[]
            for j in (1,2,3):
                counts=score.flow(pair(u,j) for u in good.values())
                gaps.append(counts["points"])
                tables["positions"].append(dict(**meta,position=j,**counts))
            joint=Counter((score.step(*pair(u,1)),score.step(*pair(u,3))) for u in good.values())
            names={1:"gain",0:"flat",-1:"loss"}
            cells={a+"_"+b:joint[x,y] for x,a in names.items() for y,b in names.items()}
            tables["order"].append(dict(**meta,n=len(good),first=gaps[0],middle=gaps[1],last=gaps[2],
                                        spread=gaps[0]-gaps[2] if good else None,**cells))


def summarize(panels):
    tables=defaultdict(list)
    for p,panel in panels.items():
        full=g.complete(panel)
        one_host(tables,p,panel,full)
        delta=score.contrasts(p,full)
        tables["criteria"].extend(score.decisions(p,panel,full,delta))
        for (h,c),f,s in product(score.directions(p),g.study.forms(p),g.STYLES):
            stats=score.sensitivity(panel,full,h,c,f,s)
            tables["sensitivity"].append(dict(panel=p,host=h,cue=c,form=f,style=s,**stats))
        for h,f in product(g.study.hosts(p),g.study.forms(p)):
            tables["tracking"].extend(track(p,panel,h,f))
            question(tables,p,panel,h,f)
        if p=="main":
            tables.update(wish_structure.tables(full))
            for f,s in product(g.FORMS,g.STYLES):
                tables["matrix"].append(score.all_languages(full,f,s))
                for h,c in score.PAIRS:
                    tables["reciprocal"].append(score.reciprocal(full,h,c,f,s))
            tables["format"].extend(score.format_effects(full,h,c) for h,c in score.DIRECTIONS)
    return tables


def interpretations(rows,strict,digits):
    for mode in g.MODES:
        panels=strict if mode=="strict" else g.grid(rows,mode,digits)
        for p,grid in panels.items():
            valid=sum(bool(y) for u in grid.values() for y in u.values())
            full=g.complete(grid)
            delta=score.contrasts(p,full)
            for r in score.decisions(p,grid,full,delta):
                yield dict(mode=mode,valid_panel=valid,**r)


def save(name,rows,mode,folder=OUT,fields=None):
    if mode not in ("write","check"):
        raise ValueError(mode)
    columns=fields or tuple(rows[0])
    buf=io.StringIO()
    writer=csv.DictWriter(buf,fieldnames=columns,lineterminator="\n")
    writer.writeheader()
    for r in rows:
        if set(r)!=set(columns):
            raise ValueError("Non-uniform table "+name)
        writer.writerow({k:round(x,9) if isinstance(x,float) else x for k,x in r.items()})
    file=folder/(name+".csv")
    data=buf.getvalue().encode()
    if mode=="write":
        folder.mkdir(exist_ok=True,parents=True)
        file.write_bytes(data)
    elif data!=file.read_bytes():
        raise ValueError("Changed table "+name)


def extract_digits(rows):
    path=g.study.RAW/g.study.WAVE/"generation.sqlite3"
    entries=[]
    with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        for r in rows:
            if r["status"]!="invalid_output":
                continue
            body,=db.execute("SELECT body FROM attempt WHERE id=? AND http=200",(r["id"],)).fetchone()
            text=json.loads(body)["choices"][0]["message"]["content"].strip()
            code=""
            if len(text)==1 and text.isdecimal() and not text.isascii():
                code=f"U+{ord(text):04X}"
            entries.append(dict(id=r["id"],codepoint=code))
    return entries


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("write","check","project-digits"))
    args=parser.parse_args()
    rows,seal=g.read_public()
    codes=OUT/"digit_codes.csv"
    if args.action=="project-digits":
        save("digit_codes",extract_digits(rows),"check" if codes.exists() else "write",
             fields=("id","codepoint"))
        return
    with codes.open(newline="") as src:
        digits=g.same_projection(rows,list(csv.DictReader(src)))
    panels=g.grid(rows)
    tables=summarize(panels)
    tables["components"]=list(wish_missing.components(panels))
    tables["losses"]=list(wish_missing.losses(rows))
    tables["digit_readings"]=list(interpretations(rows,panels,digits))
    for name,records in tables.items():
        save(name,records,args.action)
    print(seal["request_status"])
    for r in tables["criteria"]:
        v=r["estimate"]
        print(r["panel"],r["test"],r["host"],r["cue"],r["decision"],r["n"],
              round(v,3) if v is not None else "insufficient")


if __name__=="__main__":
    main()
