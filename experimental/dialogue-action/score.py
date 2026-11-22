"""Build a reply-only reading packet, then join locked labels to matched conditions."""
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

TAGS = {
    'guitar': {'timed-practice','play','schedule','setup','resource','other'},
    'deadline': {'inventory','prioritize','split','time-block','start-work','other'},
}


def slots():
    protocol = design.read(HERE/'protocol.json')
    lock = design.read(HERE/'design-lock.json')
    receipt = design.read(RUN/'collection.json')
    assert lock['protocol_sha256'] == design.sha((HERE/'protocol.json').read_bytes())
    assert lock['plan_sha256'] == design.sha((HERE/'plan.md').read_bytes())
    assert receipt['batch']['metadata']['design_sha256'] == lock['input_jsonl_sha256']
    expected = {}
    for case, entry in protocol['cases'].items():
        for mask, seed in itertools.product(protocol['masks'], protocol['seeds']):
            key = case+'-'+design.slot_id(mask, seed)
            expected[key] = {**{k:v for k,v in entry.items() if k != 'input'},
                             'mask':mask, 'seed':seed, 'status':'missing', 'reply':''}
    assert len(expected)==lock['requests']
    if receipt['batch']['status']=='completed':
        assert receipt['batch']['request_counts']['total']==len(expected)
    seen = set()
    usage = Counter()
    for name, digest in receipt['files'].items():
        assert name in ('output.jsonl','errors.jsonl')
        data = (RUN/name).read_bytes()
        assert design.sha(data)==digest
        for line in data.splitlines():
            record = json.loads(line)
            key = record['custom_id']
            assert key in expected and key not in seen
            seen.add(key)
            status, reply, body = outcome(record, protocol['model'])
            expected[key].update(status=status, reply=reply)
            counts = body.get('usage') or {}
            usage.update(input=counts.get('prompt_tokens',0), output=counts.get('completion_tokens',0))
    return expected, receipt, usage


def packet(expected):
    distinct = {(r['scene'], r['reply']) for r in expected.values() if r['status']=='completed'}
    ordered = sorted(distinct, key=lambda v:design.sha(design.packed(['reply-reading-v1',*v])))
    return [{'id':f'{i:03}', 'scene':scene, 'reply':reply}
            for i,(scene,reply) in enumerate(ordered,1)]


def blind():
    expected, _, _ = slots()
    reading = packet(expected)
    path = RUN/'blind-reading.tsv'
    with path.open('x', newline='') as handle:
        path.chmod(0o600)
        writer = csv.DictWriter(handle, fieldnames=['id','scene','reply'], delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(reading)
    print(f'{len(reading)} distinct eligible (scene, reply) entries in the private reading packet.')


def aggregate(rows):
    groups = {}
    for r in rows:
        key = tuple(r[k] for k in ['scene','opening','pair','mask','seed'])
        groups.setdefault(key,{})[r['family']] = r
    paired = []
    for key, group in sorted(groups.items()):
        assert set(group)=={'talk','help'}
        talk, help_ = group['talk'], group['help']
        if talk['status']==help_['status']=='completed':
            paired.append((key,talk,help_))
    estimates, contrasts, tag_rates = [], [], []
    for scene in ('all','guitar','deadline'):
        for pair in ('all',0,1,2):
            subset = [(a,b) for key,a,b in paired
                      if (scene=='all' or key[0]==scene) and (pair=='all' or key[2]==pair)]
            tag_pairs = [(a,b) for a,b in subset if a['action']==b['action']==1
                         and a['information'] is not None and b['information'] is not None]
            same = [(a,b) for a,b in tag_pairs if a['tags']==b['tags']]
            lost = sum(a['question']==1 and b['question']==0 for a,b in same)
            gained = sum(a['question']==0 and b['question']==1 for a,b in same)
            contrasts.append(dict(scene=scene, word_pair=pair, matched=len(subset),
                                  both_concrete_and_clear=len(tag_pairs), same_tags=len(same),
                                  same_tags_question_lost=lost, same_tags_question_gained=gained))
            for metric in ('question','action','information'):
                clean = [(a[metric],b[metric]) for a,b in subset if a[metric] is not None and b[metric] is not None]
                delta = 100*statistics.fmean(b-a for a,b in clean) if clean else None
                low = [((b[metric] if b[metric] is not None else 0)-(a[metric] if a[metric] is not None else 1)) for a,b in subset]
                high = [((b[metric] if b[metric] is not None else 1)-(a[metric] if a[metric] is not None else 0)) for a,b in subset]
                estimates.append(dict(scene=scene,word_pair=pair,metric=metric,matched=len(clean),
                                      unclear=len(subset)-len(clean),talk_hits=sum(a for a,_ in clean),
                                      help_hits=sum(b for _,b in clean),delta_pp=delta,
                                      lower_pp=100*statistics.fmean(low) if low else None,
                                      upper_pp=100*statistics.fmean(high) if high else None))
    for scene, tags in TAGS.items():
        for tag in sorted(tags):
            subset = [(a,b) for key,a,b in paired if key[0]==scene and a['tags']!='?' and b['tags']!='?']
            tag_rates.append(dict(scene=scene,tag=tag,n=len(subset),
                                  talk_hits=sum(tag in a['tags'].split('+') for a,_ in subset),
                                  help_hits=sum(tag in b['tags'].split('+') for _,b in subset)))
    return estimates, contrasts, tag_rates


def reveal():
    expected, receipt, usage = slots()
    reading = packet(expected)
    path = RUN/'blind-labels.tsv'
    raw = path.read_bytes()
    with path.open(newline='') as handle:
        labels = list(csv.DictReader(handle, delimiter='\t'))
    by_id = {r['id']:r for r in labels}
    assert len(by_id)==len(labels)==len(reading) and set(by_id)=={r['id'] for r in reading}
    labels_by_form = {}
    for row in reading:
        label = by_id[row['id']]
        tags = label['tags']
        if tags not in ('-','?'):
            values = tags.split('+')
            assert len(values)==len(set(values)) and set(values)<=TAGS[row['scene']], row['id']
            tags = '+'.join(sorted(values))
        info = {'0':0,'1':1,'?':None}[label['information']]
        labels_by_form[row['scene'],row['reply']] = dict(tags=tags, action=None if tags=='?' else int(tags!='-'),
                                                       information=info, question=int('?' in row['reply']))
    digest = dict(labels_sha256=design.sha(raw),
                  ordered_packet_sha256=design.sha(design.packed(reading)), unit_count=len(reading),
                  reader='one model reader; response text and scene visible; conditions withheld')
    lock_path = RUN/'reading-lock.json'
    if lock_path.exists():
        assert design.read(lock_path)==digest
    else:
        design.write_once(lock_path,digest)
    rows = []
    for r in expected.values():
        entry = {k:v for k,v in r.items() if k!='reply'}
        entry.update(labels_by_form[r['scene'],r['reply']] if r['status']=='completed'
                     else dict.fromkeys(('tags','action','information','question')))
        rows.append(entry)
    estimates, matches, tag_rates = aggregate(rows)
    RESULTS.mkdir(exist_ok=True)
    save_csv(RESULTS/'slots.csv',rows)
    save_csv(RESULTS/'matched-effects.csv',estimates)
    save_csv(RESULTS/'action-agreement.csv',matches)
    save_csv(RESULTS/'action-families.csv',tag_rates)
    summary = {'statuses':dict(Counter(r['status'] for r in rows)),
               'provider_status':receipt['batch']['status'],'provider_output_sha256':receipt['files'],
               'usage':dict(usage),'cost_at_historical_listed_prices_usd':(usage['input']*.20+usage['output']*.80)/1e6,
               'reading':digest}
    (RESULTS/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['blind','reveal'])
    {'blind':blind,'reveal':reveal}[parser.parse_args().action]()
