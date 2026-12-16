"""Inline the public transition counts in an offline Japanese explorer."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "analysis"


def read(name):
    with (OUT / (name+".csv")).open(newline="",encoding="utf8") as f:
        return list(csv.DictReader(f))


def render():
    codes = ("R","L","F","S","SF","B","SB")
    cells = {}
    for r in read("../next/observations"):
        if r["status"]!="completed":
            continue
        sample = "scripted" if r["task"]=="fixed" else "free"
        key = ".".join([sample,r["path"],r["arm"],r["second"],codes[int(r["initial"])-1],r["policy"]])
        cells.setdefault(key,[0]*7)[int(r["item"])-1] += 1
    paired = [[r[k] for k in ("sample","arm","second","initial","policy","direct","delayed")]
              for r in read("pairs")]
    inputs = json.dumps([cells,paired],separators=(",",":"))
    page = (HERE/"template.html").read_text(encoding="utf8")
    (OUT/"explorer.html").write_text(page.replace("/*DATA*/null",inputs),encoding="utf8")


if __name__=="__main__":
    render()
