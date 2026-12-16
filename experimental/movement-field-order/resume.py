"""Resume panel one after a transport failure on its fourth format probe.

Check the next already scheduled English BT neutral item in hash order.
Retain the missing slot. Never replace, remove or reissue its ID.
"""
from contextlib import closing
from pathlib import Path
import fcntl
import json
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import sequence as f

FAILED = "138001-0.8-BA-en-BT_neutral-ja-en-ja-ready"


def resume():
    f.configure()
    panel = "seed1"
    jobs,maps,n,up,blocked = f.build(panel)
    raw = f.RAW/panel
    path = raw/"generation.sqlite3"
    guard = raw/"generation.lock"
    if not path.exists() or (f.RESULTS/panel).exists() or jobs[3][0]!=FAILED:
        raise ValueError("Unexpected panel state")
    inventory = f.live.inventory(jobs)
    expected = dict(inventory=inventory,map_sha256=f.live.sha(f.live.packed(maps)),
                    upstream=up,blocked=blocked,checks=[j[0] for j in jobs[:n]])
    if json.loads((raw/"inventory.json").read_text())!=expected:
        raise ValueError("Original schedule mismatch")
    budget = f.BUDGET[panel]
    if sum(j[4] for j in jobs)>budget:
        raise ValueError("Budget")
    fallback = next(j for j in jobs[n:] if maps[j[0]]["system"]=="en"
                    and maps[j[0]]["policy"]=="BT_neutral")
    print("Additional check within inventory",fallback[0],flush=True)
    with guard.open("r+") as stream:
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with closing(sqlite3.connect(path.as_uri()+"?mode=rw",uri=True)) as db:
            if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone()!=(inventory,):
                raise ValueError("Journal identity")
            if db.execute("SELECT http,error FROM attempt WHERE id=?",(FAILED,)).fetchone()!=(None,"SSLError"):
                raise ValueError("Expected one transport error")
            def dispatch(batch,workers):
                f.live.transport.run_jobs(db,batch,budget,f.en.PACE,f.old.RATES,panel,workers,
                                          network_failure_limit=8)
            for j in jobs[:n]:
                job = fallback if j[0]==FAILED else j
                key = job[0]
                dispatch([job],1)
                db.row_factory=sqlite3.Row
                row=db.execute("SELECT * FROM attempt WHERE id=?",(key,)).fetchone()
                db.row_factory=None
                if f.collect.output(panel,maps[key],row)[0]!="completed":
                    raise ValueError("Scheduled check failed for "+key)
            dispatch(jobs,48)
        f.collect.publish(panel,path,jobs,maps,up,blocked)


if __name__=="__main__":
    resume()
