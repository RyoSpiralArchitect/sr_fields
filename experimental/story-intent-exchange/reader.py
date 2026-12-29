"""One offline page. Generate from independently checkable CSV tables and digit choices."""
import argparse
import csv
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import story as a
from exchange import s
x=a.x


def read(name):
    with (a.OUT/(name+".csv")).open(newline="") as stream:
        return list(csv.DictReader(stream))


def choices(grid):
    # The unit of display is four successive characters for one matched setting.
    def key(h,c,i,p,o):
        return "/".join((h,c,i,p,o))
    return {key(h,c,i,p,o):"".join(grid[h,c][a.Slot(n,t,i,p,o)][f] or "-"
                  for n,t,f in product(x.SEEDS,s.TEMPS,a.FRAMES))
            for h,c,i,p,o in product(s.LANG,s.LANG,"AB",a.ARMS,a.ORDERS)}


def content(grid):
    return dict(cases=s.SCENES,cues=x.CUES,frames=a.FRAMES,arms=a.ARMS,orders=a.ORDERS,
                temps=s.TEMPS,seeds=x.SEEDS,evidence=choices(grid))


def render(data):
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    return (x.HERE/"template.html").read_text().replace("/*DATA*/",raw)


def build():
    x.configure()
    data=content(a.grid_from(x.verified("exchange")[0].values()))
    data.update({name:read(name) for name in ("primary","coverage","opening","tests","single","original_eight")})
    data["changes"]=[r for r in read("cue_changes") if r["axis"]=="all"]
    data["languages"]=[r for r in read("languages") if r["axis"]=="all"]
    data["positions"]=[r for r in read("question_position") if r["axis"]=="all"]
    data["tracking"]=[r for r in read("tracking_changes") if r["axis"]=="all"]
    data["six"]=[r for r in read("six") if r["arm"]=="all" and r["scene"]!="all"]
    data["overlap"]=[r for r in read("overlap") if r["scene"]=="all" and r["variant"]=="all"]
    return render(data)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("write","check"))
    args=parser.parse_args()
    target=a.OUT/"explorer.html"
    html=build()
    if args.mode=="write":
        target.write_text(html)
    elif target.read_text()!=html:
        raise ValueError("Reader drift")
