"""Keep failed transport probes and use the next registered matching slot."""
from contextlib import closing
from pathlib import Path
import fcntl
import json
import sqlite3
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import placement as f

def resume(panel):
    f.configure()
    if panel not in f.PANELS:
        raise ValueError(panel)
    jobs,maps,n,up,blocked = f.build(panel)
    raw = f.RAW/panel
    path = raw/"generation.sqlite3"
    guard = raw/"generation.lock"
    if not path.exists() or (f.RESULTS/panel).exists():
        raise ValueError("Unexpected panel state")
    inventory = f.live.inventory(jobs)
    expected = dict(inventory=inventory,map_sha256=f.live.sha(f.live.packed(maps)),
                    upstream=up,blocked=blocked,checks=[j[0] for j in jobs[:n]])
    if json.loads((raw/"inventory.json").read_text())!=expected:
        raise ValueError("Original schedule mismatch")
    budget = f.BUDGET[panel]
    if sum(j[4] for j in jobs)>budget:
        raise ValueError("Budget")
    with guard.open("r+") as stream:
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with closing(sqlite3.connect(path.as_uri()+"?mode=rw",uri=True)) as db:
            if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone()!=(inventory,):
                raise ValueError("Journal identity")
            def dispatch(batch,workers):
                f.live.transport.run_jobs(db,batch,budget,f.en.PACE,f.old.RATES,panel,workers,
                                          network_failure_limit=8)
            for j in jobs[:n]:
                first=maps[j[0]]
                candidates=[j]+[z for z in jobs[n:] if all(maps[z[0]][k]==first[k]
                                for k in ("system","policy"))]
                for job in candidates[:4]:
                    key=job[0]
                    if job!=j:
                        print("Probe",j[0],"checking",key,flush=True)
                    dispatch([job],1)
                    db.row_factory=sqlite3.Row
                    row=db.execute("SELECT * FROM attempt WHERE id=?",(key,)).fetchone()
                    db.row_factory=None
                    if row["http"] is None and row["error"]=="SSLError":
                        continue
                    if f.collect.output(panel,maps[key],row)[0]!="completed":
                        raise ValueError("Scheduled check failed for "+key)
                    break
                else:
                    raise ValueError("Too many transport errors")
            dispatch(jobs,48)
        f.collect.publish(panel,path,jobs,maps,up,blocked)


if __name__=="__main__":
    resume(sys.argv[1])
