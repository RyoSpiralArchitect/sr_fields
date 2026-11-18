"""Create the frozen crossed dialogue design from the earlier study."""
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / '.runs' / HERE.name
sys.path.insert(0, str(HERE.parent / 'english-powerset'))
# The parent module supplies serialization, hashing and the historical request generator.
spec = importlib.util.spec_from_file_location('powerset_design', Path(sys.path[0]) / 'design.py')
parent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)

def prepare():
    old = parent.read(HERE.parent / 'text-diversity/protocol.json')
    anchors = {name: old['cases'][key]['input'].splitlines()
               for name, key in [('deadline', 'requested-help-00-0'), ('guitar', 'requested-help-04-0')]}
    wording = {
        'deadline': [
            'Several of my tasks are still unfinished, and the deadline is tomorrow.',
            'I have until tomorrow, and there are still several tasks I need to finish.',
            'Tomorrow is the deadline, but I still have a few tasks left to complete.',
        ],
        'guitar': [
            'I want to learn to play the guitar, but I keep delaying practice.',
            'Learning guitar is something I want to do, yet I keep putting practice off.',
            'I would like to learn guitar, but I keep postponing my practice sessions.',
        ],
    }
    b_lines = [anchors['deadline'][1], 'B: How can I help right now?', 'B: I hear you.']
    cases = {}
    for scene, anchor in anchors.items():
        for a, opening in enumerate([anchor[0], *['A: ' + line for line in wording[scene]]]):
            for b, middle in enumerate(b_lines):
                for intent in range(2):
                    historical = old['cases'][f'requested-help-{0 if scene=="deadline" else 4:02}-{intent}']['input']
                    final = historical.splitlines()
                    prompt = '\n'.join([opening, middle, *final[2:]])
                    if a == b == 0:
                        assert prompt == historical
                    cases[f'{scene}-a{a}-b{b}-i{intent}'] = dict(
                        scene=scene, a=a, b=b, intent=intent, input=prompt)
    protocol = dict(model=old['model'], seeds=old['seeds'], masks=old['masks'], cases=cases)
    historical_rows = list(parent.design())
    old_lock = parent.read(HERE.parent / 'english-powerset/design-lock.json')
    assert parent.sha(b''.join(parent.packed(row)+b'\n' for row in historical_rows)) == old_lock['input_jsonl_sha256']
    blocks = []
    estimated_input = 0
    for row in historical_rows:
        mask = int(row['custom_id'].split('-')[0][1:], 16)
        if mask not in protocol['masks']:
            continue
        assert row['body']['model'] == protocol['model'] and row['body']['max_completion_tokens'] == 64
        for a in range(4):
            for b in range(3):
                block_key = f'{row["custom_id"]}-a{a}-b{b}'
                keys = [f'{scene}-a{a}-b{b}-i{intent}' for scene in anchors for intent in range(2)]
                keys.sort(key=lambda k: parent.sha((block_key+k).encode()))
                block = []
                for key in keys:
                    messages = [row['body']['messages'][0], {'role':'user','content':cases[key]['input']}]
                    estimated_input += sum(len(m['content'].encode()) for m in messages)+64
                    block.append({**row, 'custom_id': key+'-'+row['custom_id'], 'body':{**row['body'], 'messages':messages}})
                blocks.append((parent.sha(('dialogue-wording'+block_key).encode()), block))
    rows = [row for _, block in sorted(blocks) for row in block]
    assert len(rows) == len({r['custom_id'] for r in rows}) == 4608
    assert len({c['input'] for c in cases.values()}) == 48
    data = b''.join(parent.packed(row)+b'\n' for row in rows)
    ceiling = (estimated_input*.20+len(rows)*64*.80)/1e6
    assert ceiling < 6
    RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = RUN/'requests.jsonl'
    if path.exists():
        assert path.read_bytes() == data
    else:
        fd = path.open('xb')
        path.chmod(0o600)
        with fd:
            fd.write(data)
    for name, value in [('protocol.json', protocol), ('design-lock.json', {
        'requests':len(rows), 'input_jsonl_bytes':len(data), 'input_jsonl_sha256':parent.sha(data),
        'protocol_sha256':parent.sha((json.dumps(protocol, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()),
        'plan_sha256':parent.sha((HERE/'README.md').read_bytes()),
        'features_sha256':parent.sha((HERE.parent/'english-powerset/features.py').read_bytes()),
        'listed_cost_bound_usd':ceiling})]:
        dest = HERE/name
        if dest.exists():
            assert parent.read(dest) == value
        else:
            parent.write_once(dest,value)
    print(json.dumps({'cases':len(cases),'requests':len(rows),'bytes':len(data),'cost_bound':ceiling}))

if __name__ == '__main__':
    prepare()
