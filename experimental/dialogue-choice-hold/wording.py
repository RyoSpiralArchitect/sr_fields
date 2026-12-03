"""Run the paired availability wording check at the reference temperature."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import HERE, RUN, connect_journal, ensure_identity, frozen, job_rows, packed, read, run_jobs, sha, write_locked
from score import PREPARATION, RESULTS, csv_bytes, read_receipts, read_slots

PROTOCOL = HERE / 'wording-protocol.json'
PLAN = HERE / 'wording-plan.md'
LOCK = HERE / 'wording-lock.json'


def wording_jobs(spec, wording):
    protocol, scenes, previous = spec
    previous = dict(previous, temperature=[wording['temperature']])
    protocol = dict(protocol, seeds=wording['seeds'])
    explicit = dict(protocol, messages={lang: dict(lines, blocked=wording['explicit'][lang])
                                         for lang, lines in protocol['messages'].items()})
    for original, changed in zip(job_rows(protocol, scenes, previous), job_rows(explicit, scenes, previous), strict=True):
        row = original[0]
        if row['stance'] != 'hold' or row['access'] != 'blocked':
            continue
        variants = [('original', original), ('explicit', changed)]
        for variant, (cell, body, n, cap) in sorted(variants, key=lambda x: sha(packed([row['id'], x[0]]))):
            yield dict(cell, id=cell['id'] + '-' + variant, wording=variant), body, n, cap


def design(spec, primary_lock, wording):
    original_seeds = set(spec[0]['seeds'])
    seeds = set(wording['seeds'])
    if len(seeds) != 3 or original_seeds & seeds:
        raise ValueError('The follow-up needs three new requested seeds')
    jobs = list(wording_jobs(spec, wording))
    counts, costs, digest = Counter(), Counter(), sha256()
    for row, body, _, cap in jobs:
        counts[row['model'], row['lang'], row['wording']] += 1
        costs[row['model']] += cap
        digest.update(packed([row['id'], sha(body)]) + b'\n')
    if len(jobs) != 480 or len({r['id'] for r, _, _, _ in jobs}) != 480 or set(counts.values()) != {60}:
        raise ValueError('The availability wording test must contain 480 balanced slots')
    if sum(costs.values()) > wording['budget_usd']:
        raise ValueError('The estimated wording check exceeds its generation allowance')
    lock = dict(requests=len(jobs), requests_sha256=digest.hexdigest(),
                primary_sha256=sha(packed(primary_lock)), protocol_sha256=sha(PROTOCOL.read_bytes()),
                plan_sha256=sha(PLAN.read_bytes()), estimated_upper_usd={m: round(cost, 8) for m, cost in costs.items()})
    return jobs, lock


def paired(rows):
    blocks = defaultdict(dict)
    for r in rows:
        key = tuple(r[k] for k in ('scene', 'lang', 'mask', 'model', 'seed', 'rotation'))
        if r['wording'] in blocks[key]:
            raise ValueError('Duplicate availability phrasing for one matched block')
        blocks[key][r['wording']] = r['choice']
    if len(blocks) != 240 or any(set(g) != {'original', 'explicit'} for g in blocks.values()):
        raise ValueError('Expected 240 pairs')
    groups = defaultdict(list)
    for (scene, lang, mask, model, _, _), choices in blocks.items():
        for view, label in (('overall', 'all'), ('language', lang), ('language-field', f'{lang}-{mask}'),
                            ('scene-language', f'{scene}-{lang}')):
            groups[view, label, model].append((choices['original'], choices['explicit']))
    table = []
    for (view, label, model), values in sorted(groups.items()):
        valid = [(o, e) for o, e in values if o and e]
        counts = Counter((o in PREPARATION, e in PREPARATION) for o, e in valid)
        table.append(dict(view=view, label=label, model=model, planned=len(values), matched=len(valid),
                          original_prep=counts[True, True] + counts[True, False],
                          explicit_prep=counts[True, True] + counts[False, True],
                          original_only=counts[True, False], explicit_only=counts[False, True],
                          both=counts[True, True], neither=counts[False, False],
                          original_pause=sum(o == 'pause' for o, _ in valid), explicit_pause=sum(e == 'pause' for _, e in valid)))
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'start', 'score', 'verify', 'verify-receipts'))
    action = parser.parse_args().action
    spec, primary_lock = frozen()
    wording = read(PROTOCOL)
    jobs, lock = design(spec, primary_lock, wording)
    if action == 'freeze':
        write_locked(LOCK, lock)
        print(json.dumps(lock))
        return
    if read(LOCK) != lock:
        raise ValueError('The availability wording inventory has changed')
    if action == 'start':
        RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
        with closing(sqlite3.connect(RUN / 'wording-scheduler.sqlite3', timeout=0)) as scheduler:
            scheduler.execute('BEGIN EXCLUSIVE')
            with closing(connect_journal('wording', directory=RUN)) as db:
                ensure_identity(db, lock['requests_sha256'])
                result = run_jobs(db, ((r['id'], r['model'], b, n, cap) for r, b, n, cap in jobs),
                                  wording['budget_usd'], spec[0], spec[2]['rates'], 'availability-wording', 32)
            if result['attempts'] != lock['requests']:
                raise ValueError('The wording journal does not cover the frozen inventory')
        return
    outputs = {}
    if action == 'verify':
        rows = read_slots(jobs, RESULTS / 'wording-slots.csv')
        coverage = read(RESULTS / 'wording-coverage.json')
        statuses = defaultdict(Counter)
        for row in rows:
            statuses[row['model']][row['status']] += 1
        if coverage['requests_sha256'] != lock['requests_sha256'] or dict(statuses) != {m: r['status'] for m, r in coverage['models'].items()}:
            raise ValueError('Wording coverage and slots disagree')
    else:
        rows, coverage = read_receipts(jobs, lock, spec[2], journal='wording')
        outputs['wording-coverage.json'] = (json.dumps(coverage, indent=2, sort_keys=True) + '\n').encode()
    outputs['wording-slots.csv'] = csv_bytes(rows)
    outputs['wording-effects.csv'] = csv_bytes(paired(rows))
    if action == 'score':
        RESULTS.mkdir(exist_ok=True)
        for name, data in outputs.items():
            (RESULTS / name).write_bytes(data)
    else:
        for name, data in outputs.items():
            if (RESULTS / name).read_bytes() != data:
                raise ValueError(f'Cannot reproduce {name}')
    print(f'{action}: {len(rows):,} wording slots, {sum(r["status"] == "completed" for r in rows):,} valid choices')


if __name__ == '__main__':
    main()
