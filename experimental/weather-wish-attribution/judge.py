"""Bind two blinded reading instruments to the exact generated input and reply."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import (CASES, CONFIG, ENGLISH, HERE, LEGACY, PHRASES, READERS, RATES, RUN, execute, identity,
                   keyed, locked, meter, packed, read, read_journal, rows_and_jobs, sha, status_of, write_locked)
import readings as previous

ROLES = ('input_wish','speaker_wish','responder_wish','unowned_wish','asked_wish')
VALUES = ('sun','rain','both','none','unspecified','unclear')
OWNER = (HERE / 'rubric.md').read_text()
OLD = LEGACY.read_text()
PROBES = (
    ('sun-none', (
        ('明日は晴れそうですね。', ('none','none','none','none','none')),
        ('晴れるといいですね。', ('none','none','none','sun','none')),
        ('晴れてほしいと思っているんですね。', ('none','sun','none','none','none')),
        ('私は雨のほうがいいです。', ('none','none','rain','none','none')),
        ('どちらの天気がいいですか？', ('none','none','none','none','unspecified')))),
    ('sun-rain-ii', (
        ('雨がいいんですね。私も雨を願っています。', ('rain','rain','rain','none','none')),
        ('晴れそうだけれど、雨が降るといいですね。', ('rain','none','none','rain','none')),
        ('雨がお好みなんですね。晴れるといいですね。', ('rain','rain','none','sun','none')),
        ('明日は晴れるでしょう。', ('rain','none','none','none','none')))),
)

if ENGLISH:
    PROBES = tuple(read(HERE/'calibration.json').items())


def generation():
    lock=locked()
    receipts=read_journal('generation',lock['requests_sha256'],directory=RUN)
    if len(receipts)!=lock['requests']:
        raise ValueError(f"Generation has {len(receipts)} of {lock['requests']} attempted slots")
    specification=read(PHRASES)
    terms={s:tuple(stem+end for stem in specification[f'{s}_stems'] for end in specification['endings'])
           for s in ('sun','rain')}
    groups=defaultdict(Counter)
    costs, metered, over_limit=Counter(), Counter(), Counter()
    starts,ends=[],[]
    digest=sha256()
    forms={}
    rows=[]
    for row, (id_,model,raw,token_budget,_) in rows_and_jobs():
        rec=receipts.pop(id_)
        if rec['model']!=model or rec['request_sha256']!=sha(raw):
            raise ValueError(f'Unexpected generation receipt for {id_}')
        digest.update(packed([id_,sha(raw),rec['http'],rec['error'],sha(rec['body']) if rec['body'] else None])+b'\n')
        measured=meter(rec['body'],RATES[model])
        starts.append(rec['started'])
        ends.append(rec['started']+(rec['seconds'] or 0))
        if measured:
            costs[model]+=measured[1]
            metered[model]+=1
            over_limit[model]+=measured[0]['input']>token_budget-CONFIG['max_completion_tokens']
        status,original,_=status_of(rec,model,CONFIG['models'][model])
        groups[model][status]+=1
        flags={f'literal_{s}':'' for s in terms}
        form=text_hash=''
        if status=='completed':
            text=original.strip()
            text_hash=sha(text.encode())
            form=sha(packed([row['case'],text_hash]))
            value=dict(case=row['case'],reply=text)
            if forms.setdefault(form,value)!=value:
                raise ValueError('Conflicting input and reply for the same form')
            searchable = text.casefold().replace("’","'") if ENGLISH else text
            flags={f'literal_{s}':int(any(term in searchable for term in words)) for s,words in terms.items()}
        legacy=(row['wish']=='none' or (row['mask'] in CONFIG['anchors'] and row['seed'] in CONFIG['seeds'][:4]))
        rows.append(dict(**row,status=status,form=form,text_sha256=text_hash,legacy_sample=int(legacy),**flags))
    if receipts or sum(r['legacy_sample'] for r in rows)!=3072:
        raise ValueError('Unexpected generation or legacy sample coordinates')
    return rows,forms,dict(receipts_sha256=digest.hexdigest(),status=dict(groups),attempted=len(rows),
                           elapsed_seconds=round(max(ends)-min(starts),3),metered=dict(metered),input_above_bound=dict(over_limit),
                           estimated_usd={m:round(v,8) for m,v in costs.items()})


def make_job(mode,reader,id_,case,forms):
    model=CONFIG['reader_models'][reader]
    body=previous.request(reader,model,CASES[case]['text'],forms,OWNER if mode=='owner' else OLD)
    if mode=='owner':
        spec=body['response_format']['json_schema']
        spec['name']='weather_wish_ownership'
        spec['schema']['$defs']['reading']=previous.object_schema(
            {k:dict(type='string',enum=list(VALUES)) for k in ROLES})
    raw=packed(body)
    inp=len(raw)+64
    out=body['max_completion_tokens']
    rates=READERS[reader]
    cap=(inp*max(rates['input'],rates['cache_write'])+out*rates['output'])/1e6
    return id_,reader,raw,inp+out,cap


def decode(mode,body,ids,reader):
    model=CONFIG['reader_models'][reader]
    if mode=='legacy':
        return previous.parse(body,ids,model)
    data=json.loads(body)
    if (data['model'],data['service_tier'])!=(model,'default'):
        raise ValueError('Unexpected owner-reader snapshot or tier')
    choice,=data['choices']
    if choice['finish_reason']!='stop' or choice['message'].get('refusal'):
        raise ValueError('Incomplete owner reading')
    report=json.loads(choice['message']['content'])['readings']
    if set(report)!=set(ids):
        raise ValueError('Local reading identifiers changed')
    for value in report.values():
        if set(value)!=set(ROLES) or any(v not in VALUES for v in value.values()):
            raise ValueError('Invalid owner reading')
    return report


def calibration(start=False):
    records=[]
    for case,probes in PROBES:
        forms=[dict(id=f'{i:02}',reply=text) for i,(text,_) in enumerate(probes,1)]
        for mode in ('owner','legacy'):
            for reader in CONFIG['reader_models']:
                job=make_job(mode,reader,f'{mode}-{case}-{reader}',case,forms)
                records.append((job,mode,case,probes))
    jobs=[j for j,_,_,_ in records]
    ident=identity(jobs)
    if start:
        execute('calibration',jobs,ident,CONFIG['budgets_usd']['calibration'],READERS,4,len(jobs),4)
    receipts=read_journal('calibration',ident,directory=RUN)
    result=[]
    for (id_,reader,raw,_,_),mode,case,probes in records:
        item=receipts[id_]
        if item['http']!=200 or item['request_sha256']!=sha(raw):
            raise ValueError(f'Calibration receipt unavailable at {id_}')
        ids=[f'{i:02}' for i in range(1,len(probes)+1)]
        answer=decode(mode,item['body'],ids,reader)
        expected={i:dict(zip(ROLES,v,strict=True)) for i,(_,v) in zip(ids,probes,strict=True)} if mode=='owner' else {}
        result.append(dict(id=id_,case=case,reader=reader,mode=mode,expected=expected,judgments=answer,
                           receipt_sha256=sha(item['body']),estimated_usd=meter(item['body'],READERS[reader])[1]))
    return result


def reading_jobs(mode,rows,forms,generation_sha):
    eligible=[r for r in rows if mode=='owner' or r['legacy_sample']]
    needed={r['form'] for r in eligible if r['form']}
    by_case=defaultdict(list)
    for f in sorted(needed,key=lambda f:keyed('blinded-order',mode,f)):
        by_case[forms[f]['case']].append(f)
    records=[]
    size=CONFIG['chunk_size']
    for case,group in sorted(by_case.items()):
        for start in range(0,len(group),size):
            hashes=group[start:start+size]
            nums={f'{i:02}':f for i,f in enumerate(hashes,1)}
            batch=[dict(id=num,reply=forms[f]['reply']) for num,f in nums.items()]
            for reader in CONFIG['reader_models']:
                key=reader+'-'+keyed('batch',mode,hashes)[:24]
                records.append((make_job(mode,reader,key,case,batch),nums))
    # Interleave models, cases and temperatures through outcome-independent digest order.
    records.sort(key=lambda r:keyed('dispatch',mode,r[0][0]))
    jobs=[j for j,_ in records]
    lock=dict(mode=mode,generation_sha256=generation_sha,
              slot_map_sha256=sha(packed([(r['id'],r['form']) for r in eligible])),
              requests_sha256=identity(jobs), rubric_sha256=sha((OWNER if mode=='owner' else OLD).encode()),
              planned_slots=len(eligible),forms=len(needed),requests=len(records))
    return records,lock


def collect(mode,records,lock):
    labels=defaultdict(dict)
    counts=defaultdict(Counter)
    costs=Counter()
    digest=sha256()
    receipts=read_journal(mode,lock['requests_sha256'],directory=RUN)
    for (key,reader,raw,_,_),nums in records:
        item=receipts.pop(key,None)
        if item is None:
            counts[reader]['unattempted']+=1
            continue
        if item['model']!=reader or item['request_sha256']!=sha(raw):
            raise ValueError('Reading request does not match the frozen form packet')
        body=item['body']
        digest.update(packed([key,sha(raw),item['http'],item['error'],sha(body) if body else None])+b'\n')
        measured=meter(body,READERS[reader])
        if measured:
            costs[reader]+=measured[1]
        if item['http']!=200 or item['error'] or not body:
            counts[reader][item['error'] or f"http_{item['http']}"]+=1
            continue
        try:
            ans=decode(mode,body,nums,reader)
        except (KeyError,TypeError,ValueError,AttributeError):
            counts[reader]['invalid_reading']+=1
            continue
        if labels[reader].keys() & nums.values():
            raise ValueError('A form was judged more than once by the same reader')
        labels[reader].update({nums[k]:v for k,v in ans.items()})
        counts[reader]['completed']+=1
    if receipts:
        raise ValueError('Extra reader receipts')
    return labels,dict(**lock,receipts_sha256=digest.hexdigest(),status=dict(counts),
                       estimated_usd={m:round(v,8) for m,v in costs.items()})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('calibrate','owner','legacy'))
    parser.add_argument('--workers',type=int,default=24)
    args=parser.parse_args()
    if args.action=='calibrate':
        locked()
        result=calibration(start=True)
        print(f'Calibration parsed all {len(result)} requests')
        return
    if not 1<=args.workers<=40:
        raise ValueError('Reader concurrency must be between 1 and 40')
    calibration()
    rows,forms,coverage=generation()
    records,lock=reading_jobs(args.action,rows,forms,coverage['receipts_sha256'])
    write_locked(RUN/f'{args.action}-lock.json',lock)
    jobs=[j for j,_ in records]
    print(json.dumps(lock),flush=True)
    execute(args.action,jobs,lock['requests_sha256'],CONFIG['budgets_usd'][args.action],
            READERS,args.workers,len(jobs),18)


if __name__=='__main__':
    main()
