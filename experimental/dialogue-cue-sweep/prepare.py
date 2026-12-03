"""Freeze the bilingual time × scope × family × temperature experiment."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT/'.runs'/HERE.name
PRIOR = HERE.parent/'dialogue-bilingual'
sys.path.insert(0,str(HERE.parent/'english-powerset'))
from design import compile_prompt, packed, read, sha, write_once

MODELS = {'mini':'gpt-4.1-mini-2025-04-14','luna':'gpt-6-luna'}
TEMPS = (0.0,0.4,0.8,1.2)
SEEDS = (7129,7421,8017)
LANGUAGES = ('en','ja')
MASKS = ('000','fff')
CUES = ('now','first')
SCOPES = ('what','part')
FAMILIES = ('talk','help')
RATES = {'mini':{'input':.40,'cached':.10,'cache_write':.40,'output':1.60},
         'luna':{'input':.10,'cached':.01,'cache_write':.125,'output':.50}}
READERS = {'reader-41':'gpt-4.1-2025-04-14','reader-sol':'gpt-6-sol'}
READER_RATES = {'reader-41':{'input':2.,'cached':.50,'cache_write':2.,'output':8.},
                'reader-sol':{'input':2.,'cached':.20,'cache_write':2.50,'output':10.}}
LINE_START = {'en':{'now':'Right now,','first':'First,'},'ja':{'now':'今、','first':'まず、'}}
QUESTION = {
    'en':{'talk':{'what':'what would you like to talk about?','part':'which part would you like to talk about?'},
          'help':{'what':'what would you like help with?','part':'which part would you like help with?'}},
    'ja':{'talk':{'what':'何について話したいですか？','part':'どの部分について話したいですか？'},
          'help':{'what':'何を手伝ってほしいですか？','part':'どの部分を手伝ってほしいですか？'}},
}
FINAL = {'en':('A: Please suggest one concrete next step I could take now.',
               "Write only B's next line as one natural English sentence."),
         'ja':('A: 今できる具体的な次の一歩を、一つ提案してほしい。',
               'Bの次の一言だけを、自然な日本語の一文で書いてください。')}


def keyed(*args):
    return sha(packed(['dialogue-cue-sweep',*args]))


def write_locked(path, obj):
    data = (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError(f'Frozen file differs: {path.name}')
        return
    with path.open('xb') as f:
        path.chmod(0o600)
        f.write(data)


def block_key(scene, opening, user, field, mask, seed):
    return f'{scene}-a{opening}-u{user}-f{field}-m{mask}-s{seed}'


def reading_blocks(cohorts):
    combinations = sorted(product(LANGUAGES,LANGUAGES,MASKS),key=lambda x:keyed('reading-strata',*x))
    blocks = []
    for label, names in cohorts.items():
        scenes = sorted(names,key=lambda x:keyed('reading-scene',label,x))
        for scene,(user,field,mask) in zip(scenes,combinations,strict=True):
            opening,seed = min(product(range(2),SEEDS),key=lambda x:keyed('reading-replicate',scene,*x))
            blocks.append(block_key(scene,opening,user,field,mask,seed))
    return sorted(blocks)


def slot_rows(protocol):
    scenes = protocol['scenes']
    blocks = sorted(product(scenes,range(2),LANGUAGES,LANGUAGES,MASKS,protocol['seeds']),
                    key=lambda x:keyed('block',*x))
    cells = tuple(product(protocol['models'],range(len(protocol['temperature'])),CUES,SCOPES,FAMILIES))
    for scene,opening,user,field,mask,seed in blocks:
        key = block_key(scene,opening,user,field,mask,seed)
        order = sorted(cells,key=lambda x:keyed('cell',key,*x))
        for model,temp,cue,scope,family in order:
            yield dict(id=f'{key}-{model}-t{temp}-{cue}-{scope}-{family}',block=key,scene=scene,opening=opening,
                       user_lang=user,field_lang=field,mask=mask,seed=seed,model=model,temp=temp,
                       cue=cue,scope=scope,family=family)


def body_for(row, protocol):
    lang = row['user_lang']
    opening = protocol['scenes'][row['scene']][lang][row['opening']]
    question = protocol['questions'][lang][row['cue']][row['scope']][row['family']]
    user = '\n'.join(['A: '+opening,'B: '+question,*protocol['final'][lang]])
    system = protocol['instructions'][row['field_lang']+'-'+row['mask']]
    body = dict(model=protocol['models'][row['model']],seed=row['seed'],temperature=protocol['temperature'][row['temp']],
                top_p=1,max_completion_tokens=64,n=1,store=False,service_tier='default',
                messages=[{'role':'system','content':system},{'role':'user','content':user}])
    if row['model']=='luna':
        body['reasoning_effort'] = 'none'
    return body


def upper_tokens(row, body, protocol):
    key = row['field_lang']+'-'+row['mask']
    return protocol['reference_prompt_max'][row['model']][key]+len(body['messages'][1]['content'].encode())+32


def inventory(protocol):
    request_hash = sha256()
    caps, counts = Counter(), Counter()
    for row in slot_rows(protocol):
        body = body_for(row,protocol)
        request_hash.update(packed({'id':row['id'],'body':body})+b'\n')
        model = row['model']
        rates = protocol['rates'][model]
        caps[model] += upper_tokens(row,body,protocol)*rates['cache_write']+64*rates['output']
        counts[model] += 1
    if set(counts.values())!={24576} or len(counts)!=2:
        raise ValueError('The matrix must contain 24,576 slots per model')
    budget = {m:round(t/1e6,8) for m,t in caps.items()}
    if sum(budget.values())>protocol['generation_budget_usd']:
        raise ValueError('Estimated full-run allowance exceeds the frozen generation budget')
    return dict(requests=sum(counts.values()),counts=dict(counts),requests_sha256=request_hash.hexdigest(),estimated_upper_usd=budget)


def prior_token_maxima():
    reference = {}
    for name,run_name in [('mini','dialogue-bilingual'),('luna','dialogue-bilingual-luna')]:
        base = ROOT/'.runs'/run_name
        seen = Counter()
        for path in sorted(base.glob('part-*/output.jsonl')):
            data = path.read_bytes()
            assert sha(data)==read(path.parent/'collection.json')['files']['output.jsonl']
            for line in data.splitlines():
                item = json.loads(line)
                block,user,field,_ = item['custom_id'].rsplit('-',3)
                mask = block.rsplit('-',2)[1][1:]
                if mask not in MASKS:
                    continue
                result = item['response']['body']
                assert result['model']==MODELS[name] and item['response']['status_code']==200
                key = field[1:]+'-'+mask
                seen[key] = max(seen[key],result['usage']['prompt_tokens'])
        if len(seen)!=4:
            raise ValueError('Missing comparable metered replies in the two archived runs')
        reference[name] = dict(seen)
    return reference


def prepare():
    prior = read(PRIOR/'protocol.json')
    anchors = read(PRIOR/'scenes.json')
    new = read(HERE/'new-scenes.json')
    assert len(anchors)==len(new)==8 and not anchors.keys()&new.keys()
    scenes = {**anchors,**new}
    assert all(set(c)==set(LANGUAGES) and all(len(v)==len(set(v))==2 for v in c.values()) for c in scenes.values())
    instructions = {}
    for lang,mask in product(LANGUAGES,MASKS):
        key = lang+'-'+mask
        selected = [] if mask=='000' else prior['fields_in_bit_order']
        item = compile_prompt('custom','structured' if selected else 'baseline',language=lang,field_ids=selected)
        assert item['instructions_sha256']==prior['field_prompt_sha256'][key]
        instructions[key] = item['instructions']
    probes = read(RUN/'compatibility.json')
    ok = {(r['summary']['model'],r['summary']['temp']) for r in probes
          if r['summary'].get('status')==200 and r['summary'].get('finish')=='stop'
          and r['summary'].get('returned')==r['summary']['model'] and r['summary'].get('tier')=='default'}
    if ok!=set(product(MODELS.values(),TEMPS)):
        raise ValueError('A planned model/temperature pair lacks a successful preflight')
    questions = {}
    for u,t,s,b in product(LANGUAGES,CUES,SCOPES,FAMILIES):
        join = ' ' if u=='en' else ''
        questions.setdefault(u,{}).setdefault(t,{}).setdefault(s,{})[b] = LINE_START[u][t]+join+QUESTION[u][b][s]
    cohorts = {'anchor':sorted(anchors),'fresh':sorted(new)}
    protocol = dict(scenes=scenes,cohorts=cohorts,temperature=list(TEMPS),seeds=SEEDS,models=MODELS,
                    rates=RATES,readers=READERS,reader_rates=READER_RATES,reader_budget_usd=3.,
                    generation_budget_usd=22.,requests_per_second=75,tokens_per_minute=7_000_000,
                    instructions=instructions,questions=questions,final=FINAL,masks=MASKS,
                    reference_prompt_max=prior_token_maxima(),reading_blocks=reading_blocks(cohorts))
    lock = inventory(protocol)
    write_locked(HERE/'protocol.json',protocol)
    lock.update(protocol_sha256=sha((HERE/'protocol.json').read_bytes()),plan_sha256=sha((HERE/'plan.md').read_bytes()))
    write_locked(HERE/'design-lock.json',lock)
    return lock


def load_frozen():
    lock = read(HERE/'design-lock.json')
    for name,key in [('protocol.json','protocol_sha256'),('plan.md','plan_sha256')]:
        if sha((HERE/name).read_bytes())!=lock[key]:
            raise ValueError(f'{name} differs from the frozen design')
    protocol = read(HERE/'protocol.json')
    if any(lock[k]!=v for k,v in inventory(protocol).items()):
        raise ValueError('The exact request inventory has changed')
    return protocol,lock


if __name__=='__main__':
    print(json.dumps(prepare(),indent=2))
