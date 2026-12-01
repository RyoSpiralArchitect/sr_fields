"""Read each unique original and reply once per reader across all four conditions."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from crossed import (SECOND_FACTOR, CASES, CONFIG, HERE, RATES, READERS, RESULTS, RUBRIC, RUN, execute, frozen,
                     identity, judge, meter, order, packed, read, read_journal, sha, status_of, write_locked)
from summarize import csv_bytes


def receipts(label, jobs, digest, rates):
    records = read_journal(label, digest, directory=RUN)
    if set(records) != {j[0] for j in jobs}:
        raise ValueError(f'Incomplete {label} inventory')
    checksum = sha256()
    costs = Counter()
    for key, model, raw, _, _ in jobs:
        item = records[key]
        if item['model'] != model or item['request_sha256'] != sha(raw):
            raise ValueError(f'Receipt mismatch for {key}')
        body = item['body']
        checksum.update(packed([key,sha(raw),item['http'],item['error'],sha(body) if body else None])+b'\n')
        measured = meter(body, rates[model])
        if measured:
            costs[model] += measured[1]
    return records, dict(requests=len(jobs), receipts_sha256=checksum.hexdigest(),
                         estimated_usd={m:round(v,8) for m,v in costs.items()})


def script(reply):
    if re.search(r'[ぁ-ゖァ-ヺ一-龯]', reply):
        return 'Japanese script present'
    if re.search(r'[a-zA-Z]', reply):
        return 'Latin without Japanese script'
    return 'other'


def generation():
    inventory, lock = frozen()
    records, meta = receipts('generation', [job for _,job in inventory], lock['generation_sha256'], RATES)
    forms, rows, counts = {}, [], Counter()
    for r,_ in inventory:
        key, model = r['id'], r['model']
        status, reply, _ = status_of(records[key], model, CONFIG['models'][model])
        counts[status] += 1
        f = marker = ''
        if status == 'completed':
            reply = reply.strip()
            pair = (CASES[r['case']], reply)
            f = sha(packed(pair))
            if forms.setdefault(f, pair) != pair:
                raise ValueError('Input and reply identity collision')
            marker = script(reply)
        rows.append(dict(**r, generation=status, form=f, script=marker))
    return rows, forms, dict(**meta, status=dict(counts), forms=len(forms))


def packets(forms):
    by_original = defaultdict(list)
    for f in sorted(forms, key=order):
        by_original[forms[f][0]].append(f)
    jobs, maps = [], {}
    for original, group in sorted(by_original.items()):
        for start in range(0, len(group), CONFIG['chunk_size']):
            ids = {f'{i:02}':f for i,f in enumerate(group[start:start+CONFIG['chunk_size']],1)}
            replies = [dict(id=k,reply=forms[f][1]) for k,f in ids.items()]
            for reader, model in CONFIG['reader_models'].items():
                body = judge.previous.request(reader,model,original,replies,RUBRIC)
                spec = body['response_format']['json_schema']
                spec['name'] = 'weather_wish_ownership'
                spec['schema']['$defs']['reading'] = judge.previous.object_schema(
                    {role:dict(type='string',enum=list(judge.VALUES)) for role in judge.ROLES})
                raw = packed(body)
                upper, limit = len(raw)+64, body['max_completion_tokens']
                rates = READERS[reader]
                cap = (upper*max(rates['cache_write'],rates['input'])+limit*rates['output'])/1e6
                key = reader+'-'+sha(packed(ids))[:32]
                jobs.append((key,reader,raw,upper+limit,cap))
                maps[key] = ids
    jobs.sort(key=lambda job:order(job[0]))
    assert len(maps) == len(jobs)
    return jobs, maps


def materialize(rows, forms, meta, jobs, maps, digest):
    records, reader = receipts('reader',jobs,digest,READERS)
    labels = defaultdict(dict)
    status = defaultdict(Counter)
    for key, r, _, _, _ in jobs:
        rec = records[key]
        if rec['http'] != 200 or rec['error']:
            status[r][rec['error'] or f"http_{rec['http']}"] += 1
            continue
        try:
            parsed = judge.decode('owner',rec['body'],maps[key],r)
        except (ValueError, KeyError, TypeError, AttributeError):
            status[r]['invalid'] += 1
            continue
        status[r]['completed'] += 1
        for i, f in maps[key].items():
            if f in labels[r]:
                raise ValueError('Duplicate reading')
            labels[r][f] = parsed[i]
    for row in rows:
        for r in CONFIG['reader_models']:
            vote = labels[r].get(row['form'], {})
            row.update({r+'_'+k:vote.get(k,'') for k in judge.ROLES})
    RESULTS.mkdir(exist_ok=True)
    slot_bytes = csv_bytes(rows)
    (RESULTS/'slots.csv').write_bytes(slot_bytes)
    examples = []
    for case in CASES:
        for field in ('ja','en'):
            for model in CONFIG['models']:
                panel = [row for row in rows if (row['case'],row[SECOND_FACTOR],row['model'])==(case,field,model) and row['form']]
                if not panel:
                    continue
                counts = Counter(row['form'] for row in panel)
                f = min(counts, key=lambda x:(-counts[x],x))
                examples.append(dict(case=case,**{SECOND_FACTOR:field},model=model,n=counts[f],recovered=len(panel),form=f,
                                     reply=forms[f][1],**{r:labels[r].get(f,{}).get('responder_wish','') for r in CONFIG['reader_models']}))
    (RESULTS/'examples.csv').write_bytes(csv_bytes(examples))
    write_locked(RESULTS/'coverage.json',dict(generation=meta,reader=dict(**reader,status=status),slots_sha256=sha(slot_bytes),
                                             reader_jobs_sha256=digest, rubric_sha256=sha(RUBRIC.encode())))
    print('Recorded',len(rows),'generation slots and',len(forms),'forms.',flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('read','recover'))
    args = p.parse_args()
    rows, forms, meta = generation()
    jobs, maps = packets(forms)
    digest = identity(jobs)
    lock = dict(requests=len(jobs), forms=len(forms), inventory=digest,
                generation=meta['receipts_sha256'], rubric_sha256=sha(RUBRIC.encode()))
    if args.action == 'read':
        write_locked(RUN/'reader-lock.json',lock)
        print(lock,flush=True)
        execute('reader',jobs,digest,read(HERE/'design-lock.json')['budget_usd']['reader'],READERS,40)
    elif read(RUN/'reader-lock.json') != lock:
        raise ValueError('Reader inventory changed')
    materialize(rows,forms,meta,jobs,maps,digest)


if __name__ == '__main__':
    main()
