"""Reconcile the replication and join a reply-only reading after labels are locked."""
import argparse
from collections import Counter
import csv
import itertools
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1]/'.runs'/HERE.name
RESULTS = HERE/'results'
sys.path.insert(0, str(HERE.parent/'english-powerset'))
import design
from analyze import outcome, save_csv

METRICS = ('question','action','information')
FAMILIES = ('talk','help')


def load(here=HERE, run=RUN):
    protocol = design.read(here/'protocol.json')
    lock = design.read(here/'design-lock.json')
    receipt = design.read(run/'collection.json')
    assert design.sha((here/'protocol.json').read_bytes()) == lock['protocol_sha256']
    assert design.sha((here/'plan.md').read_bytes()) == lock['plan_sha256']
    assert receipt['batch']['metadata']['design_sha256'] == lock['input_jsonl_sha256']
    if receipt['batch']['status'] == 'completed':
        assert receipt['batch']['request_counts']['total'] == lock['requests']
    selected = set(protocol['reading_blocks'])
    expected = {}
    for case, entry in protocol['cases'].items():
        for mask, seed in itertools.product(protocol['masks'], protocol['seeds']):
            slot = design.slot_id(mask, seed)
            paired = f'{case.rsplit("-",1)[0]}-{slot}'
            expected[case+'-'+slot] = {**{k:v for k,v in entry.items() if k != 'input'},
                                       'mask':mask, 'seed':seed, 'block':paired,
                                       'in_reading':int(paired in selected),
                                       'status':'missing','reply':''}
    assert len(expected) == lock['requests']
    assert sum(row['in_reading'] for row in expected.values()) == 2*len(selected)
    seen = set()
    usage = Counter()
    for filename, digest in receipt['files'].items():
        assert filename in ('output.jsonl','errors.jsonl')
        content = (run/filename).read_bytes()
        assert design.sha(content) == digest
        for item in map(json.loads, content.splitlines()):
            key = item['custom_id']
            assert key in expected and key not in seen
            seen.add(key)
            status, reply, body = outcome(item, protocol['model'])
            expected[key].update(status=status,reply=reply)
            tokens = body.get('usage') or {}
            usage.update(input=tokens.get('prompt_tokens',0),output=tokens.get('completion_tokens',0))
    return list(expected.values()), receipt, usage


def packet(rows):
    forms = {(r['scene'],r['reply']) for r in rows if r['in_reading'] and r['status']=='completed'}
    ordered = sorted(forms, key=lambda v:design.sha(design.packed(['fresh-seed-reading',*v])))
    return [dict(id=f'{i:03}',scene=scene,reply=reply)
            for i,(scene,reply) in enumerate(ordered,1)]


def blind(here=HERE, run=RUN):
    rows, _, _ = load(here, run)
    reading = packet(rows)
    path = run/'blind-reading.tsv'
    with path.open('x', newline='') as handle:
        path.chmod(0o600)
        writer = csv.DictWriter(handle,fieldnames=['id','scene','reply'],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(reading)
    print(f"Private reading packet: {len(reading)} distinct eligible scene/reply forms in {sum(row['in_reading'] for row in rows)} selected slots.")


def read_labels(rows, run=RUN):
    reading = packet(rows)
    path = run/'blind-labels.tsv'
    raw = path.read_bytes()
    with path.open(newline='') as handle:
        labels = list(csv.DictReader(handle,delimiter='\t'))
    by_id = {r['id']:r for r in labels}
    assert len(labels)==len(by_id)==len(reading)
    assert set(by_id)=={r['id'] for r in reading}
    decode = {'0':0,'1':1,'?':None}
    values = {(r['scene'],r['reply']):tuple(decode[by_id[r['id']][k]] for k in ('action','information'))
              for r in reading}
    receipt = dict(labels_sha256=design.sha(raw), ordered_packet_sha256=design.sha(design.packed(reading)),
                   distinct_forms=len(reading), reader='one model reader; only scene and reply visible')
    path = run/'reading-lock.json'
    if path.exists():
        assert design.read(path)==receipt
    else:
        design.write_once(path,receipt)
    return values, receipt


def matched_pairs(rows):
    blocks = {}
    for r in rows:
        blocks.setdefault(r['block'],{})[r['family']] = r
    assert all(set(block)==set(FAMILIES) for block in blocks.values())
    return [(b['talk'],b['help']) for b in blocks.values()
            if all(r['status']=='completed' for r in b.values())]


def comparisons(rows):
    pairs = matched_pairs(rows)
    protocol = design.read(HERE/'protocol.json')
    selectors = [('overall','all','all'), *[('scene',s,'all') for s in ('deadline','guitar')],
                 *[('wording',s,p) for s in ('deadline','guitar') for p in range(3)],
                 *[('seed','all',s) for s in protocol['seeds']],
                 *[('mask','all',mask) for mask in protocol['masks']]]
    effects = []
    for group,scene,level in selectors:
        for metric in METRICS:
            if group in ('seed','mask') and metric!='question':
                continue
            subset = [(a,b) for a,b in pairs if
                      (scene=='all' or a['scene']==scene) and
                      (group!='wording' or a['pair']==level) and
                      (group not in ('seed','mask') or a[group]==level) and
                      (metric=='question' or a['in_reading'])]
            known = [(a[metric],b[metric]) for a,b in subset
                     if a[metric] is not None and b[metric] is not None]
            talk_hits = sum(a for a,_ in known)
            help_hits = sum(b for _,b in known)
            n = len(known)
            effects.append(dict(group=group,scene=scene,level=level,metric=metric,
                                eligible_pairs=len(subset),scored_pairs=n,unclear_pairs=len(subset)-n,
                                talk_hits=talk_hits,help_hits=help_hits,delta_pp=(help_hits-talk_hits)*100/n if n else None))
    return effects


def score_rows(here=HERE, run=RUN):
    source, receipt, usage = load(here, run)
    labels, label_receipt = read_labels(source, run)
    rows = []
    for r in source:
        eligible = r['status']=='completed'
        action, information = labels[r['scene'],r['reply']] if eligible and r['in_reading'] else (None,None)
        rows.append({**{k:v for k,v in r.items() if k!='reply'},
                     'question':int('?' in r['reply']) if eligible else None,
                     'action':action,'information':information})
    summary = dict(statuses=dict(Counter(r['status'] for r in rows)),provider_status=receipt['batch']['status'],
                   provider_output_sha256=receipt['files'],usage=dict(usage), reading=label_receipt,
                   cost_at_historical_listed_prices_usd=(.2*usage['input']+.8*usage['output'])/1e6)
    return rows, summary


def reveal():
    rows, summary = score_rows()
    RESULTS.mkdir(exist_ok=True)
    save_csv(RESULTS/'slots.csv',rows)
    save_csv(RESULTS/'effects.csv',comparisons(rows))
    (RESULTS/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['blind','reveal'])
    {'blind':blind,'reveal':reveal}[parser.parse_args().action]()
