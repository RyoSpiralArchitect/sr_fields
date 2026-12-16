"""Check paired provider-reported input token differences using private journals."""
from contextlib import closing
from collections import defaultdict, Counter
import sqlite3
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a

f=a.f


def run():
    usage=defaultdict(dict)
    for panel in f.PANELS:
        path = f.RAW/panel/"generation.sqlite3"
        jobs,maps,_ = f.schedule(panel)
        with closing(sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)) as db:
            check = db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone()
            if check!=(f.live.inventory(jobs),):
                raise ValueError("Different journal")
            for key,model,body in db.execute("SELECT id,model,body FROM attempt WHERE http=200"):
                metered = f.live.transport.meter(body,f.old.RATES[model])
                if metered:
                    m=maps[key]
                    block=tuple(m[k] for k in ("system","arm","second","seed","temperature",
                                               "first_menu","insert","question","condition"))
                    usage[block][m["policy"]]=metered[0]["input"]
    rows=[]
    for l in f.LANG:
        for pair in f.PAIRS:
            for ref,alt in (("XY","YX"),("XV","VX"),("UY","YU"),("UV","VU"),
                            ("XY","XYswap"),("YX","YXswap"),("XY","XV"),("XY","UY"),("XY","UV")):
                x,y=pair+"_"+ref,pair+"_"+alt
                delta=Counter(d[y]-d[x] for k,d in usage.items() if k[0]==l and x in d and y in d)
                for diff,count in sorted(delta.items()):
                    rows.append(dict(system=l,pair=pair,reference=x,comparison=y,
                                     characters=len(f.system(l,y))-len(f.system(l,x)),
                                     token_delta=diff,n=count))
    return rows


if __name__=="__main__":
    f.configure()
    a.save("token-deltas",run())
