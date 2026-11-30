"""Reconcile provider receipts and estimate matched contrasts."""
from collections import Counter
import itertools
import json
import statistics
import sys

from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'english-powerset'))
import design
from analyze import outcome, save_csv
from features import features

RUN = HERE.parents[1]/'.runs'/HERE.name
RESULTS = HERE/'results'
METRICS = ('question', 'invitation', 'uncertainty', 'words')
SCENES = ('deadline', 'guitar')


def main():
    protocol = design.read(HERE/'protocol.json')
    lock = design.read(HERE/'design-lock.json')
    receipt = design.read(RUN/'collection.json')
    assert receipt['batch']['metadata']['design_sha256'] == lock['input_jsonl_sha256']
    if receipt['batch']['status'] == 'completed':
        assert receipt['batch']['request_counts']['total'] == lock['requests']
    rows = {}
    usage = Counter()
    for case, info in protocol['cases'].items():
        for mask, seed in itertools.product(protocol['masks'], protocol['seeds']):
            rows[case+'-'+design.slot_id(mask, seed)] = {
                **{k:v for k,v in info.items() if k != 'input'},
                'mask':mask, 'seed':seed, 'status':'missing', **dict.fromkeys(METRICS)}
    returned = set()
    for filename, digest in receipt['files'].items():
        raw = (RUN/filename).read_bytes()
        assert design.sha(raw) == digest
        for line in raw.splitlines():
            record = json.loads(line)
            key = record['custom_id']
            assert key in rows and key not in returned
            returned.add(key)
            status, reply, body = outcome(record, protocol['model'])
            rows[key]['status'] = status
            if status == 'completed':
                rows[key].update({name:features(reply)[name] for name in METRICS})
            tokens = body.get('usage') or {}
            usage.update(input=tokens.get('prompt_tokens', 0), output=tokens.get('completion_tokens', 0))
    assert len(rows) == lock['requests']
    RESULTS.mkdir(exist_ok=True)
    save_csv(RESULTS/'slots.csv', list(rows.values()))
    effects(rows.values(), protocol)
    summary = {
        'statuses':dict(Counter(row['status'] for row in rows.values())),
        'provider_status':receipt['batch']['status'], 'usage':dict(usage),
        'listed_cost_usd':(usage['input']*.2+usage['output']*.8)/1e6,
        'provider_output_sha256':receipt['files'], 'requests_sha256':lock['input_jsonl_sha256']}
    (RESULTS/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


def effects(rows, protocol):
    index = {(r['scene'],r['a'],r['b'],r['intent'],r['mask'],r['seed']):r for r in rows}
    estimates = []
    rate_rows = []

    def contrast(kind, a, b, terms):
        for seed_group in ['all', *protocol['seeds']]:
            blocks = []
            for mask, seed in itertools.product(protocol['masks'], protocol['seeds']):
                if seed_group != 'all' and seed_group != seed:
                    continue
                block = [(index[(*key,mask,seed)], sign) for key, sign in terms]
                if all(row['status']=='completed' for row, _ in block):
                    blocks.append(block)
            for metric in METRICS:
                scale = 1 if metric == 'words' else 100
                delta = statistics.fmean(sum(row[metric]*sign for row,sign in block)
                                         for block in blocks)*scale if blocks else None
                estimates.append(dict(contrast=kind,a=a,b=b,seed=seed_group,measure=metric,
                                      n=len(blocks),delta=delta))

    def intent(scene, a, b):
        return [((scene,a,b,0),-1), ((scene,a,b,1),1)]

    def gap(a,b):
        return intent('guitar',a,b) + [(key,-sign) for key,sign in intent('deadline',a,b)]

    for a,b in itertools.product(range(4),range(3)):
        for scene in SCENES:
            contrast(scene+'_action_minus_listen',a,b,intent(scene,a,b))
            for final_request in range(2):
                subset = [index[scene,a,b,final_request,m,s]
                          for m,s in itertools.product(protocol['masks'],protocol['seeds'])]
                valid = [r for r in subset if r['status']=='completed']
                rate_rows.append(dict(scene=scene,a=a,b=b,intent=final_request,n=len(valid),
                                      questions=sum(r['question'] for r in valid)))
        contrast('guitar_minus_deadline',a,b,gap(a,b))
        if b:
            contrast('change_in_scene_gap_from_b0',a,b,gap(a,b)+[(k,-s) for k,s in gap(a,0)])
    save_csv(RESULTS/'contrasts.csv',estimates)
    save_csv(RESULTS/'question-rates.csv',rate_rows)


if __name__ == '__main__':
    main()
