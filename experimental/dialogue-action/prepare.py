"""Prepare the crossed questions and freeze the analysis plan."""
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / '.runs' / HERE.name
sys.path.insert(0, str(HERE.parent / 'english-powerset'))
import design

QUESTIONS = (
    ('What would you like to talk about right now?', 'What would you like help with right now?'),
    ('Which part would you like to talk through first?', 'Which part would you like help with first?'),
    ('What part of this would you like to discuss?', 'What part of this would you like some help with?'),
)


def write_locked(path, data):
    if path.exists():
        assert path.read_bytes() == data, f'{path.name} no longer matches the design'
        return
    with path.open('xb') as handle:
        path.chmod(0o600)
        handle.write(data)


def main():
    prior = design.read(HERE.parent / 'dialogue-wording/protocol.json')
    cases = {}
    for scene, opening, pair in itertools.product(('guitar', 'deadline'), range(2), range(3)):
        original = prior['cases'][f'{scene}-a{opening}-b0-i1']['input'].splitlines()
        assert len(original) == 4 and original[2] == 'A: Please suggest one concrete next step I could take now.'
        for family, question in zip(('talk', 'help'), QUESTIONS[pair]):
            text = '\n'.join([original[0], 'B: '+question, *original[2:]])
            cases[f'{scene}-a{opening}-p{pair}-{family}'] = dict(scene=scene, opening=opening,
                                                              pair=pair, family=family, input=text)
    assert len(cases) == len({r['input'] for r in cases.values()}) == 24
    masks = [0, 1, 2, 3]
    blocks = []
    historical = list(design.design())
    old_hash = design.read(design.HERE/'design-lock.json')['input_jsonl_sha256']
    assert design.sha(b''.join(design.packed(row)+b'\n' for row in historical)) == old_hash
    for row in historical:
        slot = row['custom_id']
        if int(slot.split('-')[0][1:], 16) not in masks:
            continue
        for scene, opening, pair in itertools.product(('guitar', 'deadline'), range(2), range(3)):
            group = f'{scene}-a{opening}-p{pair}'
            key = 'dialogue-action-v1-'+group+'-'+slot
            families = sorted(('talk', 'help'), key=lambda f: design.sha((key+f).encode()))
            block = []
            for family in families:
                case = group+'-'+family
                body = {**row['body'], 'messages':[row['body']['messages'][0],
                        {'role':'user', 'content':cases[case]['input']}]}
                assert body['model'] == prior['model'] and body['max_completion_tokens'] == 64
                block.append({**row,'body':body,'custom_id':case+'-'+slot})
            blocks.append((design.sha(key.encode()), block))
    rows = [row for _, block in sorted(blocks) for row in block]
    assert len(rows) == len({r['custom_id'] for r in rows}) == 288
    data = b''.join(design.packed(row)+b'\n' for row in rows)
    protocol = dict(model=prior['model'], masks=masks, seeds=prior['seeds'], cases=cases,
                    historical_input_sha256=old_hash)
    serialized = (json.dumps(protocol,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    ceiling = (sum(sum(len(m['content'].encode()) for m in r['body']['messages'])+64
                   for r in rows)*.20+len(rows)*64*.80)/1e6
    assert ceiling < 1
    lock = dict(requests=len(rows), input_jsonl_bytes=len(data), input_jsonl_sha256=design.sha(data),
                protocol_sha256=design.sha(serialized), plan_sha256=design.sha((HERE/'plan.md').read_bytes()),
                features_sha256=design.sha((design.HERE/'features.py').read_bytes()),
                historical_listed_cost_bound_usd=ceiling)
    RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
    write_locked(RUN/'requests.jsonl',data)
    write_locked(HERE/'protocol.json',serialized)
    write_locked(HERE/'design-lock.json',(json.dumps(lock,sort_keys=True,indent=2)+'\n').encode())
    print(json.dumps(lock,indent=2))


if __name__ == '__main__':
    main()
