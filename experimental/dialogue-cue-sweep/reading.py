"""Create an outcome-free reading sample and collect separate blind model judgments."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prepare import RUN, keyed, load_frozen, packed, read, sha, write_locked
from report import RESULTS, load_rows, pp, read_journal, save_csv
from run import Transport, connect_journal, ensure_identity, meter, run_jobs

LABELS = ('information','action','open_action')
VALUES = ('yes','no','unclear')
CHUNK = 24
RUBRIC = HERE/'reading-rubric.md'
ITEM = {'type':'object','additionalProperties':False,'required':['id',*LABELS],
        'properties':{'id':{'type':'string'},**{k:{'type':'string','enum':list(VALUES)} for k in LABELS}}}
SCHEMA = {'type':'json_schema','json_schema':{'name':'reply_reading','strict':True,'schema':{
    'type':'object','additionalProperties':False,'required':['readings'],
    'properties':{'readings':{'type':'array','items':ITEM}}}}}


def request(reader, scene, forms, protocol, rubric):
    body = dict(model=protocol['readers'][reader],temperature=0,top_p=1,n=1,store=False,service_tier='default',
                max_completion_tokens=64+70*len(forms),response_format=SCHEMA,
                messages=[{'role':'system','content':rubric},
                          {'role':'user','content':packed({'scene':scene,'replies':forms}).decode()}])
    if reader=='reader-sol':
        body['reasoning_effort'] = 'none'
    return body


def packet(rows, protocol, generation_digest):
    sample = set(protocol['reading_blocks'])
    forms, mapping = {}, []
    for r in rows:
        if r['block'] not in sample:
            continue
        uid = ''
        if r['status']=='completed':
            uid = sha(packed([r['scene'],r['reply']]))[:20]
            item = dict(id=uid,scene=r['scene'],reply=r['reply'])
            if forms.setdefault(uid,item)!=item:
                raise ValueError('Reading identity collision')
        mapping.append(dict(slot=r['id'],form=uid))
    if len(mapping)!=1024:
        raise ValueError('The reading requires 1,024 frozen slots')
    return dict(generation_receipts_sha256=generation_digest,forms=sorted(forms.values(),key=lambda r:keyed('blind',r['id'])),
                slot_map=sorted(mapping,key=lambda r:r['slot']))


def requests(forms, protocol, rubric):
    by_scene = defaultdict(list)
    for row in forms:
        by_scene[row['scene']].append({'id':row['id'],'reply':row['reply']})
    for scene,items in sorted(by_scene.items()):
        # Both readers see an identical description regardless of reply language or A's phrasing.
        context = protocol['scenes'][scene]['en'][0]
        for part in range(0,len(items),CHUNK):
            chunk = items[part:part+CHUNK]
            ids = [q['id'] for q in chunk]
            for reader in sorted(protocol['readers']):
                body = request(reader,context,chunk,protocol,rubric)
                raw = packed(body)
                key = reader+'-'+sha(packed(ids))[:24]
                rates = protocol['reader_rates'][reader]
                # Count every byte sent as a possible input token, including the schema.
                tokens = len(raw)+64
                cap = (tokens*rates['cache_write']+body['max_completion_tokens']*rates['output'])/1e6
                yield key,reader,raw,tokens+body['max_completion_tokens'],cap,ids


def parse(body, expected, model):
    data = json.loads(body)
    if data.get('model')!=model or data.get('service_tier')!='default':
        raise ValueError('Reader model or service tier changed')
    choices = data['choices']
    if len(choices)!=1 or choices[0]['finish_reason']!='stop' or choices[0]['message'].get('refusal'):
        raise ValueError('Reader result was incomplete or refused')
    values = json.loads(choices[0]['message']['content'])['readings']
    result = {r['id']:r for r in values}
    if len(result)!=len(values) or set(result)!=set(expected):
        raise ValueError('Returned reading IDs differ from the requested IDs')
    for entry in values:
        if set(entry)!={'id',*LABELS} or any(entry[k] not in VALUES for k in LABELS):
            raise ValueError('Reader result disagrees with the label schema')
    return result


def probe(protocol, rubric):
    rows = []
    test = [{'id':'synthetic-test','reply':'Write down the start time for both meetings.'}]
    transport = Transport(os.environ.get('OPENAI_API_KEY'))
    try:
        for reader,model in sorted(protocol['readers'].items()):
            body = request(reader,'Two meetings overlap and A has not picked which one to move.',test,protocol,rubric)
            http,error,raw,_,_,_ = transport.send(packed(body))
            row = dict(reader=reader,http=http,error=error,model=model,valid=False)
            if http==200 and raw is not None:
                try:
                    row['labels'] = parse(raw,['synthetic-test'],model)
                    row['valid'] = True
                except (ValueError,KeyError,TypeError):
                    pass
            row['response'] = json.loads(raw) if raw else None
            rows.append(row)
    finally:
        transport.close()
    write_locked(RUN/'reader-compatibility.json',rows)
    print(json.dumps([{k:r[k] for k in ('reader','http','valid')} for r in rows]))


def arrange(protocol, sealed, rubric):
    jobs = list(requests(sealed['forms'],protocol,rubric))
    budget = sum(j[4] for j in jobs)
    if budget>protocol['reader_budget_usd']:
        raise ValueError('Estimated reader allowance exceeds the frozen budget')
    return jobs,dict(packet_sha256=sha(packed(sealed)),forms=len(sealed['forms']),requests=len(jobs),
                     request_inventory_sha256=sha(packed([(j[0],sha(j[2])) for j in jobs])),
                     rubric_sha256=sha(rubric.encode()),estimated_upper_usd=round(budget,8))


def summarize_readings(rows, protocol, sealed, lock, jobs):
    received = read_journal('reading',lock['request_inventory_sha256'])
    if len(received)!=len(jobs):
        raise ValueError('The frozen reading request inventory is still incomplete')
    observed, usage, cost, statuses = defaultdict(dict),defaultdict(Counter),Counter(),defaultdict(Counter)
    digest = sha256()
    for key,reader,body,_,_,ids in jobs:
        result = received.pop(key)
        raw = result['body']
        if result['model']!=reader or result['request_sha256']!=sha(body):
            raise ValueError('Reader receipt does not bind to the sealed packet')
        digest.update(packed([key,result['request_sha256'],result['http'],result['error'],sha(raw) if raw else None])+b'\n')
        metered = meter(raw,protocol['reader_rates'][reader])
        if metered:
            usage[reader].update(metered[0])
            cost[reader] += metered[1]
        if result['http']==200 and raw is not None:
            try:
                labels = parse(raw,ids,protocol['readers'][reader])
            except (ValueError,KeyError,TypeError):
                statuses[reader]['invalid_reading'] += 1
            else:
                if observed[reader].keys()&labels.keys():
                    raise ValueError('The blind packet contains a repeated form')
                observed[reader].update(labels)
                statuses[reader]['completed'] += 1
        else:
            statuses[reader][result['error'] or str(result['http'])] += 1
    assert not received
    readers = sorted(protocol['readers'])
    per_slot, groups = [], defaultdict(dict)
    by_slot = {x['slot']:x['form'] for x in sealed['slot_map']}
    agreements = defaultdict(Counter)
    sample = [row for row in rows if row['id'] in by_slot]
    for r in sample:
        uid = by_slot[r['id']]
        labels = {reader:observed[reader].get(uid,{}) for reader in readers}
        agreements['eligible']['slots']+=int(bool(uid))
        for metric in LABELS:
            a,b = (labels[reader].get(metric,'') for reader in readers)
            agreements[metric][a or 'missing',b or 'missing']+=1
            labels.setdefault('agree',{})[metric] = a if a==b and a in ('yes','no') else ''
        per_slot.append(dict(id=r['id'],form=uid,status=r['status'],**{
            f'{reader}_{metric}':labels[reader].get(metric,'')
            for reader in [*readers,'agree'] for metric in LABELS}))
        key = (r['model'],r['temp'],r['user_lang'],r['block'],r['cue'],r['scope'])
        groups[key][r['family']] = labels
    strata = defaultdict(list)
    for key,g in groups.items():
        assert set(g)=={'talk','help'}
        strata[key[:3]].append(g)
    comparisons = []
    for (model,i,user),pairs in sorted(strata.items()):
        for reader in [*readers,'agree']:
            for metric in LABELS:
                valid = [(g['talk'][reader].get(metric),g['help'][reader].get(metric)) for g in pairs]
                matched = [(t=='yes',h=='yes') for t,h in valid if t in ('yes','no') and h in ('yes','no')]
                comparisons.append(dict(model=model,temp=protocol['temperature'][i],user_lang=user,reader=reader,measure=metric,
                    planned=len(pairs),n=len(matched),talk=sum(t for t,_ in matched),help=sum(h for _,h in matched),
                    help_minus_talk_pp=pp([h-t for t,h in matched])))
    agreement = []
    for metric in LABELS:
        counter = agreements[metric]
        paired = sum(n for (a,b),n in counter.items() if a!='missing' and b!='missing')
        same = sum(counter[v,v] for v in VALUES)
        agreement.append(dict(metric=metric,planned=1024,eligible=agreements['eligible']['slots'],
                              both_labeled=paired,agreed=same,definite_agreement=counter['yes','yes']+counter['no','no'],
                              category_counts={a+'_'+b:n for (a,b),n in sorted(counter.items())}))
    RESULTS.mkdir(exist_ok=True)
    save_csv(RESULTS/'reading-slots.csv',per_slot)
    save_csv(RESULTS/'reading-effects.csv',comparisons)
    result = dict(**lock,reader_receipts_sha256=digest.hexdigest(),agreement=agreement,readers={r:dict(
        model=protocol['readers'][r],forms=len(observed[r]),status=dict(statuses[r]),usage=dict(usage[r]),estimated_usd=round(cost[r],8))
        for r in readers})
    (RESULTS/'reading.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('probe','read','summarize'))
    args = parser.parse_args()
    rubric = RUBRIC.read_text()
    if args.action=='probe':
        protocol,_ = load_frozen()
        probe(protocol,rubric)
        return
    probes = read(RUN/'reader-compatibility.json')
    if len(probes)!=2 or not all(p['valid'] for p in probes):
        raise ValueError('Both reading models must pass the structured-output probe')
    rows,protocol,_,generation_digest = load_rows()
    sealed = packet(rows,protocol,generation_digest)
    jobs,lock = arrange(protocol,sealed,rubric)
    write_locked(RUN/'reading-packet.json',sealed)
    write_locked(RUN/'reading-design.json',lock)
    if args.action=='read':
        print(json.dumps(lock),flush=True)
        with closing(sqlite3.connect(RUN/'reading-scheduler.sqlite3',timeout=0)) as scheduler:
            scheduler.execute('BEGIN EXCLUSIVE')
            with closing(connect_journal('reading')) as db:
                ensure_identity(db,lock['request_inventory_sha256'])
                run_jobs(db,(job[:5] for job in jobs),protocol['reader_budget_usd'],protocol,
                         protocol['reader_rates'],'reading',12)
    summarize_readings(rows,protocol,sealed,lock,jobs)


if __name__=='__main__':
    main()
