"""A self-contained, bilingual explorer of paired language settings."""
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as a


def load(stem):
    with (a.OUT/(stem+".csv")).open(newline="",encoding="utf8") as f:
        return list(csv.DictReader(f))


def dashboard():
    # Only static material and validated action codes enter the page.
    d=dict(first=load("first"),fork=load("fork"),
           labels=[list(s.LINES.values()) for s in (a.c.ja,a.c)],
           blocks=[[r["lang"],r["menu"],r["policy"],r["temperature"],int(r["full"]),
                    *[r[k] for k in a.c.LINES]] for r in load("sentence-blocks")])
    if len(d["blocks"])!=4096:
        raise ValueError("Expected two languages in 2,048 settings")
    page=(a.HERE/"template.html").read_text(encoding="utf8")
    data=json.dumps(d,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    (a.OUT/"explorer.html").write_text(page.replace("/*DATA*/null",data),encoding="utf8")


if __name__=="__main__":
    dashboard()
