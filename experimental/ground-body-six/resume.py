"""Opt-in continuation of one interrupted panel, with no new IDs or retries.

Use the original scheduler, quota, inventory lock and single-attempt ledger.
Try the first untouched slot alone. Stop feeding jobs on a fresh HTTP 429
and allow already dispatched requests to be journaled before returning.
"""
import argparse
import json
from pathlib import Path
import sys
from threading import Event
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from snapshot import OUT,extract,s


def wrap(transport):
    stopped=Event()
    original=transport.run_jobs

    class Guard(transport.Transport):
        def send(self,body):
            result=super().send(body)
            if result[0]==429:
                stopped.set()
            return result

    def pending(jobs):
        for job in jobs:
            if stopped.is_set():
                break
            yield job

    def guarded(db,jobs,budget,protocol,rates,label,workers,**kw):
        previous={r[0] for r in db.execute('select id from attempt')}
        todo=[j for j in jobs if j[0] not in previous]
        if not todo:
            return
        with patch.object(transport,'Transport',Guard):
            original(db,todo[:1],budget,protocol,rates,label,1,**kw)
            status=db.execute('select http from attempt where id=?',(todo[0][0],)).fetchone()
            if status!=(200,):
                raise RuntimeError('First untouched slot failed. Paused with receipt retained.')
            if len(todo)>1:
                original(db,pending(todo[1:]),budget,protocol,rates,label,workers,**kw)
            if stopped.is_set():
                raise RuntimeError('HTTP 429. Paused after draining in-flight work.')
    return guarded


def preflight(panel):
    seal=json.loads((OUT/'coverage.json').read_text())[panel]
    text,actual=extract(panel,seal['started'])
    if actual!=seal or (OUT/(panel+'.csv')).read_bytes()!=text.encode():
        raise ValueError('Interrupted prefix changed')
    _,current=extract(panel)
    print(panel,current['unattempted'],'untouched IDs')
    return current['unattempted']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('panel',choices=s.PANELS)
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    s.configure()
    if preflight(args.panel) and args.live:
        transport=s.live.transport
        with patch.object(transport,'run_jobs',wrap(transport)):
            s.collect.execute(args.panel,'run')
        s.verified(args.panel)
