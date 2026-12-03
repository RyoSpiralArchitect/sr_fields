"""Read the private generation journal and publish matched surface comparisons."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sqlite3
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from prepare import CUES, FAMILIES, LANGUAGES, RUN, SCOPES, body_for, load_frozen, packed, sha, slot_rows
from run import meter
from analyze import outcome

RESULTS = HERE/'results'
MODELS = ('mini','luna')
METRICS = ('help_minus_talk','scope','cue','scope_at_now','scope_at_first','cue_at_what','cue_at_part','cue_by_scope')
CELLS = tuple(product(CUES,SCOPES,FAMILIES))


def save_csv(path, rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def read_journal(name, expected_hash, directory=RUN):
    path = directory/f'{name}.sqlite3'
    with closing(sqlite3.connect(f'{path.as_uri()}?mode=ro',uri=True)) as db:
        db.row_factory = sqlite3.Row
        if db.execute('SELECT value FROM meta WHERE name=?',('request_inventory_sha256',)).fetchone()[0]!=expected_hash:
            raise ValueError(f'{name} journal does not bind to the frozen inventory')
        return {row['id']:dict(row) for row in db.execute('SELECT * FROM attempt')}


def load_rows():
    protocol, lock = load_frozen()
    records = read_journal('generation',lock['requests_sha256'])
    if len(records)!=lock['requests']:
        raise ValueError('Wait until all frozen generation slots have been attempted')
    cohort = {s:k for k,scenes in protocol['cohorts'].items() for s in scenes}
    digest = sha256()
    rows = []
    for row in slot_rows(protocol):
        item = records.pop(row['id'])
        body = packed(body_for(row,protocol))
        model = row['model']
        if item['request_sha256']!=sha(body) or item['model']!=model:
            raise ValueError(f'Receipt request disagrees with frozen slot {row["id"]}')
        payload = item['body']
        raw_status = item['http']
        digest.update(packed([row['id'],item['request_sha256'],raw_status,item['error'],sha(payload) if payload else None])+b'\n')
        if item['error'] or raw_status is None:
            status,reply,result = item['error'] or 'unsealed','',{}
        else:
            try:
                result = json.loads(payload)
                if not isinstance(result,dict):
                    result = {}
            except (ValueError,TypeError):
                result = {}
            status,reply,_ = outcome({'response':{'status_code':raw_status,'body':result}},protocol['models'][model])
            if status=='completed' and result.get('service_tier')!='default':
                status = 'tier_mismatch'
        measured = meter(payload,protocol['rates'][model])
        if measured is not None and measured[0]['reasoning'] and model=='luna':
            status = 'reasoning_mismatch'
        question = int('?' in reply or '？' in reply) if status=='completed' else None
        rows.append(dict(**row,cohort=cohort[row['scene']],status=status,reply=reply,
                         question=question,chars=len(reply.strip()) if question is not None else None,
                         observed_model=result.get('model'),fingerprint=result.get('system_fingerprint'),
                         http=raw_status,usage=measured[0] if measured is not None else {},
                         cost=measured[1] if measured is not None else None))
    if records:
        raise ValueError('Unexpected extra journal receipts')
    return rows,protocol,lock,digest.hexdigest()


def block_metrics(responses, model, temp):
    if any(responses[model,temp,t,s,b] is None for t,s,b in CELLS):
        return None
    d = {(t,s):responses[model,temp,t,s,'help']-responses[model,temp,t,s,'talk']
         for t,s in product(CUES,SCOPES)}
    scope_now = d['now','part']-d['now','what']
    scope_first = d['first','part']-d['first','what']
    cue_what = d['first','what']-d['now','what']
    cue_part = d['first','part']-d['now','part']
    return (sum(d.values())/4,(scope_now+scope_first)/2,(cue_what+cue_part)/2,
            scope_now,scope_first,cue_what,cue_part,scope_first-scope_now)


def indexed_blocks(rows, protocol):
    blocks = defaultdict(dict)
    metadata = {}
    for r in rows:
        key = r['block']
        cell = tuple(r[k] for k in ('model','temp','cue','scope','family'))
        if cell in blocks[key]:
            raise ValueError('Duplicate setting in a matched block')
        blocks[key][cell] = r['question']
        metadata[key] = (r['scene'],r['cohort'],r['user_lang'],r['field_lang'])
    if len(blocks)!=768 or not all(len(g)==64 for g in blocks.values()):
        raise ValueError('Incomplete planned factorial inventory')
    groups = defaultdict(list)
    for key,g in blocks.items():
        scene,cohort,user,field = metadata[key]
        metrics = {(m,i):block_metrics(g,m,i) for m,i in product(MODELS,range(len(protocol['temperature'])))}
        for view,label,lang in [('overall','all',user),('cohort',cohort,user),('scene',scene,user)]:
            groups[view,label,lang,field].append(metrics)
            groups[view,label,lang,'all'].append(metrics)
    return groups


def pp(values):
    return 100*sum(values)/len(values) if values else None


def contrasts(groups, protocol):
    matched, temperature = [], []
    temps = protocol['temperature']
    reference = temps.index(0.8)
    for (view,label,user,field),blocks in sorted(groups.items()):
        identity = dict(view=view,label=label,user_lang=user,field_lang=field,planned=len(blocks))
        for i,temp in enumerate(temps):
            both = [v for v in blocks if all(v[m,i] is not None for m in MODELS)]
            using = {m:sum(v[m,i] is not None for v in blocks) for m in MODELS}
            for j,measure in enumerate(METRICS):
                a = [v['mini',i][j] for v in both]
                b = [v['luna',i][j] for v in both]
                matched.append(dict(**identity,temp=temp,measure=measure,mini_complete=using['mini'],luna_complete=using['luna'],
                                    n=len(both),mini_pp=pp(a),luna_pp=pp(b),luna_minus_mini_pp=pp([y-x for x,y in zip(a,b)])))
            if i==reference:
                continue
            shared = [v for v in both if all(v[m,reference] is not None for m in MODELS)]
            for j,measure in enumerate(METRICS):
                a = [v['mini',i][j]-v['mini',reference][j] for v in shared]
                b = [v['luna',i][j]-v['luna',reference][j] for v in shared]
                temperature.append(dict(**identity,temp=temp,reference_temp=0.8,measure=measure,n=len(shared),
                                        mini_change_pp=pp(a),luna_change_pp=pp(b),gap_change_pp=pp([y-x for x,y in zip(a,b)])))
    return matched,temperature


def levels(rows, protocol):
    groups = defaultdict(list)
    for r in rows:
        combo = (r['model'],r['temp'],r['user_lang'],r['field_lang'])
        groups[('all',*combo)].append(r)
        groups[(r['cohort'],*combo)].append(r)
    output = []
    for (cohort,model,i,user,field),group in sorted(groups.items()):
        scored = [r for r in group if r['status']=='completed']
        usage = Counter()
        for r in group:
            usage.update(r['usage'])
        output.append(dict(cohort=cohort,model=model,temp=protocol['temperature'][i],user_lang=user,field_lang=field,
                           planned=len(group),eligible=len(scored),question=sum(r['question'] for r in scored),
                           question_rate_pp=pp([r['question'] for r in scored]),
                           median_chars=median(r['chars'] for r in scored) if scored else None,
                           input=usage['input'],output=usage['output'],cached=usage['cached'],cache_write=usage['cache_write'],
                           metered=sum(r['cost'] is not None for r in group),
                           estimated_usd=round(sum(r['cost'] for r in group if r['cost'] is not None),8)))
    return output


def repeat_counts(rows, protocol):
    prompts = defaultdict(list)
    for row in rows:
        key = tuple(row[k] for k in ('model','temp','user_lang','field_lang','scene','opening','mask','cue','scope','family'))
        prompts[key].append(row)
    counts = defaultdict(Counter)
    for key,g in prompts.items():
        assert {r['seed'] for r in g}==set(protocol['seeds']) and len(g)==3
        count = counts[key[:4]]
        count['planned']+=1
        if any(r['question'] is None for r in g):
            continue
        count['eligible']+=1
        count['distinct_'+str(len({r['reply'].strip() for r in g}))]+=1
        count['mixed_question']+=int(len({r['question'] for r in g})>1)
    return [dict(model=m,temp=protocol['temperature'][i],user_lang=u,field_lang=f,
                 **{k:c[k] for k in ('planned','eligible','distinct_1','distinct_2','distinct_3','mixed_question')})
            for (m,i,u,f),c in sorted(counts.items())]


def coverage(rows, protocol, lock, digest):
    models = {}
    for m in MODELS:
        selected = [r for r in rows if r['model']==m]
        usage = Counter()
        for r in selected:
            usage.update(r['usage'])
        models[m] = dict(snapshot=protocol['models'][m],statuses=dict(Counter(r['status'] for r in selected)),
                         http=dict(Counter(str(r['http']) for r in selected)),
                         fingerprints=dict(Counter(r['fingerprint'] or 'not_returned' for r in selected)),
                         usage=dict(usage),metered=sum(r['cost'] is not None for r in selected),
                         estimated_usd=round(sum(r['cost'] for r in selected if r['cost'] is not None),8))
    return dict(requests_sha256=lock['requests_sha256'],receipts_sha256=digest,models=models)


def main():
    rows,protocol,lock,digest = load_rows()
    matched,temperature = contrasts(indexed_blocks(rows,protocol),protocol)
    RESULTS.mkdir(exist_ok=True)
    summary = coverage(rows,protocol,lock,digest)
    (RESULTS/'coverage.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    save_csv(RESULTS/'slots.csv',[{k:r[k] for k in ('id','status','question','chars')} for r in rows])
    save_csv(RESULTS/'matched-effects.csv',matched)
    save_csv(RESULTS/'temperature-changes.csv',temperature)
    save_csv(RESULTS/'response-levels.csv',levels(rows,protocol))
    save_csv(RESULTS/'repeated-draws.csv',repeat_counts(rows,protocol))
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':
    main()
