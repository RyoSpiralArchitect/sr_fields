"""Freeze and run a bilingual test of choice and feasible preparation."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / '.runs' / HERE.name
PREVIOUS = HERE.parent / 'dialogue-cue-sweep'
sys.path.insert(0, str(PREVIOUS))
from prepare import packed, read, sha, write_locked
from run import connect_journal, ensure_identity, progress, run_jobs

LETTERS = 'ABCDE'
CHOICES = ('prep', 'prep_commit', 'route_1', 'route_2', 'pause')
LANGUAGES = ('en', 'ja')
MASKS = ('000', 'fff')
STANCES = ('neutral', 'hold', 'delegate')
ACCESS = ('ready', 'blocked')
PLANNED = 5760
LOCK = HERE / 'design-lock.json'
INPUTS = (HERE / 'plan.md', HERE / 'protocol.json', HERE / 'scenes.json', PREVIOUS / 'protocol.json')


def inputs():
    protocol, scenes, previous = (read(path) for path in INPUTS[1:])
    if len(scenes) != 10 or len(set(protocol['seeds'])) != 3:
        raise ValueError('Expected ten scenes and three requested seeds')
    if set(previous['models']) != {'mini', 'luna'} or previous['temperature'] != [0.0, 0.4, 0.8, 1.2]:
        raise ValueError('The cue-sweep model and temperature settings changed')
    for name, scene in scenes.items():
        if set(scene) != set(LANGUAGES):
            raise ValueError(f'Missing a dialogue language for {name}')
        for lines in scene.values():
            if set(lines) != {'setup', 'resource', 'prep', 'route_1', 'route_2'}:
                raise ValueError(f'Incomplete scene {name}')
            if any(not v.strip() or '\n' in v for v in lines.values()) or len(set(lines.values())) != len(lines):
                raise ValueError(f'Empty, multiline, or duplicate content for {name}')
    return protocol, scenes, previous


def menu(rotation):
    ordered = CHOICES[rotation:] + CHOICES[:rotation]
    return dict(zip(LETTERS, ordered, strict=True))


def user_text(scene, lines, stance, access, rotation):
    candidates = {c: scene[c] for c in ('prep', 'route_1', 'route_2')}
    candidates['prep_commit'] = scene['prep'] + lines['then']
    candidates['pause'] = lines['pause']
    a = ' '.join([scene['setup'], lines[access].format(resource=scene['resource']), lines['both']])
    close = ' '.join(s for s in (lines[stance], lines['request']) if s)
    options = [f'{letter}. {candidates[choice]}' for letter, choice in menu(rotation).items()]
    return '\n'.join([f'A: {a}', f'B: {lines["question"]}', f'A: {close}', '', *options, '', lines['format']])


def job_rows(protocol, scenes, previous):
    scene_order = {scene: i for i, scene in enumerate(sorted(scenes))}
    seeds = protocol['seeds']
    blocks = product(sorted(scenes), LANGUAGES, MASKS, seeds)
    settings = tuple(product(sorted(previous['models']), enumerate(previous['temperature']), STANCES, ACCESS))
    for scene, lang, mask, seed in sorted(blocks, key=lambda b: sha(packed([HERE.name, *b]))):
        block = f'{scene}-{lang}-m{mask}-s{seed}'
        rotation = (scene_order[scene] + seeds.index(seed)) % len(CHOICES)
        for model, (ti, temp), stance, access in sorted(settings, key=lambda s: sha(packed([block, *s]))):
            slot = f'{block}-{model}-t{ti}-{stance}-{access}'
            row = dict(id=slot, scene=scene, lang=lang, mask=mask, seed=seed, rotation=rotation,
                       model=model, temperature=temp, stance=stance, access=access)
            field = f'{lang}-{mask}'
            user = user_text(scenes[scene][lang], protocol['messages'][lang], stance, access, rotation)
            request = dict(model=previous['models'][model], seed=seed, temperature=temp, top_p=1, n=1, store=False,
                           service_tier='default', max_completion_tokens=protocol['max_completion_tokens'],
                           messages=[dict(role='system', content=previous['instructions'][field]),
                                     dict(role='user', content=user)])
            if model == 'luna':
                request['reasoning_effort'] = 'none'
            max_input = previous['reference_prompt_max'][model][field] + len(user.encode()) + 64
            max_output = protocol['max_completion_tokens']
            rates = previous['rates'][model]
            cost = (max_input * max(rates['input'], rates['cache_write']) + max_output * rates['output']) / 1e6
            yield row, packed(request), max_input + max_output, cost


def inventory(protocol, scenes, previous):
    digest, costs, counts, rotations = sha256(), Counter(), Counter(), Counter()
    ids = set()
    for row, body, _, cost in job_rows(protocol, scenes, previous):
        key, model = row['id'], row['model']
        if key in ids:
            raise ValueError('Duplicate request slot')
        ids.add(key)
        digest.update(packed([key, sha(body)]) + b'\n')
        costs[model] += cost
        counts[model] += 1
        rotations[row['rotation']] += 1
    if len(ids) != PLANNED or set(counts.values()) != {PLANNED // 2} or set(rotations.values()) != {PLANNED // 5}:
        raise ValueError('Unbalanced or incomplete inventory')
    if sum(costs.values()) > protocol['budget_usd']:
        raise ValueError(f'Full-run allowance ${sum(costs.values()):.3f} exceeds the frozen budget')
    return dict(requests=len(ids), requests_sha256=digest.hexdigest(), model_counts=dict(counts),
                rotation_counts={str(k): n for k, n in rotations.items()},
                estimated_upper_usd={k: round(n, 8) for k, n in costs.items()},
                file_sha256={str(path.relative_to(HERE.parent)): sha(path.read_bytes()) for path in INPUTS})


def frozen():
    spec = inputs()
    lock = read(LOCK)
    if inventory(*spec) != lock:
        raise ValueError('Input or request inventory differs from the frozen design')
    return spec, lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'start', 'status'))
    args = parser.parse_args()
    if args.action == 'freeze':
        lock = inventory(*inputs())
        write_locked(LOCK, lock)
        print(json.dumps(lock))
        return
    spec, lock = frozen()
    protocol, _, previous = spec
    if args.action == 'status':
        path = RUN / 'generation.sqlite3'
        if not path.exists():
            print(json.dumps(dict(attempts=0, responses={})))
            return
        with closing(sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True)) as db:
            print(json.dumps(progress(db)))
        return
    RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
    jobs = ((r['id'], r['model'], b, n, cap) for r, b, n, cap in job_rows(*spec))
    with closing(sqlite3.connect(RUN / 'scheduler.sqlite3', timeout=0)) as scheduler:
        scheduler.execute('BEGIN EXCLUSIVE')
        with closing(connect_journal('generation', directory=RUN)) as db:
            ensure_identity(db, lock['requests_sha256'])
            result = run_jobs(db, jobs, protocol['budget_usd'], protocol, previous['rates'], HERE.name, 64)
        if result['attempts'] != lock['requests']:
            raise ValueError('The receipt journal does not cover all planned slots')


if __name__ == '__main__':
    main()
