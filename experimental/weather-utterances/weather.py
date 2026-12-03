"""Freeze and run matched responses to the twelve supplied Japanese utterances."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1] / '.runs' / HERE.name
PRIOR = HERE.parent / 'dialogue-cue-sweep'
FIELDS = HERE.parent / 'english-powerset' / 'protocol.json'
sys.path.insert(0, str(PRIOR))
from prepare import compile_prompt, packed, read, sha, write_locked
from report import read_journal
from run import connect_journal, ensure_identity, meter, progress, run_jobs

LOCK = HERE / 'design-lock.json'
INPUTS = (HERE / 'protocol.json', HERE / 'utterances.txt', HERE / 'plan.md', HERE / 'reading-rubric.md', HERE / 'features.json',
          PRIOR / 'protocol.json', FIELDS)
PLANNED = 73_728
ALL_FIELDS = (1 << 12) - 1


def keyed(*args):
    return sha(packed([HERE.name, *args]))


def masks_for(columns):
    if len(columns) != 12 or len(set(columns)) != 12 or any(not 0 < c < 64 or c.bit_count() % 2 != 1 for c in columns):
        raise ValueError('The design needs twelve distinct odd-parity columns')
    masks = sorted(sum(((i & c).bit_count() % 2) << j for j, c in enumerate(columns)) for i in range(64))
    if len(set(masks)) != 64 or masks[0] != 0 or masks[-1] != ALL_FIELDS:
        raise ValueError('Expected 64 distinct masks including both endpoints')
    for strength in (1, 2, 3):
        for indices in combinations(range(12), strength):
            counts = Counter(tuple((m >> i) & 1 for i in indices) for m in masks)
            if len(counts) != 2 ** strength or set(counts.values()) != {64 // 2 ** strength}:
                raise ValueError('Field balance failed')
    return masks


def inputs():
    protocol = read(INPUTS[0])
    prior = read(PRIOR / 'protocol.json')
    texts = INPUTS[1].read_text(encoding='utf-8').splitlines()
    cases = dict(zip(protocol['utterance_ids'], texts, strict=True))
    if len(cases) != 12 or len(set(cases.values())) != 12 or any(not t or t.strip() != t for t in cases.values()):
        raise ValueError('The design requires the twelve exact, unique user lines')
    if len(set(protocol['seeds'])) != 12 or protocol['preflight_seed'] in protocol['seeds']:
        raise ValueError('Expected twelve distinct generation seeds and a separate preflight seed')
    models, rates = prior['models'], prior['rates']
    if set(models) != {'mini', 'luna'} or protocol['temperature'] != prior['temperature']:
        raise ValueError('The two previously verified models and their four temperatures must be retained')
    fields = read(FIELDS)['fields_in_bit_order']
    masks = masks_for(protocol['mask_columns'])
    instructions = {}
    for mask in masks:
        active = [f for i, f in enumerate(fields) if mask & (1 << i)]
        instructions[mask] = compile_prompt('custom', 'structured' if active else 'baseline',
                                            language='ja', field_ids=active)['instructions']
    if any(instructions[m] != prior['instructions'][f'ja-{m:03x}'] for m in (0, ALL_FIELDS)):
        raise ValueError('The shared and all-on public instructions changed')
    if len(set(instructions.values())) != 64:
        raise ValueError('Compiled masks are not distinct')
    return protocol, cases, models, rates, fields, instructions


def request(model, temp, seed, instruction, utterance, limit):
    body = dict(model=model, temperature=temp, seed=seed, top_p=1, n=1, store=False,
                service_tier='default', max_completion_tokens=limit,
                messages=[dict(role='system', content=instruction), dict(role='user', content=utterance)])
    if model == 'gpt-6-luna':
        body['reasoning_effort'] = 'none'
    return packed(body)


def job_cost(tokens, limit, rates):
    return (tokens * max(rates['input'], rates['cache_write']) + limit * rates['output']) / 1e6


def preflight(spec):
    protocol, cases, models, rates, _, instructions = spec
    longest = max(cases.values(), key=lambda text: len(text.encode()))
    limit = protocol['max_completion_tokens']
    for i, (mask, system) in enumerate(instructions.items()):
        temp_index = i % len(protocol['temperature'])
        temp = protocol['temperature'][temp_index]
        for model, snapshot in sorted(models.items()):
            tokens = len(system.encode()) + len(longest.encode()) + 64
            body = request(snapshot, temp, protocol['preflight_seed'], system, longest, limit)
            yield f'{model}-m{mask:03x}-t{temp_index}', model, body, tokens + limit, job_cost(tokens, limit, rates[model])


def preflight_record(spec):
    protocol, cases, models, rates, _, instructions = spec
    jobs = list(preflight(spec))
    identity = sha(packed([(slot, sha(body)) for slot, _, body, _, _ in jobs]))
    receipts = read_journal('preflight', identity, directory=RUN)
    if set(receipts) != {j[0] for j in jobs}:
        raise ValueError('Preflight has unattempted slots')
    observed = set()
    estimates = {m: {} for m in models}
    counts, cost = Counter(), Counter()
    digest = sha256()
    extra = max(len(t.encode()) for t in cases.values()) + 64
    for slot, model, body, n, _ in jobs:
        _, mask, temp = slot.split('-')
        item = receipts[slot]
        raw = item['body']
        if item['request_sha256'] != sha(body) or item['model'] != model:
            raise ValueError('Preflight receipt mismatch')
        digest.update(packed([slot, item['http'], item['error'], sha(raw) if raw else None]) + b'\n')
        measured = meter(raw, rates[model])
        if measured:
            cost[model] += measured[1]
        status = item['error'] or f'http_{item["http"]}'
        bound = n - protocol['max_completion_tokens']
        if item['http'] == 200 and measured:
            data = json.loads(raw)
            if data.get('model') != models[model] or data.get('service_tier') != 'default':
                raise ValueError('Preflight returned a different model or tier')
            if model == 'luna' and measured[0]['reasoning']:
                raise ValueError('Luna preflight returned reasoning tokens')
            bound = measured[0]['input'] + extra
            observed.add((model, int(temp[1:])))
            status = 'metered'
        estimates[model][mask[1:]] = bound
        counts[status] += 1
    if len(observed) != 2 * len(protocol['temperature']):
        raise ValueError('At least one model and temperature lacks successful preflight coverage')
    return dict(requests=len(jobs), request_inventory_sha256=identity, receipts_sha256=digest.hexdigest(),
                counts=dict(counts), estimated_usd={m: round(c, 8) for m, c in cost.items()}, token_envelope=estimates)


def slot_jobs(spec, envelope):
    protocol, cases, models, rates, _, instructions = spec
    conditions = tuple(product(cases, sorted(models), enumerate(protocol['temperature'])))
    limit = protocol['max_completion_tokens']
    blocks = sorted(product(instructions, protocol['seeds']), key=lambda x: keyed('block', *x))
    for mask, seed in blocks:
        key = f'{mask:03x}'
        for case, model, (ti, temp) in sorted(conditions, key=lambda x: keyed('cell', mask, seed, *x)):
            id_ = f'{case}-m{key}-s{seed}-{model}-t{ti}'
            row = dict(id=id_, case=case, mask=key, seed=seed, model=model, temperature=temp)
            body = request(models[model], temp, seed, instructions[mask], cases[case], limit)
            upper = envelope[model][key]
            yield row, body, upper + limit, job_cost(upper, limit, rates[model])


def inventory(spec, calibration):
    protocol, _, _, _, _, instructions = spec
    envelope = calibration['token_envelope']
    costs, counts, digest = Counter(), Counter(), sha256()
    ids = set()
    for row, raw, _, cap in slot_jobs(spec, envelope):
        slot = row['id']
        if slot in ids:
            raise ValueError('Duplicate generation slot')
        ids.add(slot)
        model = row['model']
        digest.update(packed([slot, sha(raw)]) + b'\n')
        costs[model] += cap
        counts[model] += 1
    if len(ids) != PLANNED or set(counts.values()) != {PLANNED // 2}:
        raise ValueError('Unexpected generation inventory size')
    if sum(costs.values()) > protocol['generation_budget_usd']:
        raise ValueError(f'Estimated full allowance ${sum(costs.values()):.2f} exceeds the generation ceiling')
    middle = min((m for m in instructions if m.bit_count() == 6), key=lambda m: keyed('reading-mask', m))
    seeds = sorted(protocol['seeds'], key=lambda s: keyed('reading-seed', s))[:6]
    return dict(requests=len(ids), requests_sha256=digest.hexdigest(), estimated_upper_usd={m: round(c, 8) for m, c in costs.items()},
                preflight=calibration, reading_masks=sorted(f'{m:03x}' for m in (0, middle, middle ^ ALL_FIELDS, ALL_FIELDS)),
                reading_seeds=sorted(seeds), file_sha256={str(p.relative_to(HERE.parent)): sha(p.read_bytes()) for p in INPUTS},
                instructions_sha256={f'{m:03x}': sha(s.encode()) for m, s in instructions.items()})


def frozen():
    spec, lock = inputs(), read(LOCK)
    if inventory(spec, lock['preflight']) != lock:
        raise ValueError('The inputs or generation inventory differ from the frozen design')
    return spec, lock


def execute(label, jobs, identity, budget, protocol, rates, workers, planned, *, network_failure_limit=None, directory=RUN):
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with closing(sqlite3.connect(directory / f'{label}-scheduler.sqlite3', timeout=0)) as scheduler:
        scheduler.execute('BEGIN EXCLUSIVE')
        with closing(connect_journal(label, directory=directory)) as db:
            ensure_identity(db, identity)
            state = run_jobs(db, jobs, budget, protocol, rates, label, workers, network_failure_limit=network_failure_limit)
    if state['attempts'] != planned:
        raise ValueError('Journal does not cover the frozen request inventory')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('preflight', 'freeze', 'start', 'status'))
    parser.add_argument('--workers', type=int, default=96)
    parser.add_argument('--requests-per-second', type=int, default=55)
    args = parser.parse_args()
    action = args.action
    if action == 'status':
        path = RUN / 'generation.sqlite3'
        if not path.exists():
            print(json.dumps(dict(attempts=0, responses={})))
        else:
            with closing(sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True)) as db:
                print(json.dumps(progress(db)))
        return
    if action in ('preflight', 'freeze'):
        spec = inputs()
        protocol, _, _, rates, _, _ = spec
        if action == 'freeze':
            lock = inventory(spec, preflight_record(spec))
            write_locked(LOCK, lock)
            print(json.dumps({k:lock[k] for k in ('requests', 'estimated_upper_usd', 'reading_masks', 'reading_seeds')}))
            return
        jobs = list(preflight(spec))
        if sum(j[4] for j in jobs) > protocol['preflight_budget_usd']:
            raise ValueError('Preflight would exceed its allowance')
        digest = sha(packed([(slot, sha(raw)) for slot, _, raw, _, _ in jobs]))
        execute('preflight', jobs, digest, protocol['preflight_budget_usd'], protocol, rates, 32, len(jobs))
        return
    spec, lock = frozen()
    if not (1 <= args.workers <= 96 and 1 <= args.requests_per_second <= spec[0]['requests_per_second']):
        raise ValueError('Generation dispatch settings exceed the calibrated envelope')
    pacing = dict(spec[0], requests_per_second=args.requests_per_second)
    jobs = ((r['id'], r['model'], raw, n, cap) for r, raw, n, cap in slot_jobs(spec, lock['preflight']['token_envelope']))
    execute('generation', jobs, lock['requests_sha256'], spec[0]['generation_budget_usd'],
            pacing, spec[3], args.workers, lock['requests'], network_failure_limit=12)


if __name__ == '__main__':
    main()
