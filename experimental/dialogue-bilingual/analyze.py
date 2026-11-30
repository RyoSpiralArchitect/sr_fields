"""Reconcile the exact request matrix, then measure complete bilingual contrasts."""
import argparse
from collections import Counter
import csv
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1]/'.runs'/HERE.name
RESULTS = HERE/'results'
sys.path.insert(0,str(HERE))
from measures import NAMES, measures
sys.path.insert(0,str(HERE.parent/'english-powerset'))
import design
from analyze import outcome, save_csv


LANGUAGES = ('en','ja')
FAMILIES = ('talk','help')
CONDITIONS = tuple(product(LANGUAGES,LANGUAGES,FAMILIES))


def reconcile(run=RUN, *, replay_lock=None, provider_details=False):
    lock = design.read(HERE/'design-lock.json')
    protocol = design.read(HERE/'protocol.json')
    for key,name in [('protocol_sha256','protocol.json'),('plan_sha256','plan.md'),('features_sha256','measures.py')]:
        assert design.sha((HERE/name).read_bytes())==lock[key]
    if replay_lock is not None:
        assert replay_lock['baseline_lock_sha256']==design.sha((HERE/'design-lock.json').read_bytes())
        protocol.update(replay_lock['changes'])
        lock = replay_lock
    expected, groups, runs = {}, {}, {}
    sampled = set(protocol['reading_blocks'])
    for basename,manifest in lock['shards'].items():
        path = run/basename
        data = (path/'requests.jsonl').read_bytes()
        assert design.sha(data)==manifest['input_sha256']
        records = list(map(json.loads,data.splitlines()))
        assert len(records)==manifest['requests']
        for i in range(0,len(records),8):
            condition_keys = set()
            for r in records[i:i+8]:
                key = r['custom_id']
                block,user,field,family = key.rsplit('-',3)
                prefix,mask_hex,seed_text = block.rsplit('-',2)
                condition = user[1:],field[1:],family
                assert condition in CONDITIONS and condition not in condition_keys
                condition_keys.add(condition)
                case = protocol['cases'][f'{prefix}-{user}-{family}']
                mask,seed = int(mask_hex[1:],16),int(seed_text[1:])
                assert mask in protocol['masks'] and seed in protocol['seeds']
                assert key not in expected
                body = r['body']
                assert all(body[k]==protocol[k] for k in ('model','temperature','top_p','max_completion_tokens'))
                if replay_lock is not None:
                    assert all(body[k]==v for k,v in replay_lock['changes'].items())
                assert body['seed']==seed and body['messages'][1]['content']==case['input']
                assert design.sha(body['messages'][0]['content'].encode())==protocol['field_prompt_sha256'][f'{field[1:]}-{mask:03x}']
                expected[key] = dict(shard=basename,block=block,scene=case['scene'],opening=case['opening'],
                                     wording=case['wording'],mask=mask,seed=seed,user_lang=user[1:],field_lang=field[1:],
                                     family=family,in_reading=int(block in sampled),status='missing',reply='')
                groups.setdefault(block,{}).update({condition:expected[key]})
            assert condition_keys==set(CONDITIONS)
        receipt = design.read(path/'collection.json')
        job = receipt['batch']
        assert job['metadata']['design_sha256']==manifest['input_sha256']
        if job['status']=='completed':
            assert job['request_counts']['total']==manifest['requests']
        seen, usage = set(), Counter()
        returned_models, fingerprints = Counter(), Counter()
        for filename,digest in receipt['files'].items():
            assert filename in ('output.jsonl','errors.jsonl')
            raw = (path/filename).read_bytes()
            assert design.sha(raw)==digest
            for record in map(json.loads,raw.splitlines()):
                key = record['custom_id']
                assert key in expected and key not in seen and expected[key]['shard']==basename
                seen.add(key)
                state,reply,body = outcome(record,protocol['model'])
                expected[key].update(status=state,reply=reply)
                tokens = body.get('usage') or {}
                usage.update(input=tokens.get('prompt_tokens',0),output=tokens.get('completion_tokens',0),
                             cached_input=(tokens.get('prompt_tokens_details') or {}).get('cached_tokens',0))
                if provider_details and body:
                    returned_models.update([body.get('model') or 'not_returned'])
                    fingerprints.update([body.get('system_fingerprint') or 'not_returned'])
                    usage.update(cache_write=(tokens.get('prompt_tokens_details') or {}).get('cache_write_tokens',0),
                                 reasoning=(tokens.get('completion_tokens_details') or {}).get('reasoning_tokens',0),
                                 metered_replies=int(bool(tokens)))
        statuses = Counter(r['status'] for r in expected.values() if r['shard']==basename)
        runs[basename] = dict(provider_status=job['status'],provider_counts=job['request_counts'],
                              output_sha256=receipt['files'],usage=dict(usage),statuses=dict(statuses))
        if provider_details:
            runs[basename].update(returned_models=dict(returned_models), fingerprints=dict(fingerprints))
    assert len(expected)==lock['requests'] and len(groups)==3072
    assert all(set(conditions)==set(CONDITIONS) and len({r['shard'] for r in conditions.values()})==1
               for conditions in groups.values())
    assert sum(r['in_reading'] for r in expected.values())==256
    for r in expected.values():
        r.update(measures(r['reply']) if r['status']=='completed' else dict.fromkeys(NAMES))
    return list(expected.values()), list(groups.values()), runs, protocol


def reading_packet(rows):
    distinct = {(r['scene'],r['reply']) for r in rows if r['in_reading'] and r['status']=='completed'}
    ordered = sorted(distinct,key=lambda v:design.sha(design.packed(['bilingual-reading-v1',*v])))
    return [dict(id=f'{i:03}',scene=scene,reply=reply) for i,(scene,reply) in enumerate(ordered,1)]


def blind():
    rows, _, _, _ = reconcile()
    packet = reading_packet(rows)
    path = RUN/'blind-reading.tsv'
    with path.open('x',newline='') as handle:
        path.chmod(0o600)
        writer = csv.DictWriter(handle,fieldnames=['id','scene','reply'],delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(packet)
    print(f'{len(packet)} distinct eligible scene/reply forms in the fixed 256-slot reading.')


def labels(rows):
    packet = reading_packet(rows)
    with (RUN/'blind-reading.tsv').open(newline='') as handle:
        if list(csv.DictReader(handle,delimiter='\t'))!=packet:
            raise ValueError('The reading packet differs from the exact eligible scene and reply forms')
    path = RUN/'blind-labels.tsv'
    with path.open(newline='') as handle:
        entries = list(csv.DictReader(handle,delimiter='\t'))
    by_id = {r['id']:r for r in entries}
    assert len(entries)==len(by_id)==len(packet) and set(by_id)=={r['id'] for r in packet}
    binary = {'0':0,'1':1,'?':None}
    observed = {'en','ja','mixed','other','unclear'}
    receipt = dict(packet_sha256=design.sha(design.packed(packet)),
                   labels_sha256=design.sha(path.read_bytes()),distinct_forms=len(packet),
                   reader='one model reader; only scene and reply visible')
    index = {}
    for r in packet:
        label = by_id[r['id']]
        assert label['language'] in observed
        index[r['scene'],r['reply']] = (binary[label['action']],binary[label['information']],label['language'])
    lock = RUN/'reading-lock.json'
    if lock.exists():
        assert design.read(lock)==receipt
    else:
        design.write_once(lock,receipt)
    for r in rows:
        a,i,lang = index[r['scene'],r['reply']] if r['in_reading'] and r['status']=='completed' else (None,None,'')
        r.update(action=a,information=i,observed_language=lang)
    return receipt


def scopes(protocol):
    yield {'group':'all','scene':'all','level':'all'}
    for scene in protocol['scenes']:
        yield {'group':'scene','scene':scene,'level':'all'}
        for wording in (0,1):
            yield {'group':'wording','scene':scene,'level':wording}
    for seed in protocol['seeds']:
        yield {'group':'seed','scene':'all','level':seed}


def all_effects(groups,protocol):
    effects, changes = [], []
    for label in scopes(protocol):
        subset = []
        for g in groups:
            r = next(iter(g.values()))
            if ((label['scene']=='all' or label['scene']==r['scene'])
                    and (label['group']!='wording' or label['level']==r['wording'])
                    and (label['group']!='seed' or label['level']==r['seed'])):
                subset.append(g)
        for user,field in product(LANGUAGES,repeat=2):
            for metric in NAMES:
                pairs = [(g[user,field,'talk'][metric],g[user,field,'help'][metric]) for g in subset]
                complete = [(a,b) for a,b in pairs if a is not None and b is not None]
                talk,help_ = (sum(v) for v in zip(*complete)) if complete else (0,0)
                n = len(complete)
                effects.append(dict(**label,user_lang=user,field_lang=field,measure=metric,n=n,
                                    planned=len(pairs),talk_hits=talk,help_hits=help_,
                                    delta_pp=(help_-talk)*100/n if n else None))
        if label['group']=='wording':
            continue
        for varied,fixed in product(('user','field'),LANGUAGES):
            cells = [('en',fixed),('ja',fixed)] if varied=='user' else [(fixed,'en'),(fixed,'ja')]
            diffs = []
            for g in subset:
                values = [g[u,f,b]['question'] for (u,f),b in product(cells,FAMILIES)]
                if None not in values:
                    t_en,h_en,t_ja,h_ja = values
                    diffs.append((h_en-t_en,h_ja-t_ja))
            n = len(diffs)
            changes.append(dict(**label,varied=varied,fixed_lang=fixed,n=n,planned=len(subset),
                                en_delta_pp=100*sum(a for a,_ in diffs)/n if n else None,
                                ja_delta_pp=100*sum(b for _,b in diffs)/n if n else None,
                                difference_pp=100*sum(b-a for a,b in diffs)/n if n else None))
    return effects, changes


def reading_summary(rows):
    result = []
    for user,field,family in CONDITIONS:
        group = [r for r in rows if r['in_reading'] and (r['user_lang'],r['field_lang'],r['family'])==(user,field,family)]
        scored = [r for r in group if r['status']=='completed']
        langs = Counter(r['observed_language'] for r in scored)
        result.append(dict(user_lang=user,field_lang=field,family=family,planned=len(group),eligible=len(scored),
                 action_yes=sum(r['action']==1 for r in scored),action_unclear=sum(r['action'] is None for r in scored),
                 information_yes=sum(r['information']==1 for r in scored),
                 information_unclear=sum(r['information'] is None for r in scored),
                 language_en=langs['en'],language_ja=langs['ja'],language_mixed=langs['mixed'],
                 language_other=langs['other'],language_unclear=langs['unclear'],language_matches=langs[user]))
    return result


def reveal():
    rows,groups,runs,protocol = reconcile()
    reading = labels(rows)
    effects,changes = all_effects(groups,protocol)
    RESULTS.mkdir(exist_ok=True)
    save_csv(RESULTS/'slots.csv',[{k:v for k,v in r.items() if k!='reply'} for r in rows])
    save_csv(RESULTS/'effects.csv',effects)
    save_csv(RESULTS/'language-interactions.csv',changes)
    save_csv(RESULTS/'reading.csv',reading_summary(rows))
    statuses = Counter(r['status'] for r in rows)
    usage = Counter()
    for value in runs.values():
        usage.update(value['usage'])
    coverage = dict(statuses=dict(statuses),usage=dict(usage),shards=runs,reading=reading,
                    estimated_cost_before_cache_usd=(.20*usage['input']+.80*usage['output'])/1e6)
    (RESULTS/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
    print(json.dumps(coverage))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['blind','reveal'])
    args = parser.parse_args()
    if args.action=='blind':
        blind()
    else:
        reveal()
