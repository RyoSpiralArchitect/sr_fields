"""Freeze an exact prompt replay with new seeds."""
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT/'.runs'/HERE.name
PREVIOUS = HERE.parent/'dialogue-action'
sys.path.insert(0, str(HERE.parent/'english-powerset'))
import design

SEEDS = [1409,1613,1823,2029,2237,2441,2657,2861,3067,3271,3469,3673]
SALT = 'dialogue-action-fresh-seeds'
FEATURES = '../english-powerset/features.py'


def formatted(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()


def write_locked(path, data):
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f'{path.name} differs from the frozen bytes')
        return
    with path.open('xb') as handle:
        path.chmod(0o600)
        handle.write(data)


def main():
    prior = design.read(PREVIOUS/'protocol.json')
    prior_lock = design.read(PREVIOUS/'design-lock.json')
    historical = (ROOT/'.runs/dialogue-action/requests.jsonl').read_bytes()
    assert design.sha(historical) == prior_lock['input_jsonl_sha256']
    assert design.sha((PREVIOUS/'protocol.json').read_bytes()) == prior_lock['protocol_sha256']
    assert not set(prior['seeds']) & set(SEEDS)

    selected_seed = prior['seeds'][0]
    index = {row['custom_id'].rsplit('-s',1)[0]:row for row in map(json.loads,historical.splitlines())
             if row['body']['seed'] == selected_seed}
    assert len(index) == 96
    cells = list(itertools.product(('deadline','guitar'),range(2),range(3),prior['masks']))
    cells.sort(key=lambda c: design.sha(design.packed([SALT,'reading',*c])))
    sample, blocks = [], []
    for i,(scene,opening,pair,mask) in enumerate(cells):
        group = f'{scene}-a{opening}-p{pair}'
        for j,seed in enumerate(SEEDS):
            key = f'{group}-{design.slot_id(mask,seed)}'
            if j//3 == i%4:
                sample.append(key)
            block = []
            for family in ('talk','help'):
                base = f'{group}-{family}-m{mask:03x}'
                source = index[base]
                block.append({**source, 'custom_id':f'{base}-s{seed}',
                              'body':{**source['body'],'seed':seed}})
            block.sort(key=lambda r:design.sha(design.packed([SALT,'within',r['custom_id']])))
            blocks.append((design.sha(design.packed([SALT,'block',key])),block))
    rows = [row for _,block in sorted(blocks) for row in block]
    assert len(rows) == len({r['custom_id'] for r in rows}) == 1152
    assert len(sample) == len(set(sample)) == 144
    protocol = {**prior,'seeds':SEEDS, 'reading_blocks':sorted(sample),
                'prior_design_sha256':prior_lock['input_jsonl_sha256']}
    data = b''.join(design.packed(row)+b'\n' for row in rows)
    bound = sum(.2*(64+sum(len(m['content'].encode()) for m in row['body']['messages']))
                +.8*row['body']['max_completion_tokens'] for row in rows)/1e6
    assert bound < 1
    encoded = formatted(protocol)
    lock = dict(requests=len(rows), input_jsonl_bytes=len(data), input_jsonl_sha256=design.sha(data),
                protocol_sha256=design.sha(encoded), plan_sha256=design.sha((HERE/'plan.md').read_bytes()),
                features_sha256=design.sha((HERE/FEATURES).read_bytes()), historical_listed_cost_bound_usd=bound)
    RUN.mkdir(mode=0o700,parents=True,exist_ok=True)
    write_locked(RUN/'requests.jsonl', data)
    write_locked(HERE/'protocol.json', encoded)
    write_locked(HERE/'design-lock.json', formatted(lock))
    print(json.dumps(lock,indent=2))


if __name__ == '__main__':
    main()
