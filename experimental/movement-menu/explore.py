"""Create the offline bilingual reader from audited block codes."""
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import analyze as a


def render(folder=a.OUT):
    with (folder / "blocks.csv").open(encoding="utf8",newline="") as f:
        blocks = list(csv.DictReader(f))
    if len(blocks) != 1536:
        raise ValueError("Incomplete study")
    rows = []
    for b in blocks:
        values = [b["_".join(k)] for k in a.FIELDS]
        bits = "".join("1" if x=="S" else "0" for x in values) if all(values) else ""
        if bool(bits) != bool(int(b["complete"])):
            raise ValueError("Block mismatch")
        rows.append([b["order"],b["policy"],b["temp"],int(b["seed"]),bits])
    data = dict(rows=rows,cells=a.CELLS,lines=[[a.m.prev.LINES[l][t] for l in a.m.LANG] for t in a.m.LINES])
    html = (HERE / "template.html").read_text(encoding="utf8")
    content = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    (folder / "explorer.html").write_text(html.replace("/*DATA*/null",content),encoding="utf8")


if __name__ == "__main__":
    render()
