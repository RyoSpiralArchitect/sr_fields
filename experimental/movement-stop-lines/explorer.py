"""Render a standalone Japanese explorer from the matched public block table."""
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import summarize as a


def render(folder=a.OUT):
    with (folder/"blocks.csv").open(newline="",encoding="utf8") as stream:
        blocks=list(csv.DictReader(stream))
    data=[]
    for b in blocks:
        data.append([b["menu"],b["policy"],b["temperature"],int(b["seed"]),
                     *[b[c] for c in a.LINES]])
    if len(data)!=2048 or len({tuple(r[:4]) for r in data})!=2048:
        raise ValueError("Expected 2,048 matched blocks")
    template=(a.s.HERE/"template.html").read_text(encoding="utf8")
    payload=json.dumps([list(a.s.LINES.values()),data],ensure_ascii=False,separators=(",",":"))
    (folder/"explorer.html").write_text(template.replace("/*DATA*/null",payload.replace("<","\\u003c")),encoding="utf8")


if __name__=="__main__":
    render()
