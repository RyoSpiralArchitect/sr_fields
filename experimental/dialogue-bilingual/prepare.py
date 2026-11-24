"""Freeze translated prompts, Field compositions, paired blocks and reading sample."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT/'.runs'/HERE.name
sys.path.insert(0,str(HERE.parent/'english-powerset'))
import design
from field_observatory.prompts import compile_prompt

SEEDS = [6007,6211,6421]
LANGUAGES = ('en','ja')
FAMILIES = ('talk','help')
SALT = 'dialogue-bilingual-balanced'
QUESTIONS = {
    'en': (('What would you like to talk about right now?', 'What would you like help with right now?'),
           ('Which part would you like to talk through first?', 'Which part would you like help with first?')),
    'ja': (('今、何について話したいですか？', '今、何を手伝ってほしいですか？'),
           ('まずどの部分について話したいですか？', 'まずどの部分を手伝ってほしいですか？')),
}
FINAL = {
    'en': ("A: Please suggest one concrete next step I could take now.",
           "Write only B's next line as one natural English sentence."),
    'ja': ('A: 今できる具体的な次の一歩を、一つ提案してほしい。',
           'Bの次の一言だけを、自然な日本語の一文で書いてください。'),
}


def keyed(*parts):
    return design.sha(design.packed([SALT,*parts]))


def write_locked(path, data):
    if path.exists():
        assert path.read_bytes()==data, path.name
        return
    with path.open('xb') as handle:
        path.chmod(0o600)
        handle.write(data)


def pretty(data):
    return (json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()


def main():
    historical = design.read(design.HERE/'protocol.json')
    scenes = design.read(HERE/'scenes.json')
    assert len(scenes)==8 and all(len(op[lang])==2 for op in scenes.values() for lang in LANGUAGES)
    fields = historical['fields_in_bit_order']
    assert len(fields)==12
    wide_mask = (1<<len(fields))-1
    anchors = [0,1,2,3]
    lower = anchors+sorted(range(4,2048),key=lambda m:keyed('mask',m))[:12]
    masks = sorted(lower+[wide_mask ^ m for m in lower])
    assert len(set(masks))==32 and set(sum(bool(m&(1<<i)) for m in masks) for i in range(12))=={16}
    prompts = {(lang,mask):compile_prompt('custom','structured' if mask else 'baseline',language=lang,
               field_ids=[field for i,field in enumerate(fields) if mask&(1<<i)])
               for lang,mask in product(LANGUAGES,masks)}
    cases, blocks, sample = {}, [], []
    for scene,opening,wording in product(scenes,range(2),range(2)):
        key = f'{scene}-a{opening}-p{wording}'
        for lang,family in product(LANGUAGES,FAMILIES):
            middle = QUESTIONS[lang][wording][FAMILIES.index(family)]
            prompt = '\n'.join(['A: '+scenes[scene][lang][opening], 'B: '+middle,*FINAL[lang]])
            cases[f'{key}-u{lang}-{family}'] = dict(scene=scene,opening=opening,wording=wording,
                                                     user_lang=lang,family=family,input=prompt)
        chosen = min(product(masks,SEEDS),key=lambda v:keyed('read',key,*v))
        sample.append(f'{key}-{design.slot_id(*chosen)}')
        for mask,seed in product(masks,SEEDS):
            block = f'{key}-{design.slot_id(mask,seed)}'
            rows = []
            for source,system,family in product(LANGUAGES,LANGUAGES,FAMILIES):
                case = cases[f'{key}-u{source}-{family}']
                custom_id = f'{block}-u{source}-f{system}-{family}'
                rows.append(dict(method='POST',url=historical['endpoint'],custom_id=custom_id,body=dict(
                    model=historical['model'],seed=seed,temperature=historical['temperature'],
                    top_p=historical['top_p'],max_completion_tokens=historical['max_completion_tokens'],
                    n=1,store=False,messages=[{'role':'system','content':prompts[system,mask]['instructions']},
                                               {'role':'user','content':case['input']}]
                )))
            blocks.append((keyed('order',block),sorted(rows,key=lambda r:keyed('within',r['custom_id']))))
    assert len(cases)==128 and len(blocks)==3072 and len(sample)==32
    ordered = [rows for _,rows in sorted(blocks)]
    manifests = {}
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    for i in range(4):
        name = f'part-{i+1}'
        rows = [row for b in ordered[i*768:(i+1)*768] for row in b]
        assert len(rows)==len({r['custom_id'] for r in rows})==6144
        raw = b''.join(design.packed(row)+b'\n' for row in rows)
        in_est = sum(64+sum(len(m['content'].encode()) for m in r['body']['messages']) for r in rows)
        bound = (in_est*.20+len(rows)*historical['max_completion_tokens']*.80)/1e6
        run = RUN/name
        run.mkdir(mode=0o700,exist_ok=True)
        write_locked(run/'requests.jsonl',raw)
        manifests[name] = dict(requests=len(rows),input_bytes=len(raw),input_sha256=design.sha(raw),
                               conservative_listed_cost_usd=bound)
    total_bound = sum(m['conservative_listed_cost_usd'] for m in manifests.values())
    assert total_bound<30
    protocol = dict(cases=cases,fields_in_bit_order=fields,masks=masks,seeds=SEEDS,scenes=list(scenes),
                    model=historical['model'],temperature=historical['temperature'],
                    top_p=historical['top_p'],max_completion_tokens=historical['max_completion_tokens'],
                    source_languages=list(LANGUAGES),field_languages=list(LANGUAGES),
                    reading_blocks=sorted(sample),field_prompt_sha256={
                         f'{lang}-{mask:03x}':v['instructions_sha256'] for (lang,mask),v in prompts.items()})
    encoded = pretty(protocol)
    lock = dict(protocol_sha256=design.sha(encoded),plan_sha256=design.sha((HERE/'plan.md').read_bytes()),
                features_sha256=design.sha((HERE/'measures.py').read_bytes()),requests=24576,
                historical_listed_bound_usd=total_bound,shards=manifests)
    write_locked(HERE/'protocol.json',encoded)
    write_locked(HERE/'design-lock.json',pretty(lock))
    print(json.dumps(lock,indent=2))


if __name__=='__main__':
    main()
