"""Recount the one-seed results from the locally saved request and response receipts."""
from collections import Counter
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1]/'.runs'/HERE.name/'direct-check'
sys.path.insert(0,str(HERE.parent/'english-powerset'))
import design
from analyze import outcome


def main():
    attempt = design.read(RUN/'attempt.json')
    protocol = design.read(HERE/'protocol.json')
    requests = attempt['requests']
    seed = attempt['seed']
    assert len(requests)==384 and seed not in protocol['seeds']
    receipts = []
    counts = Counter()
    outcome_by_id = {}
    for request in requests:
        key = request['custom_id']
        case, mask_seed = key.rsplit('-m', 1)
        mask, suffix = mask_seed.split('-s')
        record = design.read(RUN/(key+'.json'))
        assert request['body']['seed']==int(suffix)==seed and record['custom_id']==key
        assert request['body']['messages'][1]['content']==protocol['cases'][case]['input']
        assert request['body']['model']==protocol['model']
        assert key not in outcome_by_id
        state, text, _ = outcome(record,protocol['model'])
        outcome_by_id[key] = '?' in text if state=='completed' else None
        counts[state] += 1
        receipts.append(record)
    results = HERE/'results/direct-check'
    saved = design.read(results/'coverage.json')
    assert saved['statuses']==dict(counts)
    assert hashlib.sha256(design.packed(receipts)).hexdigest()==saved['output_receipts_sha256']

    with (results/'scene-effects.csv').open(newline='') as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows)==8 and {r['scene'] for r in rows}==set(protocol['new_scenes']+protocol['reference_scenes'])
    for r in rows:
        joint = Counter()
        for a,p,mask in itertools.product(range(2),range(3),protocol['masks']):
            group = f"{r['scene']}-a{a}-p{p}"
            values = tuple(outcome_by_id[f'{group}-{family}-m{mask:03x}-s{seed}'] for family in ('talk','help'))
            if None not in values:
                joint[values]+=1
        n = sum(joint.values())
        talk = joint[True,False]+joint[True,True]
        help_ = joint[False,True]+joint[True,True]
        assert (n,talk,help_)==tuple(int(r[k]) for k in ('n','talk_hits','help_hits'))
        if n:
            assert math.isclose(float(r['delta_pp']),100*(help_-talk)/n,abs_tol=1e-10)
        else:
            assert not r['delta_pp']
    check_floor_reading(results,receipts)
    print(f'Verified {len(receipts)} direct receipts, eight scene comparisons and the two floor-scene readings.')


def check_floor_reading(results, receipts):
    receipt_path = results/'floor-reading.json'
    if not receipt_path.exists():
        return
    saved = design.read(receipt_path)
    packet_path = RUN/'floor-reading.tsv'
    labels_path = RUN/'floor-labels.tsv'
    assert design.sha(packet_path.read_bytes())==saved['packet_sha256']
    assert design.sha(labels_path.read_bytes())==saved['labels_sha256']
    with packet_path.open(newline='') as handle:
        packet = {key:(scene,reply) for key,scene,reply in csv.reader(handle,delimiter='\t')}
    with labels_path.open(newline='') as handle:
        labels = {r['id']:int(r['information']) for r in csv.DictReader(handle,delimiter='\t')}
    assert packet.keys()==labels.keys() and len(packet)==saved['distinct_forms']
    by_form = {form:labels[key] for key,form in packet.items()}
    scene_counts = saved['information_by_scene']
    counts = Counter()
    for record in receipts:
        key = record['custom_id']
        scene = key.rsplit('-a',1)[0]
        if scene not in scene_counts:
            continue
        family = key.rsplit('-m',1)[0].rsplit('-',1)[1]
        reply = record['response']['body']['choices'][0]['message']['content']
        counts[scene,family,by_form[scene,reply]] += 1
    for scene,families in scene_counts.items():
        for family,row in families.items():
            assert row['asks']==counts[scene,family,1]
            assert row['total']==counts[scene,family,0]+counts[scene,family,1]


if __name__=='__main__':
    main()
