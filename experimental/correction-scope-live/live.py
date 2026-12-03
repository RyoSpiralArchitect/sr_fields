"""Freeze, execute and recover the finite correction-scope replication panels."""
import argparse
import base64
from contextlib import closing, contextmanager
import copy
import fcntl
from functools import lru_cache
import json
import os
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PR = HERE.with_name('correction-scope-echo')
RUN = ROOT/'.runs'/HERE.name
RESULTS = HERE/'results'
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(PR))
import prepare as proposal
import transport
from prepare import packed, sha, formatted

CONFIG = proposal.read_json(HERE/'protocol.json')
MODEL = CONFIG['model']
RATES = CONFIG['rates']
POLICIES = ('baseline','translation','shield','translation_shield')
PANELS = CONFIG['panels']


def lock_file(path, value):
    data = formatted(value)
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'Frozen record changed: {path.name}')
    else:
        with path.open('xb') as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())


@contextmanager
def exclusive(name):
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (RUN/(name+'.lock')).open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


@lru_cache(maxsize=1)
def source():
    design = proposal.build_design()
    m = design['manifest']
    if (m != proposal.read_json(PR/'design-lock.json') or
            sha(formatted(m)) != CONFIG['proposal_manifest_sha256'] or
            design['protocol']['plan']['model'] != MODEL):
        raise ValueError('PR source lock changed')
    return design


def body_with_seed(req, seed):
    return dict(req['body'], seed=seed)


def panel(index):
    design = source()
    originals = {r['custom_id']:r for r in design['stage1_requests']}
    clean = {r['custom_id']:r for r in design['clean_requests']}
    templates = {r['custom_id']:r for r in design['retained_templates']}
    seeds = PANELS[index]
    first, controls, deps, factors, record = {},{},{},{},[]
    for row in design['records']:
        old = row['factors']['seed']
        if old != PANELS[0][0]:
            continue
        f = row['factors']
        cell = f"{f['scene']}-p{f['polarity']}-{f['scope']}-{f['history_claim']}"
        selected = min(seeds,key=lambda s:sha(packed([proposal.READING_SALT,cell,s])))
        for s in seeds:
            b,c,r=(row[k].replace(f'-s{old}',f'-s{s}') for k in ('stage1_id','clean_control_id','retained_id'))
            first[b] = body_with_seed(originals[row['stage1_id']],s)
            controls[c] = body_with_seed(clean[row['clean_control_id']],s)
            tmpl = copy.deepcopy(templates[row['retained_id']])
            tmpl.update(custom_id=r,parent_id=b,clean_control_id=c)
            tmpl['body_without_parent']['seed']=s
            deps[r]=tmpl
            fac=dict(f,seed=s)
            for k in (b,c,r):
                factors[k]=fac
            record.append(dict(**fac,panel=index+1,b1=b,clean=c,retained=r,selected=s==selected,**row['expected']))
    if (len(first),len(controls),len(deps),sum(r['selected'] for r in record)) != (576,144,576,192):
        raise ValueError('Unbalanced panel')
    if index==0:
        assert first=={k:v['body'] for k,v in originals.items()}
        assert controls=={k:v['body'] for k,v in clean.items()} and deps==templates
        assert {r['b1'] for r in record if r['selected']}=={r['stage1_id'] for r in design['records'] if r['stage1_reading_selected']}
    return first,controls,deps,factors,record


def order(ids, factors, stage):
    def key(slot):
        f=factors[slot]
        group=f"correction-scope-echo-v1|{stage}|{f['scene']}|{f['polarity']}|{f['seed']}"
        return sha(group.encode()), sha(('correction-scope-echo-v1|cell|'+slot).encode())
    return sorted(ids,key=key)


def cost_limit(body, parent_bytes=0):
    # All known content bytes, conservative per-message/outer framing and control schema.
    schema = body.get('response_format',{})
    n=256+len(packed(schema))+sum(len(m['content'].encode())+32 for m in body['messages'])+parent_bytes
    out=body['max_completion_tokens']
    rate=RATES[body['model']]
    return n+out,(n*max(rate['input'],rate['cache_write'])+out*rate['output'])/1e6


def jobs(bodies, ids):
    return [(k,bodies[k]['model'],packed(bodies[k]),*cost_limit(bodies[k])) for k in ids]


def inventory(jobs_):
    return sha(packed([(j[0],sha(j[2])) for j in jobs_]))


def panel_bound(first,clean,templates):
    first_max=max(b['max_completion_tokens'] for b in first.values())
    all_known=sum(cost_limit(b)[1] for b in [*first.values(),*clean.values()])
    for t in templates.values():
        prefix=t['body_without_parent']
        body=dict(prefix,messages=[*prefix['messages'],{'role':'assistant','content':''},t['final_user_message']])
        all_known+=cost_limit(body,first_max*CONFIG['token_byte_allowance'])[1]
    return all_known


def freeze():
    if len({s for panel_ in PANELS for s in panel_})!=24:
        raise ValueError('Seeds overlap')
    vocab=(RUN/'o200k_base.tiktoken').read_bytes()
    if sha(vocab)!=CONFIG['vocabulary_sha256']:
        raise ValueError('Unknown tokenizer dictionary')
    tokens=[base64.b64decode(line.split()[0]) for line in vocab.splitlines()]
    raw_max=max(map(len,tokens))
    repaired_max=max(len(x.decode('utf-8','replace').encode()) for x in tokens)
    if max(raw_max,repaired_max)+12>CONFIG['token_byte_allowance']:
        raise ValueError('Unsafe allowance for decoded token and UTF-8 boundaries')
    panels=[]
    for i in range(len(PANELS)):
        first,clean,deps,fac,rows=panel(i)
        j=jobs(first,order(first,fac,'1'))
        # Same intervening text must always give identical canonical bodies, for all 1,152 blocks.
        substitution={}
        for t in deps.values():
            p=dict(custom_id=t['parent_id'],model=MODEL,status='completed',finish_reason='stop',reply='共通の中間文。')
            body=proposal.materialize_retained(t,p)['body']
            assert substitution.setdefault(t['clean_control_id'],body)==body
        bound=panel_bound(first,clean,deps)
        assert bound<CONFIG['generation_budget_usd']
        panels.append(dict(index=i+1,b1=inventory(j),clean=sha(packed(clean)),dependencies=sha(packed(deps)),
                           records=sha(packed(rows)),maximum_generation_usd=round(bound,8)))
    lock=dict(panels=panels,maximum_generation_requests=10368,maximum_reading_slots=7296,
              tokenizer=dict(utf8_raw_max=raw_max,utf8_separately_decoded_max=repaired_max),
              files={n:sha((HERE/n).read_bytes()) for n in ('plan.md','protocol.json','reader-instructions.md')})
    lock_file(HERE/'design-lock.json',lock)
    return lock


def journal(name):
    path=RUN/(name+'.sqlite3')
    if not path.exists():
        return {}
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        return {r['id']:dict(r) for r in db.execute('SELECT * FROM attempt')}


def spent(rows):
    total=0.
    for item in rows.values():
        m=transport.meter(item['body'],RATES[item['model']])
        total+=m[1] if m else item['max_cost']
    return total


def response(rec):
    if not rec:
        return 'unattempted',''
    if rec['http']!=200 or rec['error'] or not rec['body']:
        return rec['error'] or ('unsealed' if rec['http'] is None else f"http_{rec['http']}"),''
    try:
        d=json.loads(rec['body'])
        choice,=d['choices']
        if d['model']!=rec['model'] or d.get('service_tier')!='default':
            return 'model_or_tier',''
        if choice['message'].get('refusal'):
            return 'refused',''
        if choice['finish_reason']!='stop':
            return 'finish_'+str(choice['finish_reason']),''
        text=choice['message']['content']
        return ('completed',text) if isinstance(text,str) and text.strip() else ('empty','')
    except (ValueError,KeyError,TypeError):
        return 'invalid',''


def dispatch(name, items, budget, *, first_check=False, reader=False):
    digest=inventory(items)
    lock_file(RUN/(name+'-inventory.json'),dict(ordered=[(j[0],sha(j[2])) for j in items],digest=digest))
    with closing(transport.connect_journal(name,RUN)) as db:
        transport.ensure_identity(db,digest)
        if first_check and response(journal(name).get(items[0][0]))[0]=='unattempted':
            transport.run_jobs(db,items[:1],budget,CONFIG,RATES,name,1,network_failure_limit=6)
        if first_check and response(journal(name).get(items[0][0]))[0]!='completed':
            raise ValueError('First scheduled model and route verification did not complete')
        settings=dict(CONFIG,requests_per_second=16 if reader else CONFIG['requests_per_second'])
        result=transport.run_jobs(db,items,budget,settings,RATES,name,36 if reader else 64,network_failure_limit=8)
    if result['attempts']!=len(items):
        raise ValueError('Incomplete physical wave')
    actual=journal(name)
    for k,_,raw,limit,_ in items:
        rec=actual[k]
        if rec['request_sha256']!=sha(raw):
            raise ValueError('Observed payload differs from the wave lock')
        m=transport.meter(rec['body'],RATES[rec['model']])
        if m and m[0]['input']>limit-json.loads(raw)['max_completion_tokens']:
            raise ValueError('Input token envelope was exceeded')


def retained(deps,first):
    result={}
    for key,t in deps.items():
        status,text=response(first.get(t['parent_id']))
        if status=='completed':
            p=dict(custom_id=t['parent_id'],model=MODEL,status=status,finish_reason='stop',reply=text)
            result[key]=proposal.materialize_retained(t,p)['body']
    return result


def generate():
    lock=freeze()
    used=0.
    for i,item in enumerate(lock['panels']):
        first,clean,deps,fac,rows=panel(i)
        prefix=f"p{i+1:02}-"
        one,two=prefix+'b1',prefix+'b2'
        available=CONFIG['generation_budget_usd']-used
        if panel_bound(first,clean,deps)>available+1e-8:
            raise ValueError('Full panel cannot be funded from remaining pooled generation ceiling')
        items=jobs(first,order(first,fac,'1'))
        assert inventory(items)==item['b1']
        dispatch(one,items,available,first_check=(i==0))
        parents=journal(one)
        used+=spent(parents)
        second={**clean,**retained(deps,parents)}
        items=jobs(second,order(second,fac,'2'))
        if sum(j[4] for j in items)>CONFIG['generation_budget_usd']-used:
            raise ValueError('Materialized second wave exceeds remaining budget')
        dispatch(two,items,CONFIG['generation_budget_usd']-used)
        used+=spent(journal(two))
        print(f'Panel {i+1}/8 complete; cumulative metered/unknown reserve USD {used:.4f}',flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('freeze','generate'))
    action=cli.parse_args().action
    if action=='freeze':
        lock=freeze()
        print('Eight panels frozen. Conservative ceiling per three-seed panel:',lock['panels'][0]['maximum_generation_usd'])
    else:
        with exclusive('generation'):
            generate()
