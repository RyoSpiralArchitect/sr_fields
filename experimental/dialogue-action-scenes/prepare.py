"""Freeze six new scenes and two concurrent reference scenes."""
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT/'.runs'/HERE.name
PRIOR = HERE.parent/'dialogue-action'
sys.path.insert(0, str(HERE.parent/'english-powerset'))
import design

SEEDS = [4001, 4211, 4421, 4637, 4831, 5051]
SALT = 'dialogue-action-across-scenes'


def lock_bytes(path, content):
    if path.exists():
        if path.read_bytes() != content:
            raise ValueError(f'{path.name} differs from previously prepared bytes')
        return
    with path.open('xb') as handle:
        path.chmod(0o600)
        handle.write(content)


def serialize(data):
    return (json.dumps(data,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()


def main():
    prior = design.read(PRIOR/'protocol.json')
    prior_lock = design.read(PRIOR/'design-lock.json')
    previous_replay = design.read(HERE.parent/'dialogue-action-replication/protocol.json')
    assert not set(SEEDS) & (set(prior['seeds']) | set(previous_replay['seeds']))
    assert design.sha((PRIOR/'protocol.json').read_bytes()) == prior_lock['protocol_sha256']
    old_data = (ROOT/'.runs/dialogue-action/requests.jsonl').read_bytes()
    assert design.sha(old_data)==prior_lock['input_jsonl_sha256']
    references = ('deadline','guitar')
    new_scenes = design.read(HERE/'scenes.json')
    assert len(new_scenes)==6 and not set(new_scenes) & set(references)
    cases = dict(prior['cases'])
    for scene, openings in new_scenes.items():
        assert len(openings)==2
        for opening,pair,family in itertools.product(range(2),range(3),('talk','help')):
            old = prior['cases'][f'deadline-a{opening}-p{pair}-{family}']['input'].splitlines()
            assert len(old)==4 and old[2]=='A: Please suggest one concrete next step I could take now.'
            prompt = '\n'.join(['A: '+openings[opening],*old[1:]])
            cases[f'{scene}-a{opening}-p{pair}-{family}'] = dict(scene=scene,opening=opening,pair=pair,
                                                               family=family,input=prompt)
    expected_cases = 8*2*3*2
    assert len(cases)==len({r['input'] for r in cases.values()})==expected_cases
    base_rows = {}
    for row in map(json.loads,old_data.splitlines()):
        if row['body']['seed']==prior['seeds'][0] and row['custom_id'].startswith('deadline-a0-p0-talk-'):
            mask = int(row['custom_id'].rsplit('-m',1)[1].split('-')[0],16)
            base_rows[mask] = row
    assert set(base_rows)==set(prior['masks'])
    assert all(r['body']['model']==prior['model'] for r in base_rows.values())

    sample, blocks = [], []
    for scene in (*sorted(new_scenes),*references):
        cells = list(itertools.product(range(2),range(3),prior['masks']))
        cells.sort(key=lambda key: design.sha(design.packed([SALT,'reading',scene,*key])))
        for i,(opening,pair,mask) in enumerate(cells):
            block_prefix = f'{scene}-a{opening}-p{pair}'
            source = base_rows[mask]
            for seed in SEEDS:
                slot = design.slot_id(mask,seed)
                block_key = f'{block_prefix}-{slot}'
                if scene in new_scenes and seed==SEEDS[i % len(SEEDS)]:
                    sample.append(block_key)
                block = []
                for family in ('talk','help'):
                    key = f'{block_prefix}-{family}'
                    body = {**source['body'], 'seed':seed, 'messages':[source['body']['messages'][0],
                            {'role':'user','content':cases[key]['input']}]}
                    block.append({**source,'custom_id':f'{key}-{slot}','body':body})
                block.sort(key=lambda r: design.sha(design.packed([SALT,'within',r['custom_id']])))
                blocks.append((design.sha(design.packed([SALT,'block',block_key])),block))
    rows = [row for _,block in sorted(blocks) for row in block]
    assert len(rows)==len({r['custom_id'] for r in rows})==2304
    assert len(sample)==len(set(sample))==144
    protocol = {**prior,'cases':cases,'seeds':SEEDS,'reading_blocks':sorted(sample),
                'new_scenes':sorted(new_scenes),'reference_scenes':list(references),
                'prior_design_sha256':prior_lock['input_jsonl_sha256']}
    requests = b''.join(design.packed(row)+b'\n' for row in rows)
    encoded = serialize(protocol)
    bound = sum(.2*(64+sum(len(m['content'].encode()) for m in row['body']['messages']))
                +.8*row['body']['max_completion_tokens'] for row in rows)/1e6
    assert bound < 2
    lock = dict(requests=len(rows),input_jsonl_bytes=len(requests),input_jsonl_sha256=design.sha(requests),
                protocol_sha256=design.sha(encoded),plan_sha256=design.sha((HERE/'plan.md').read_bytes()),
                features_sha256=design.sha((design.HERE/'features.py').read_bytes()),
                historical_listed_cost_bound_usd=bound)
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    lock_bytes(RUN/'requests.jsonl',requests)
    lock_bytes(HERE/'protocol.json',encoded)
    lock_bytes(HERE/'design-lock.json',serialize(lock))
    print(json.dumps(lock,indent=2))


if __name__ == '__main__':
    main()
