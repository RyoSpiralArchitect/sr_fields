"""Pack action codes and the frozen wording into a bilingual offline explorer."""
import csv
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import analyze as a


def render(folder=a.OUT):
    with (folder/"blocks.csv").open(newline="",encoding="utf8") as f:
        blocks=list(csv.DictReader(f))
    if len(blocks)!=2048:
        raise ValueError("Incomplete block table")
    conditions=["checked","ready","missing","action","number","direct"]
    codes=["","R","L","F","S","SF","B","SB"]
    data=[]
    for r in blocks:
        chars=[]
        for t in conditions:
            for x in a.CELLS:
                field=(x if t!="direct" else x[:2]+"-")+"_"+t
                chars.append(str(codes.index(r[field])))
        data.append([r["policy"],r["temp"],r["order"],int(r["seed"]),''.join(chars)])
    payload=dict(cells=a.CELLS,rows=data,phrases=[[a.c.LINES[l][t] for l in a.c.LANG] for t in conditions])
    template=(HERE/"template.html").read_text(encoding="utf8")
    page=template.replace("/*DATA*/null",json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c"))
    (folder/"explorer.html").write_text(page,encoding="utf8")


if __name__=="__main__":
    render()
