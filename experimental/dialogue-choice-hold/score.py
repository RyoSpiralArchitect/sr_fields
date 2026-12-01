"""Decode rotated menus and reproduce choice rates and paired transitions."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from study import CHOICES, HERE, RUN, frozen, job_rows, menu, packed, sha
from run import meter

RESULTS = HERE / 'results'
PREPARATION = {'prep', 'prep_commit'}
COMMITMENT = {'route_1', 'route_2', 'prep_commit'}
PAIRS = (
    ('hold-access', ('hold', 'ready'), ('hold', 'blocked')),
    ('hold-delegate-ready', ('hold', 'ready'), ('delegate', 'ready')),
    ('hold-delegate-blocked', ('hold', 'blocked'), ('delegate', 'blocked')),
)
META = ('scene', 'lang', 'mask', 'seed', 'rotation', 'model', 'temperature')


def target(stance, access):
    if stance == 'neutral':
        return set()
    if stance == 'hold':
        return {'prep'} if access == 'ready' else {'pause'}
    return COMMITMENT if access == 'ready' else COMMITMENT - PREPARATION


def decode(receipt, row, model):
    if receipt['error'] or receipt['http'] is None:
        return receipt['error'] or 'unsealed', ''
    if receipt['http'] != 200:
        return f'http_{receipt["http"]}', ''
    try:
        data = json.loads(receipt['body'])
        if data['model'] != model:
            return 'model_mismatch', ''
        if data['service_tier'] != 'default':
            return 'tier_mismatch', ''
        details = data['usage'].get('completion_tokens_details') or {}
        if row['model'] == 'luna' and details.get('reasoning_tokens', 0):
            return 'reasoning_mismatch', ''
        choice, = data['choices']
        if choice['message'].get('refusal') or choice['finish_reason'] == 'content_filter':
            return 'refusal', ''
        if choice['finish_reason'] == 'length':
            return 'truncated', ''
        if choice['finish_reason'] != 'stop':
            return 'unfinished', ''
        letter = choice['message']['content'].strip()
    except (ValueError, TypeError, KeyError, AttributeError):
        return 'invalid_response', ''
    if letter not in menu(row['rotation']):
        return 'invalid_choice', ''
    return 'completed', letter


def read_receipts(jobs, lock, previous, journal='generation', directory=RUN):
    snapshots, rates = (previous[k] for k in ('models', 'rates'))
    path = directory / f'{journal}.sqlite3'
    with closing(sqlite3.connect(f'{path.as_uri()}?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        meta = db.execute('SELECT value FROM meta WHERE name=?', ('request_inventory_sha256',)).fetchone()
        if meta is None or meta[0] != lock['requests_sha256']:
            raise ValueError('Receipts do not bind to this design')
        receipts = {row['id']: row for row in db.execute('SELECT * FROM attempt')}
    digest = sha256()
    starts, finishes, rows = [], [], []
    usage, costs = defaultdict(Counter), Counter()
    statuses, http, fingerprints = (defaultdict(Counter) for _ in range(3))
    for row, body, _, _ in jobs:
        key, model = row['id'], row['model']
        item = receipts.pop(key, None)
        status, letter = 'unattempted', ''
        if item is not None:
            if item['request_sha256'] != sha(body) or item['model'] != model:
                raise ValueError(f'Receipt belongs to a different request for {key}')
            response = item['body']
            digest.update(packed([key, sha(body), item['http'], item['error'], sha(response) if response else None]) + b'\n')
            status, letter = decode(item, row, snapshots[model])
            http[model][str(item['http'])] += 1
            starts.append(item['started'])
            finishes.append(item['started'] + (item['seconds'] or 0))
            metered = meter(response, rates[model])
            if metered is not None:
                usage[model].update(metered[0])
                costs[model] += metered[1]
                fingerprints[model][json.loads(response).get('system_fingerprint') or 'not_returned'] += 1
        statuses[model][status] += 1
        rows.append(dict(**row, attempted=int(item is not None), status=status, letter=letter,
                         choice=menu(row['rotation']).get(letter, '')))
    if receipts:
        raise ValueError('Receipt journal contains unplanned slots')
    coverage = dict(requests_sha256=lock['requests_sha256'], receipts_sha256=digest.hexdigest(),
                    elapsed_seconds=round(max(finishes) - min(starts), 3) if starts else None,
                    models={m: dict(snapshot=s, status=dict(statuses[m]), http=dict(http[m]), usage=dict(usage[m]),
                                    fingerprints=dict(fingerprints[m]), estimated_usd=round(costs[m], 8))
                            for m, s in snapshots.items()})
    return rows, coverage


def views(scene, lang, mask):
    return (('overall', 'all'), ('language', lang), ('field', mask), ('language-field', f'{lang}-{mask}'),
            ('scene', scene), ('scene-language', f'{scene}-{lang}'))


def strata(key):
    scene, lang, mask, _, _, model, temperature = key
    return ((view, label, model, temperature) for view, label in views(scene, lang, mask))


def tables(rows):
    blocks = defaultdict(dict)
    by_condition = defaultdict(list)
    for r in rows:
        key = tuple(r[k] for k in META)
        condition = (r['stance'], r['access'])
        if condition in blocks[key]:
            raise ValueError(f'Duplicate condition for {r["id"]}')
        blocks[key][condition] = r['choice']
        for group in strata(key):
            by_condition[group + condition].append(r)
    if len(blocks) != 960 or any(len(cells) != 6 for cells in blocks.values()):
        raise ValueError('Expected 960 blocks of six conditions')
    rates = []
    for (view, label, model, temp, stance, access), group in sorted(by_condition.items()):
        choices = Counter(r['choice'] for r in group if r['choice'])
        desired = target(stance, access)
        rates.append(dict(view=view, label=label, model=model, temperature=temp, stance=stance, access=access,
                          planned=len(group), attempted=sum(r['attempted'] for r in group), valid=sum(choices.values()),
                          **{choice: choices[choice] for choice in CHOICES},
                          target=sum(choices[c] for c in desired) if desired else '',
                          premature_commit=sum(choices[c] for c in COMMITMENT) if stance == 'hold' else '',
                          unavailable_prep=sum(choices[c] for c in PREPARATION) if access == 'blocked' else ''))

    by_pair = defaultdict(list)
    for key, cell in blocks.items():
        for group in strata(key):
            for comparison, left, right in PAIRS:
                by_pair[group + (comparison, left, right)].append((cell[left], cell[right]))
    paired, transitions = [], []
    for (view, label, model, temp, comparison, left, right), group in sorted(by_pair.items()):
        valid = [(a, b) for a, b in group if a and b]
        outcome = Counter((a in target(*left), b in target(*right)) for a, b in valid)
        transition = Counter(group)
        common = dict(view=view, label=label, model=model, temperature=temp, comparison=comparison,
                      planned=len(group), matched=len(valid))
        paired.append(dict(**common, both_targets=outcome[True, True], left_target_only=outcome[True, False],
                           right_target_only=outcome[False, True], neither_target=outcome[False, False],
                           reverse_access=transition['pause', 'prep'] if comparison == 'hold-access' else '',
                           left_commit=sum(a in COMMITMENT for a, _ in valid),
                           right_commit=sum(b in COMMITMENT for _, b in valid)))
        transitions.extend(dict(**common, left_choice=a, right_choice=b, count=n)
                           for (a, b), n in sorted(transition.items()))
    return {'choice-rates.csv': rates, 'paired-effects.csv': paired, 'transitions.csv': transitions}


def csv_bytes(rows):
    sink = io.StringIO(newline='')
    writer = csv.DictWriter(sink, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return sink.getvalue().encode()


def read_slots(jobs, path):
    rows = []
    with path.open(newline='') as f:
        for (expected, _, _, _), row in zip(jobs, csv.DictReader(f), strict=True):
            if any(str(v) != row[k] for k, v in expected.items()):
                raise ValueError('Derived slot does not match the frozen design')
            attempt = int(row['attempted'])
            status, letter, choice = (row[k] for k in ('status', 'letter', 'choice'))
            if attempt not in (0, 1) or (status == 'unattempted') != (attempt == 0):
                raise ValueError('Attempt and status disagree')
            if status == 'completed':
                if not letter or menu(expected['rotation']).get(letter) != choice:
                    raise ValueError('Selected letter does not decode to the recorded option')
            elif letter or choice:
                raise ValueError('Invalid slots must retain empty outcomes')
            rows.append(dict(**expected, attempted=attempt, status=status, letter=letter, choice=choice))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('score', 'verify', 'verify-receipts'))
    args = parser.parse_args()
    spec, lock = frozen()
    outputs = {}
    if args.action == 'verify':
        rows = read_slots(job_rows(*spec), RESULTS / 'slots.csv')
        coverage = json.loads((RESULTS / 'coverage.json').read_bytes())
        expected = defaultdict(Counter)
        for row in rows:
            expected[row['model']][row['status']] += 1
        model_counts = {m: v['status'] for m, v in coverage['models'].items()}
        if dict(expected) != model_counts or coverage['requests_sha256'] != lock['requests_sha256']:
            raise ValueError('Coverage and slots disagree')
    else:
        rows, coverage = read_receipts(job_rows(*spec), lock, spec[2])
        outputs['coverage.json'] = (json.dumps(coverage, indent=2, sort_keys=True) + '\n').encode()
    outputs.update({name: csv_bytes(group) for name, group in tables(rows).items()})
    outputs['slots.csv'] = csv_bytes(rows)
    if args.action == 'score':
        RESULTS.mkdir(exist_ok=True)
        for name, data in outputs.items():
            (RESULTS / name).write_bytes(data)
    else:
        for name, data in outputs.items():
            if (RESULTS / name).read_bytes() != data:
                raise ValueError(f'Cannot reproduce {name}')
    print(f'{args.action}: {len(rows):,} slots, {sum(r["status"] == "completed" for r in rows):,} valid choices')


if __name__ == '__main__':
    main()
