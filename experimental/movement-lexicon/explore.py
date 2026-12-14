"""Generate a bilingual, offline view of aggregate counts and individual trajectories."""
import csv,json
from pathlib import Path

ROOT=Path(__file__).resolve().parent


def render(folder):
    data={}
    for name in ("summary","checks","contexts","paths","history","times","influence"):
        with (folder/(name+".csv")).open(newline="") as s:
            data[name]=list(csv.DictReader(s))
    page=(ROOT/"template.html").read_text()
    js=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    (folder/"explorer.html").write_text(page.replace("/*DATA*/null",js))


if __name__=="__main__":
    render(ROOT/"results"/"analysis")
