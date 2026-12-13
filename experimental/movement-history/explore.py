"""Pack shared deletion controls once. No network dependencies."""
from pathlib import Path
import csv
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import analyze as a


def render(folder=a.OUT):
    groups = {}
    for name,columns in [("blocks",a.FIELDS),("number",a.BARE)]:
        with (folder/(name+".csv")).open(newline="") as stream:
            for r in csv.DictReader(stream):
                key = r["policy"],r["temp"],int(r["seed"])
                values = [r["_".join(f)] for f in columns]
                if int(r["complete"])!=int(all(values)):
                    raise ValueError("Block mismatch")
                groups.setdefault(key,{})[r["order"]] = "".join("1" if v=="S" else "0" if v else "?" for v in values)
    rows = [[*k,*(z[o] for o in (*a.ORDERS,"-A","-B"))] for k,z in sorted(groups.items())]
    if len(rows)!=384:
        raise ValueError("Missing settings")
    data = dict(rows=rows,lines=[[a.h.prev.LINES[l][t] for l in a.h.LANG] for t in a.h.LINES],
                chat=list(a.h.CHAT.values()),labels=[[a.h.prev.ITEMS[l][k],a.h.ALT[l][k]]
                    for l in a.h.LANG for k in a.h.ORDERS["A"]])
    src = (HERE/"template.html").read_text()
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
    (folder/"explorer.html").write_text(src.replace("/*DATA*/null",payload))


if __name__=="__main__":
    render()
