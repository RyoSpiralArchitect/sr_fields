"""Self-contained bilingual explorer of frozen semantic and observed action distances."""
import csv,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent


def render(folder):
    data={}
    for key in ("pairs","correlations","profiles","checks","contexts","times","history","paths","returns","repeatability","seed-halves"):
        with (folder/(key+".csv")).open(newline="") as s:
            data[key]=list(csv.DictReader(s))
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    (folder/"explorer.html").write_text((ROOT/"template.html").read_text().replace("/*DATA*/null",raw))


if __name__=="__main__":
    render(ROOT/"results"/"analysis")
