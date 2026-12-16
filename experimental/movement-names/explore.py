"""Self-contained bilingual reader for matched aggregate counts."""
from pathlib import Path
import csv,json

HERE=Path(__file__).resolve().parent


def render(folder):
    def load(table):
        with (folder/(table+".csv")).open(newline="") as stream:
            return list(csv.DictReader(stream))
    data=dict(profiles=load("profiles-matched"),estimates=load("estimates"),checks=load("checks"),
              waves=load("revisit"),repeat=load("repeated-arms"),temporal=load("time-effects"),
              paths=load("paths"),times=load("wave-times"))
    src=(HERE/"template.html").read_text()
    (folder/"explorer.html").write_text(src.replace("/*DATA*/null",json.dumps(
        data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")))


if __name__=="__main__":
    render(HERE/"results"/"analysis")
