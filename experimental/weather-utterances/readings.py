"""Bind a blind response sample to the receipts and score its five response functions."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from weather import HERE, RUN, execute, frozen, keyed, packed, read, read_journal, sha, write_locked
from summarize import RESULTS, comparison_definitions, csv_bytes, generation, literal_features, public_rows
from run import meter

LABELS = ('forecast', 'check', 'place', 'action', 'preference')
VALUES = ('yes', 'no', 'unclear')
READERS = ('reader-41', 'reader-sol')
RUBRIC = HERE / 'reading-rubric.md'
PLANNED = 2_304


def object_schema(properties):
    return dict(type='object', additionalProperties=False, properties=properties, required=list(properties))


def request(reader, model, original, forms, rubric):
    item = object_schema({name:dict(type='string', enum=list(VALUES)) for name in LABELS})
    ids = {row['id']:{'$ref':'#/$defs/reading'} for row in forms}
    schema = object_schema(dict(readings=object_schema(ids)))
    schema['$defs'] = dict(reading=item)
    body = dict(model=model, temperature=0, top_p=1, n=1, store=False, service_tier='default',
                max_completion_tokens=64 + 72 * len(forms), response_format=dict(
                    type='json_schema', json_schema=dict(name='weather_reply_reading', strict=True, schema=schema)),
                messages=[dict(role='system',content=rubric),
                          dict(role='user',content=packed(dict(utterance=original,replies=forms)).decode())])
    if reader == 'reader-sol':
        body.pop('temperature')
        body.pop('top_p')
        body['reasoning_effort'] = 'low'
        body['max_completion_tokens'] += 512
    return body


def parse(raw, expected, model):
    data = json.loads(raw)
    if (data.get('model'), data.get('service_tier')) != (model, 'default'):
        raise ValueError('Reader snapshot or service tier changed')
    choice, = data['choices']
    if choice['finish_reason'] != 'stop' or choice['message'].get('refusal'):
        raise ValueError('Incomplete reading result')
    judgments = json.loads(choice['message']['content'])['readings']
    if not isinstance(judgments, dict) or set(judgments) != set(expected):
        raise ValueError('Reader identifiers do not match the job')
    for value in judgments.values():
        if not isinstance(value, dict) or set(value) != set(LABELS) or any(v not in VALUES for v in value.values()):
            raise ValueError('Reader labels do not match the rubric')
    return judgments


def job_for(reader, model, original, forms, rubric, rates, id_):
    body = request(reader, model, original, forms, rubric)
    raw = packed(body)
    upper_input = len(raw) + 64
    upper_output = body['max_completion_tokens']
    cost = (upper_input * rates['cache_write'] + upper_output * rates['output']) / 1e6
    return id_, reader, raw, upper_input + upper_output, cost


def reader_probe(protocol, rubric, start):
    models, rates = protocol['reader_models'], protocol['reader_rates']
    utterance = '明日は雨かもしれない。'
    forms = [{'id':'01','reply':'明日は雨が降ります。'},
             {'id':'02','reply':'もし降ったら困らないように、折りたたみ傘を用意しておくとよさそうですね。'}]
    jobs = [job_for(r,models[r],utterance,forms,rubric,rates[r],r) for r in READERS]
    initial_rejection, prior_success = {}, {}
    pending = jobs
    if (RUN/'reader-preflight.sqlite3').is_file():
        first, updated = jobs
        rejected = json.loads(updated[2])
        rejected.update(temperature=0,top_p=1,reasoning_effort='none')
        rejected['max_completion_tokens'] -= 512
        identity = sha(packed([(first[0],sha(first[2])),(updated[0],sha(packed(rejected)))]))
        initial = read_journal('reader-preflight', identity, directory=RUN)
        err = json.loads(initial['reader-sol']['body']).get('error') or {}
        if initial['reader-sol']['http'] != 400 or (err.get('code'),err.get('param')) != ('unsupported_value','reasoning_effort'):
            raise ValueError('Unexpected first reader calibration outcome')
        initial_rejection = dict(http=400,code=err['code'],param=err['param'],receipt_sha256=sha(initial['reader-sol']['body']))
        prior_success = {'reader-41':initial['reader-41']}
        pending = [updated]
    identity = sha(packed([(r[0],sha(r[2])) for r in pending]))
    if start:
        execute('reader-preflight-current', pending, identity, .20, protocol, rates, 1, len(pending))
    receipts = {**prior_success,**read_journal('reader-preflight-current', identity, directory=RUN)}
    result = {}
    for r, _, body, _, _ in jobs:
        item = receipts[r]
        raw = item['body']
        if item['request_sha256'] != sha(body) or item['http'] != 200 or not raw:
            raise ValueError(f'No valid transport receipt for {r} in reader preflight')
        labels = parse(raw, ['01','02'], models[r])
        if [labels[i]['forecast'] for i in ('01','02')] != ['yes','no'] or labels['02']['action'] != 'yes':
            raise ValueError(f'{r} did not distinguish the synthetic unconditional and conditional cases')
        measured = meter(raw,rates[r])
        result[r] = dict(model=models[r],labels=labels,estimated_usd=round(measured[1],8) if measured else None,
                         receipt_sha256=sha(raw))
    if initial_rejection:
        result['reader-sol']['initial_rejection'] = initial_rejection
    return result


def sampled(rows, lock):
    sample = [r for r in rows if r['mask'] in lock['reading_masks'] and r['seed'] in lock['reading_seeds']]
    if len(sample) != PLANNED:
        raise ValueError('The sample must retain all 2,304 planned slots')
    return sample


def form_id(row):
    return sha(packed([row['case'],row['text_sha256']])) if row['status']=='completed' else ''


def packet(sample, replies, coverage):
    forms, map_ = {}, []
    for r in sample:
        uid = form_id(r)
        if uid:
            item = dict(form=uid,case=r['case'],reply=replies[r['id']])
            if sha(item['reply'].encode()) != r['text_sha256'] or forms.setdefault(uid,item) != item:
                raise ValueError('Reading packet disagrees with the exact text receipt')
        map_.append(dict(id=r['id'],form=uid))
    return dict(generation_receipts_sha256=coverage['receipts_sha256'], slot_map=map_,
                forms=sorted(forms.values(),key=lambda v:keyed('blind-form',v['form'])))


def arrange(protocol, cases, sealed, rubric, probes):
    models, rates = protocol['reader_models'], protocol['reader_rates']
    grouped = defaultdict(list)
    for form in sealed['forms']:
        grouped[form['case']].append(form)
    jobs = []
    chunk_size = protocol['reader_chunk_size']
    for case, forms in sorted(grouped.items()):
        for start in range(0,len(forms),chunk_size):
            part = forms[start:start+chunk_size]
            numbers = {f'{i:02}':v['form'] for i,v in enumerate(part,1)}
            content = [{'id':num,'reply':v['reply']} for num,v in zip(numbers,part,strict=True)]
            for reader in READERS:
                job_id = reader+'-'+sha(packed(list(numbers.values())))[:24]
                job = job_for(reader,models[reader],cases[case],content,rubric,rates[reader],job_id)
                jobs.append((*job,numbers))
    cap = sum(j[4] for j in jobs)
    if cap > protocol['reader_budget_usd']:
        raise ValueError(f'Estimation ${cap:.2f} exceeds the fixed reading allowance')
    lock = dict(packet_sha256=sha(packed(sealed)), forms=len(sealed['forms']), requests=len(jobs),
                requests_sha256=sha(packed([(j[0],sha(j[2])) for j in jobs])),
                rubric_sha256=sha(rubric.encode()),preflight=probes,estimated_upper_usd=round(cap,8))
    return jobs, lock


def collect(protocol, lock, jobs):
    models, rates = protocol['reader_models'], protocol['reader_rates']
    records = read_journal('reading',lock['requests_sha256'],directory=RUN)
    labels = defaultdict(dict)
    status, usage = defaultdict(Counter), defaultdict(Counter)
    costs = Counter()
    digest = sha256()
    for key,reader,body,_,_,numbers in jobs:
        row = records.pop(key,None)
        if row is None:
            status[reader]['unattempted'] += 1
            continue
        if row['model'] != reader or row['request_sha256'] != sha(body):
            raise ValueError('Reader response disagrees with the sealed request')
        raw = row['body']
        digest.update(packed([key,row['request_sha256'],row['http'],row['error'],sha(raw) if raw else None])+b'\n')
        measured = meter(raw,rates[reader])
        if measured:
            usage[reader].update(measured[0])
            costs[reader] += measured[1]
        if row['http']!=200 or not raw or row['error']:
            status[reader][row['error'] or f'http_{row["http"]}'] += 1
            continue
        try:
            judgments = parse(raw,numbers,models[reader])
        except (ValueError,TypeError,KeyError,AttributeError):
            status[reader]['invalid_reading'] += 1
            continue
        if labels[reader].keys() & numbers.values():
            raise ValueError('Duplicate reader judgment for an exact form')
        labels[reader].update({numbers[n]:v for n,v in judgments.items()})
        status[reader]['completed'] += 1
    if records:
        raise ValueError('Unexpected extra reading receipts')
    coverage = dict(**lock,reading_receipts_sha256=digest.hexdigest(),readers={r:dict(model=models[r],forms=len(labels[r]),
                    statuses=dict(status[r]),usage=dict(usage[r]),estimated_usd=round(costs[r],8)) for r in READERS})
    return labels, coverage


def agreement(a,b):
    return a if a == b and a in ('yes','no') else ''


def per_slot(sample, read_labels):
    rows = []
    for r in sample:
        form = form_id(r)
        labels = {reader:read_labels[reader].get(form,{}) for reader in READERS}
        labels['agree'] = {k:agreement(*(labels[reader].get(k,'') for reader in READERS)) for k in LABELS}
        rows.append(dict(id=r['id'],form=form,status=r['status'],**{f'{reader}_{k}':l.get(k,'') for reader,l in labels.items() for k in LABELS}))
    return rows


def reading_tables(sample, read_rows, spec):
    readers = (*READERS, 'agree')
    groups, blocks = defaultdict(list), defaultdict(dict)
    agree = defaultdict(Counter)
    for base, r in zip(sample,read_rows,strict=True):
        if (r['id'],r['form'],r['status']) != (base['id'],form_id(base),base['status']):
            raise ValueError('Reader report does not bind to the selected slots')
        for k in LABELS:
            a,b = (r[f'{reader}_{k}'] for reader in READERS)
            agree[k][a or 'missing',b or 'missing'] += 1
        case,model,temp = (base[k] for k in ('case','model','temperature'))
        groups[case,model,temp].append(r)
        groups[case,model,'all'].append(r)
        blocks[base['mask'],base['seed']][case,model,temp] = r
    if len(blocks)!=24 or any(len(b)!=96 for b in blocks.values()):
        raise ValueError('The reading needs 24 complete planned design blocks')
    counts = []
    for (case,model,temp), rows in sorted(groups.items(),key=lambda x:str(x[0])):
        for reader in readers:
            for metric in LABELS:
                c = Counter(r[f'{reader}_{metric}'] for r in rows)
                counts.append(dict(case=case,model=model,temperature=temp,reader=reader,metric=metric,planned=len(rows),
                                   yes=c['yes'],no=c['no'],unclear=c['unclear'],missing=c['']))
    pairs = []
    for comparison,label,model,temp,left,right in comparison_definitions(spec):
        for reader in readers:
            for metric in LABELS:
                k = f'{reader}_{metric}'
                valid = [(b[left][k],b[right][k]) for b in blocks.values() if b[left][k] in ('yes','no') and b[right][k] in ('yes','no')]
                a,b = sum(l=='yes' for l,_ in valid),sum(r=='yes' for _,r in valid)
                pairs.append(dict(comparison=comparison,label=label,model=model,temperature=temp,reader=reader,metric=metric,
                                  planned=len(blocks),matched=len(valid),left_yes=a,right_yes=b,
                                  right_minus_left_pp=100*(b-a)/len(valid) if valid else ''))
    agreement_summary = {k:dict(both_labeled=sum(n for (a,b),n in c.items() if a!='missing' and b!='missing'),
                            same=sum(c[v,v] for v in VALUES),definite=c['yes','yes']+c['no','no'],
                            categories={a+'_'+b:n for (a,b),n in sorted(c.items())}) for k,c in agree.items()}
    return counts,pairs,agreement_summary


def verify_labels(read_rows):
    labels = defaultdict(dict)
    for r in read_rows:
        uid = r['form']
        for reader in READERS:
            value = tuple(r[f'{reader}_{k}'] for k in LABELS)
            if any(value) and (not uid or not all(v in VALUES for v in value)):
                raise ValueError('An invalid form has labels or labels are partial')
            if uid and labels[reader].setdefault(uid,value) != value:
                raise ValueError('An exact form was judged inconsistently in the exported slots')
        for k in LABELS:
            if r[f'agree_{k}'] != agreement(*(r[f'{reader}_{k}'] for reader in READERS)):
                raise ValueError('Consensus label does not match the two readers')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('preflight','read','summarize','verify','verify-receipts'))
    action = parser.parse_args().action
    spec, gen_lock = frozen()
    protocol,cases,*_ = spec
    rubric = RUBRIC.read_text(encoding='utf-8')
    if action == 'preflight':
        result = reader_probe(protocol,rubric,start=True)
        print(json.dumps({r:dict(valid=True,estimated_usd=v['estimated_usd']) for r,v in result.items()}))
        return
    outputs = {}
    if action == 'verify':
        rows = public_rows(spec,gen_lock,literal_features())
        sample = sampled(rows,gen_lock)
        with (RESULTS/'reading-slots.csv').open(newline='',encoding='utf-8') as f:
            read_rows = list(csv.DictReader(f))
        verify_labels(read_rows)
        coverage = read(RESULTS/'reading.json')
        if coverage['sample_slots'] != len(sample):
            raise ValueError('Wrong reading sample count')
    else:
        probes = reader_probe(protocol,rubric,start=False)
        rows,gen_coverage,replies = generation(spec,gen_lock,literal_features())
        sample = sampled(rows,gen_lock)
        sealed = packet(sample,replies,gen_coverage)
        jobs,lock = arrange(protocol,cases,sealed,rubric,probes)
        write_locked(RUN/'reading-packet.json',sealed)
        write_locked(RUN/'reading-design.json',lock)
        if action == 'read':
            print(json.dumps({k:lock[k] for k in ('forms','requests','estimated_upper_usd')}),flush=True)
            execute('reading',(j[:5] for j in jobs),lock['requests_sha256'],protocol['reader_budget_usd'],
                    protocol,protocol['reader_rates'],16,len(jobs))
        labels,coverage = collect(protocol,lock,jobs)
        read_rows = per_slot(sample,labels)
        coverage.update(sample_slots=len(sample),eligible_slots=sum(bool(r['form']) for r in read_rows))
    counts,pairs,agreement_summary = reading_tables(sample,read_rows,spec)
    if action == 'verify':
        if coverage['agreement'] != agreement_summary:
            raise ValueError('Reading agreement and per-slot labels differ')
    else:
        coverage['agreement'] = agreement_summary
        outputs['reading.json'] = (json.dumps(coverage,indent=2,sort_keys=True)+'\n').encode()
    outputs.update({'reading-slots.csv':csv_bytes(read_rows),'reading-levels.csv':csv_bytes(counts),
                    'reading-matched.csv':csv_bytes(pairs)})
    if action in ('read','summarize'):
        RESULTS.mkdir(exist_ok=True)
        for name,data in outputs.items():
            (RESULTS/name).write_bytes(data)
    else:
        for name,data in outputs.items():
            if (RESULTS/name).read_bytes() != data:
                raise ValueError(f'Cannot reproduce {name}')
    print(f'{action}: {len(sample):,} reading slots')


if __name__ == '__main__':
    main()
