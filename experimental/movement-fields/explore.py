"""Pack final action indicators into a portable bilingual reader."""
from pathlib import Path
import sys
import csv
import json

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import analyze as a


def render(folder=a.OUT):
    data = {}
    with (folder/"blocks.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            setting = row["order"],row["system"],int(row["seed"]),row["temp"]
            code = [row["_".join(x)] for x in a.SLOTS]
            if int(all(code))!=int(row["complete"]):
                raise ValueError("Completeness mismatch")
            data.setdefault(setting,{})[row["policy"]] = "".join(
                "1" if x=="S" else "0" if x else "?" for x in code)
    if len(data)!=384:
        raise ValueError("Inventory mismatch")
    payload = dict(fields=a.f.NAMES,rows=[[*k,[d[p] for p in a.f.POLICIES]] for k,d in sorted(data.items())])
    js = json.dumps(payload,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    src = (HERE/"template.html").read_text(encoding="utf8")
    (folder/"explorer.html").write_text(src.replace("/*DATA*/null",js),encoding="utf8")


if __name__=="__main__":
    render()
