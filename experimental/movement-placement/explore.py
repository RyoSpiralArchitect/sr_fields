"""Generate a self-contained bilingual reader from the verified tables."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(folder):
    def load(name):
        with (folder/(name+".csv")).open(newline="") as stream:
            return list(csv.DictReader(stream))
    p = json.loads((HERE/"design-lock.json").read_text())["pairs"]
    payload = dict(pairs=p, effects=load("estimates"), policies=load("paired"), checks=load("checks"),revisit=load("revisit"),focused=load("focused"))
    js = json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    src = (HERE/"template.html").read_text(encoding="utf8")
    (folder/"explorer.html").write_text(src.replace("/*DATA*/null",js),encoding="utf8")


if __name__=="__main__":
    render(HERE/"results"/"analysis")
