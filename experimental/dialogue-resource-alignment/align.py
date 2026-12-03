"""Freeze and run the crossed resource-name and language design."""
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
HOLD = HERE.parent / 'dialogue-choice-hold'
CUE = HERE.parent / 'dialogue-cue-sweep'
RUN = HERE.parents[1] / '.runs' / HERE.name
sys.path.insert(0, str(HOLD))
from study import ACCESS, CHOICES, LANGUAGES, MASKS, connect_journal, ensure_identity, menu, packed, progress, read, run_jobs, sha, write_locked

LOCK = HERE / 'design-lock.json'
PLANNED = 15_360
INPUTS = (HERE / 'protocol.json', HERE / 'anchor-names.json', HERE / 'new-scenes.json', HOLD / 'scenes.json',
          HOLD / 'protocol.json', CUE / 'protocol.json')


def inputs():
    protocol, anchor_names, fresh, earlier, hold, cue = (read(path) for path in INPUTS)
    if len(earlier) != 10 or set(anchor_names) != set(earlier) or len(fresh) != 10 or earlier.keys() & fresh.keys():
        raise ValueError('Expected ten aligned prior scenes and ten distinct new scenes')
    if len(protocol['seeds']) != 2 or len(set(protocol['seeds'])) != 2 or set(protocol['seeds']) & set(hold['seeds']):
        raise ValueError('Expected two distinct new requested seeds')
    if set(cue['models']) != {'mini', 'luna'} or protocol['temperature'] != [0.0, 0.8, 1.2]:
        raise ValueError('Unexpected model or temperature support')
    if not set(protocol['temperature']) <= set(cue['temperature']):
        raise ValueError('All selected temperatures must be covered by the earlier probes')
    anchors = {key: {lang: {**{k: scene[lang][k] for k in ('setup', 'route_1', 'route_2')},
                             **anchor_names[key][lang]} for lang in LANGUAGES}
               for key, scene in earlier.items()}
    cohorts = {'earlier': anchors, 'new': fresh}
    for scenes in cohorts.values():
        for key, scene in scenes.items():
            if set(scene) != set(LANGUAGES):
                raise ValueError(f'Missing a dialogue language in {key}')
            for lang, lines in scene.items():
                if set(lines) != {'setup', 'names', 'prep', 'route_1', 'route_2'}:
                    raise ValueError(f'Unexpected scene fields in {key}/{lang}')
                names = lines['names']
                if len(names) != 2 or len(set(names)) != 2 or any(not s.strip() or '\n' in s for s in names):
                    raise ValueError(f'Expected two distinct names in {key}/{lang}')
                if lines['prep'].count('{resource}') != 1:
                    raise ValueError(f'Expected one resource slot in {key}/{lang}')
    return protocol, cohorts, hold['messages'], cue


def user_text(scene, terms, frame, access, a_name, b_name, rotation):
    names = scene['names']
    identity = terms['identity'].format(name_0=names[0], name_1=names[1])
    availability = terms[access].format(resource=names[a_name])
    a = ' '.join((scene['setup'], identity, availability, frame['both']))
    prep = scene['prep'].format(resource=names[b_name])
    proposals = dict(prep=prep, prep_commit=prep + frame['then'], route_1=scene['route_1'],
                     route_2=scene['route_2'], pause=frame['pause'])
    options = [f'{letter}. {proposals[choice]}' for letter, choice in menu(rotation).items()]
    return '\n'.join((f'A: {a}', f'B: {frame["question"]}', f'A: {frame["hold"]} {frame["request"]}',
                      '', *options, '', frame['format']))


def job_rows(spec):
    protocol, cohorts, messages, cue = spec
    seeds = protocol['seeds']
    base = [(cohort, scene, lang, field_lang, mask, seed)
            for cohort, scenes in cohorts.items()
            for scene, lang, field_lang, mask, seed in product(sorted(scenes), LANGUAGES, LANGUAGES, MASKS, seeds)]
    scene_index = {scene: i for scenes in cohorts.values() for i, scene in enumerate(sorted(scenes))}
    cells = tuple(product(sorted(cue['models']), enumerate(protocol['temperature']), ACCESS, range(2), range(2)))
    for cohort, scene, lang, field_lang, mask, seed in sorted(base, key=lambda x: sha(packed([HERE.name, *x]))):
        block = f'{scene}-u{lang}-f{field_lang}-m{mask}-s{seed}'
        rotation = (scene_index[scene] + seeds.index(seed)) % len(CHOICES)
        field = f'{field_lang}-{mask}'
        terms = protocol['messages'][lang]
        for model, (ti, temp), access, a, b in sorted(cells, key=lambda x: sha(packed([block, *x]))):
            slot = f'{block}-{model}-t{ti}-{access}-a{a}b{b}'
            row = dict(id=slot, cohort=cohort, scene=scene, lang=lang, field_lang=field_lang, mask=mask, seed=seed,
                       rotation=rotation, model=model, temperature=temp, access=access, a_name=a, b_name=b)
            user = user_text(cohorts[cohort][scene][lang], terms, messages[lang], access, a, b, rotation)
            limit = protocol['max_completion_tokens']
            body = dict(model=cue['models'][model], seed=seed, temperature=temp, top_p=1, n=1, store=False,
                        service_tier='default', max_completion_tokens=limit,
                        messages=[dict(role='system', content=cue['instructions'][field]),
                                  dict(role='user', content=user)])
            if model == 'luna':
                body['reasoning_effort'] = 'none'
            max_input = cue['reference_prompt_max'][model][field] + len(user.encode()) + 64
            rates = cue['rates'][model]
            cap = (max_input * max(rates['input'], rates['cache_write']) + limit * rates['output']) / 1e6
            yield row, packed(body), max_input + limit, cap


def inventory(spec):
    digest = sha256()
    costs, counts, rotations = Counter(), Counter(), Counter()
    ids = set()
    for row, body, _, cap in job_rows(spec):
        slot = row['id']
        if slot in ids:
            raise ValueError('Duplicate request slot')
        ids.add(slot)
        digest.update(packed([slot, sha(body)]) + b'\n')
        costs[row['model']] += cap
        counts[row['model'], row['temperature']] += 1
        rotations[row['cohort'], row['rotation']] += 1
    if len(ids) != PLANNED or len(counts) != 6 or set(counts.values()) != {2_560} or set(rotations.values()) != {1_536}:
        raise ValueError('Incomplete or unbalanced request inventory')
    if sum(costs.values()) > spec[0]['budget_usd']:
        raise ValueError(f'Estimated cost ${sum(costs.values()):.3f} exceeds the generation ceiling')
    paths = (*INPUTS, HERE / 'plan.md')
    return dict(requests=len(ids), requests_sha256=digest.hexdigest(), estimated_upper_usd={m: round(c, 8) for m, c in costs.items()},
                file_sha256={str(p.relative_to(HERE.parent)): sha(p.read_bytes()) for p in paths})


def frozen():
    spec = inputs()
    lock = read(LOCK)
    if inventory(spec) != lock:
        raise ValueError('The request inventory or its inputs changed')
    return spec, lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'start', 'status'))
    action = parser.parse_args().action
    if action == 'freeze':
        lock = inventory(inputs())
        write_locked(LOCK, lock)
        print(json.dumps(lock))
        return
    if action == 'status':
        path = RUN / 'generation.sqlite3'
        if not path.exists():
            print(json.dumps(dict(attempts=0, responses={})))
        else:
            with closing(sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True)) as db:
                print(json.dumps(progress(db)))
        return
    spec, lock = frozen()
    protocol, _, _, cue = spec
    jobs = ((r['id'], r['model'], body, n, cap) for r, body, n, cap in job_rows(spec))
    RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(RUN / 'scheduler.sqlite3', timeout=0)) as scheduler:
        scheduler.execute('BEGIN EXCLUSIVE')
        with closing(connect_journal('generation', directory=RUN)) as db:
            ensure_identity(db, lock['requests_sha256'])
            result = run_jobs(db, jobs, protocol['budget_usd'], protocol, cue['rates'], HERE.name, 120)
        if result['attempts'] != lock['requests']:
            raise ValueError('Generation journal does not cover the frozen inventory')


if __name__ == '__main__':
    main()
