"""Bounded disjoint-seed check when the Batch tail is still pending."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import statistics
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BATCH_RUN = ROOT/'.runs'/HERE.name
RUN = BATCH_RUN/'direct-check'
sys.path.insert(0,str(HERE.parent/'english-powerset'))
import batch
import design
from analyze import outcome, save_csv

SEED = 5189


def once(request):
    try:
        raw = batch.api('POST','chat/completions',design.packed(request['body']),timeout=60)
        record = {'custom_id':request['custom_id'],
                  'response':{'status_code':200,'body':json.loads(raw)},'error':None}
    except (OSError, RuntimeError, ValueError) as exc:
        record = {'custom_id':request['custom_id'],'response':None,'error':type(exc).__name__}
    design.write_once(RUN/(request['custom_id']+'.json'),record)
    return record


def main():
    protocol = design.read(HERE/'protocol.json')
    lock = design.read(HERE/'design-lock.json')
    frozen = (BATCH_RUN/'requests.jsonl').read_bytes()
    assert design.sha(frozen)==lock['input_jsonl_sha256'] and SEED not in protocol['seeds']
    status = batch.status(BATCH_RUN)
    if (status['status']!='in_progress' or status['request_counts']['completed']==lock['requests']
            or time.time()-status['in_progress_at']<1200):
        print('Direct check skipped: its fixed Batch-state condition is not met.')
        return
    source_seed = protocol['seeds'][0]
    rows = [{**r, 'custom_id':r['custom_id'].rsplit('-s',1)[0]+f'-s{SEED}',
             'body':{**r['body'],'seed':SEED}}
            for r in map(json.loads,frozen.splitlines()) if r['body']['seed']==source_seed]
    assert len(rows)==len({r['custom_id'] for r in rows})==384
    bound = sum(.40*(64+sum(len(m['content'].encode()) for m in r['body']['messages']))
                +1.60*r['body']['max_completion_tokens'] for r in rows)/1e6
    assert bound<.30
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    design.write_once(RUN/'attempt.json',dict(seed=SEED,requests=rows,listed_bound=bound,
                      plan_sha256=design.sha((HERE/'direct-check.md').read_bytes())))
    first = [once(r) for r in rows[:2]]
    if any(r['error'] for r in first):
        raise SystemExit('The first matched block encountered a provider or transport error; its records were kept.')
    with ThreadPoolExecutor(max_workers=8) as pool:
        received = first+list(pool.map(once,rows[2:]))
    measured, usage, statuses = {}, Counter(), Counter()
    for record in received:
        key = record['custom_id']
        state,text,body = outcome(record,protocol['model'])
        statuses[state]+=1
        tokens = body.get('usage') or {}
        usage.update(input=tokens.get('prompt_tokens',0),output=tokens.get('completion_tokens',0))
        measured[key] = int('?' in text) if state=='completed' else None
    complete = []
    for r in rows:
        key = r['custom_id']
        if '-talk-m' not in key:
            continue
        a,b = measured[key],measured[key.replace('-talk-m','-help-m')]
        if a is not None and b is not None:
            complete.append((key.rsplit('-a',1)[0],a,b))
    effects = []
    for scene in protocol['new_scenes']+protocol['reference_scenes']:
        selected = [(a,b) for name,a,b in complete if name==scene]
        effects.append(dict(scene=scene,n=len(selected),talk_hits=sum(a for a,_ in selected),
                 help_hits=sum(b for _,b in selected),
                 delta_pp=100*statistics.fmean(b-a for a,b in selected) if selected else None))
    dest = HERE/'results'/'direct-check'
    dest.mkdir(parents=True,exist_ok=True)
    save_csv(dest/'scene-effects.csv',effects)
    summary = dict(seed=SEED,statuses=dict(statuses),usage=dict(usage),
                   cost_at_historical_standard_prices_usd=(.4*usage['input']+1.6*usage['output'])/1e6,
                   output_receipts_sha256=design.sha(design.packed(received)))
    (dest/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    main()
