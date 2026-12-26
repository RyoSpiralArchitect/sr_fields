"""Build the bilingual offline reader with a one-character record per scheduled reply."""
import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analysis as a
s=a.s
HERE=s.HERE
TARGET=a.OUT/"explorer.html"


def strings(grid):
    slots=list(a.group_slots())
    return {"/".join((p,h,*cond)):"".join(g[k][cond] or "-" for k in slots)
            for (p,h),g in grid.items() for cond in sorted(a.assignments(p))}


def prompts():
    host={}
    for p,h in a.FRAMES:
        menu,text=s.prompt(p,h,"en","original","inline","A","RSQ")
        instruction,_,options=text.split("\n\n")
        lines=dict(zip(menu,[r.split(". ",1)[1] for r in options.splitlines()]))
        host[p+"/"+h]=dict(instruction=instruction,text=s.s.SCENES["story"][h]["text"],lines=lines)
    sentences={"/".join((p,f,c,i)):s.wish(p,c,f,i) for p in s.PANELS
               for f in a.forms(p) for c in s.LANG for i in "AB"}
    nouns={p+c:{item:s.noun(p,c,item) for item in "AB"} for p in s.PANELS for c in s.LANG}
    return dict(hosts=host,lines=sentences,nouns=nouns,quotes=s.MATERIAL["quotation"])


def earlier():
    """Keep the original publication denominators and recorded roles."""
    root=HERE.parent/"story-intent-exchange"/"results"/"analysis"
    def select(file,**constraints):
        with (root/(file+".csv")).open(newline="") as stream:
            row,=(r for r in csv.DictReader(stream)
                  if r["axis"]=="all" and all(r[k]==v for k,v in constraints.items()))
        return row
    change=select("cue_changes",frame="end_want",before_lang="enen")
    track=select("tracking_changes",frame="end_want",host="en")
    gaps=[select("question_position",frame="end_want",host="en",cue="en",position=pos)
          for pos in ("1","3")]
    return dict(n=int(change["n"]),en=int(change["before"]),ja=int(change["after"]),
                paired=int(track["n"]),follow_en=int(track["en"]),follow_ja=int(track["ja"]),
                first=float(gaps[0]["points"]),last=float(gaps[1]["points"]))


def content(grid,seal,criteria,sensitivity):
    return dict(**prompts(),prior=earlier(),seeds=s.SEEDS,temps=s.TEMPS,forms=s.FORMS,styles=s.FORMATS,
                menus=[layout.translate(str.maketrans("RS","AB")) for layout in s.MENUS],
                arms=list(a.ARMS.values()),answers=strings(grid),criteria=criteria,
                sensitivity=sensitivity,counts=seal["request_status"],usd=seal["estimated_usd"],
                reserve=seal["unmetered_cap_usd"],model=s.prev.MODEL)


def render(data):
    body=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    script=(HERE/"reader.js").read_text()
    return (HERE/"template.html").read_text().replace("/*SCRIPT*/",script).replace("/*DATA*/",body)


def table(name):
    with (a.OUT/(name+".csv")).open(newline="") as stream:
        return list(csv.DictReader(stream))


def build():
    s.configure()
    rows,seal=s.verified()
    grid=a.grid_from(rows.values())
    return render(content(grid,seal,table("criteria"),table("sensitivity")))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","check"))
    args=cli.parse_args()
    html=build()
    if args.mode=="write":
        TARGET.write_text(html)
    elif TARGET.read_text()!=html:
        raise ValueError("Reader drift")
