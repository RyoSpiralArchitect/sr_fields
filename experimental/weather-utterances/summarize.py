"""Reconcile the weather generation journal and compute matched measurements."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import io
from itertools import product
import json
from pathlib import Path
from statistics import median
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from weather import HERE, RUN, frozen, packed, preflight_record, read, read_journal, sha, slot_jobs
from analyze import outcome
from run import meter

RESULTS = HERE / 'results'
STANCES = ('stated', 'possible', 'inferred', 'wish', 'aversion')
MODELS = ('mini', 'luna')


def literal_features():
    return read(HERE / 'features.json')


def surface(reply, features):
    text = reply.strip()
    return dict(chars=len(text), text_sha256=sha(text.encode()),
                **{name: int(any(term in text for term in words)) for name, words in features.items()})


def status_of(receipt, model, snapshot):
    if receipt['error'] or receipt['http'] is None:
        return receipt['error'] or 'unsealed', '', {}
    try:
        payload = json.loads(receipt['body'])
    except (ValueError, TypeError):
        payload = {}
    status, reply, data = outcome({'response':{'status_code':receipt['http'], 'body':payload}}, snapshot)
    if status == 'completed' and data.get('service_tier') != 'default':
        status = 'tier_mismatch'
    details = (data.get('usage') or {}).get('completion_tokens_details') or {}
    if status == 'completed' and model == 'luna' and details.get('reasoning_tokens', 0):
        status = 'reasoning_mismatch'
    return status, reply, data


def generation(spec, lock, features):
    _, _, models, rates, _, _ = spec
    envelope = lock['preflight']['token_envelope']
    records = read_journal('generation', lock['requests_sha256'], directory=RUN)
    digest = sha256()
    usage, outcomes, http, fps = (defaultdict(Counter) for _ in range(4))
    counts, costs, over_bound = Counter(), Counter(), Counter()
    starts, finishes, rows, replies = [], [], [], {}
    empty = dict(chars='', text_sha256='', **{k:'' for k in features})
    for row, request, _, _ in slot_jobs(spec, envelope):
        id_, model = row['id'], row['model']
        rec = records.pop(id_, None)
        status, reply = 'unattempted', ''
        if rec is not None:
            if rec['model'] != model or rec['request_sha256'] != sha(request):
                raise ValueError(f'Generation receipt disagrees with {id_}')
            raw = rec['body']
            digest.update(packed([id_, rec['request_sha256'], rec['http'], rec['error'], sha(raw) if raw else None]) + b'\n')
            status, reply, data = status_of(rec, model, models[model])
            http[model][str(rec['http'])] += 1
            starts.append(rec['started'])
            finishes.append(rec['started'] + (rec['seconds'] or 0))
            metered = meter(raw, rates[model])
            if metered:
                counts[model] += 1
                usage[model].update(metered[0])
                costs[model] += metered[1]
                over_bound[model] += int(metered[0]['input'] > envelope[model][row['mask']])
                fps[model][data.get('system_fingerprint') or 'not_returned'] += 1
        outcomes[model][status] += 1
        if status == 'completed':
            replies[id_] = reply.strip()
        rows.append(dict(**row, status=status, attempted=int(rec is not None),
                         **(surface(reply, features) if status == 'completed' else empty)))
    if records:
        raise ValueError('Unexpected extra generation receipts')
    coverage = dict(requests_sha256=lock['requests_sha256'], receipts_sha256=digest.hexdigest(),
                    elapsed_seconds=round(max(finishes) - min(starts), 3) if starts else None,
                    models={m: dict(snapshot=s, status=dict(outcomes[m]), http=dict(http[m]), usage=dict(usage[m]),
                                    fingerprints=dict(fps[m]), metered=counts[m], input_above_estimate=over_bound[m],
                                    estimated_usd=round(costs[m], 8)) for m,s in models.items()})
    return rows, coverage, replies


def average(values):
    return sum(values) / len(values) if values else ''


def levels(rows, features):
    groups = defaultdict(list)
    for row in rows:
        groups[row['case'], row['model'], row['temperature']].append(row)
    result = []
    for (case, model, temp), group in sorted(groups.items()):
        choices = [r for r in group if r['status'] == 'completed']
        lengths = sorted(r['chars'] for r in choices)
        result.append(dict(case=case, model=model, temperature=temp, planned=len(group), valid=len(choices),
                           median_chars=median(lengths) if lengths else '',
                           p90_chars=lengths[(9 * len(lengths) - 1) // 10] if lengths else '',
                           **{f'{metric}_count':sum(r[metric] for r in choices) for metric in features}))
    return result


def comparison_definitions(spec):
    protocol, cases, _, _, _, _ = spec
    temperatures = protocol['temperature']
    for model, t in product(MODELS, temperatures):
        for stance in STANCES:
            yield 'rain-sun', stance, model, t, (f'sun-{stance}', model, t), (f'rain-{stance}', model, t)
        yield 'attention', 'missed-minus-disinterest', model, t, ('no-interest', model, t), ('missed-check', model, t)
        for sky in ('rain', 'sun'):
            yield 'modality', sky, model, t, (f'{sky}-possible', model, t), (f'{sky}-inferred', model, t)
        for sky, stance in product(('rain','sun'), STANCES[1:]):
            yield 'stance', f'{sky}-{stance}', model, t, (f'{sky}-stated', model, t), (f'{sky}-{stance}', model, t)
    for case, t in product(cases, temperatures):
        yield 'model', case, 'both', t, (case, 'mini', t), (case, 'luna', t)
    for case, model, t in product(cases, MODELS, (t for t in temperatures if t != 0.8)):
        yield 'temperature', case, model, t, (case, model, 0.8), (case, model, t)


def contrasts(rows, spec, features):
    blocks = defaultdict(dict)
    for r in rows:
        block = blocks[r['mask'], r['seed']]
        key = (r['case'], r['model'], r['temperature'])
        if key in block:
            raise ValueError('Duplicate case in a matched mask and seed')
        block[key] = r
    if len(blocks) != 768 or any(len(block) != 96 for block in blocks.values()):
        raise ValueError('Expected 768 matched blocks of 96 conditions')
    result = []
    for comparison, label, model, temp, left, right in comparison_definitions(spec):
        pairs = [(b[left], b[right]) for b in blocks.values() if b[left]['status'] == b[right]['status'] == 'completed']
        for metric in ('chars', *features):
            differences = [b[metric] - a[metric] for a,b in pairs]
            scale = 1 if metric == 'chars' else 100
            result.append(dict(comparison=comparison, label=label, model=model, temperature=temp, metric=metric,
                               left_case=left[0], left_model=left[1], left_temperature=left[2],
                               right_case=right[0], right_model=right[1], right_temperature=right[2],
                               planned=len(blocks), matched=len(pairs), left_mean=average([scale*a[metric] for a,_ in pairs]),
                               right_mean=average([scale*b[metric] for _,b in pairs]),
                               right_minus_left=average([scale*d for d in differences]),
                               increased=sum(d>0 for d in differences), tied=sum(d==0 for d in differences),
                               decreased=sum(d<0 for d in differences)))
    return result


def field_effects(rows, spec, features):
    groups = defaultdict(lambda:defaultdict(list))
    for r in rows:
        groups[r['case'], r['model'], r['temperature']][r['seed']].append(r)
    result = []
    fields = spec[4]
    for (case, model, temp), seeds in sorted(groups.items()):
        valid = [r for batch in seeds.values() if all(r['status']=='completed' for r in batch) for r in batch]
        if any(len(batch) != 64 for batch in seeds.values()):
            raise ValueError('Each seed must cover the complete mask design')
        for i, field in enumerate(fields):
            active, inactive = [], []
            for row in valid:
                target = active if int(row['mask'],16) & (1<<i) else inactive
                target.append(row)
            if len(active) != len(inactive):
                raise ValueError('Field split lost its balance')
            for metric in features:
                on = sum(r[metric] for r in active)
                off = sum(r[metric] for r in inactive)
                result.append(dict(case=case, model=model, temperature=temp, field=field, metric=metric,
                                   planned_seeds=len(seeds), matched_seeds=len(active)//32, per_arm=len(active),
                                   on=on, off=off, on_minus_off_pp=100*(on-off)/len(active) if active else ''))
    return result


def repeated(rows, spec):
    seed_count = len(spec[0]['seeds'])
    groups = defaultdict(lambda:defaultdict(list))
    for r in rows:
        groups[r['case'], r['model'], r['temperature']][r['mask']].append(r)
    result, pattern = [], defaultdict(dict)
    for (case, model, temp), masks in sorted(groups.items()):
        if any(len(g) != seed_count for g in masks.values()):
            raise ValueError('Repeats must use all requested seeds')
        counts, different_question, eligible = Counter(), 0, 0
        for mask, group in masks.items():
            if any(r['status'] != 'completed' for r in group):
                continue
            eligible += 1
            distinct = len({r['text_sha256'] for r in group})
            mixed = int(len({r['question_mark'] for r in group}) > 1)
            counts[distinct] += 1
            different_question += mixed
            pattern[case,mask][model,temp] = (distinct,mixed)
        result.append(dict(case=case, model=model, temperature=temp, planned_masks=len(masks), eligible_masks=eligible,
                           average_distinct=sum(k*v for k,v in counts.items())/eligible if eligible else '',
                           mixed_question=different_question, **{f'distinct_{i}':counts[i] for i in range(1, seed_count+1)}))
    cells = tuple(product(MODELS, spec[0]['temperature']))
    common = defaultdict(list)
    for (case,_), outcomes in pattern.items():
        if set(outcomes) == set(cells):
            common[case].append(outcomes)
            common['all'].append(outcomes)
    shared = []
    for case in ('all', *spec[1]):
        for model,temp in cells:
            values = [g[model,temp] for g in common[case]]
            shared.append(dict(case=case,model=model,temperature=temp,matched=len(values),
                               average_distinct=average([d for d,_ in values]),
                               all_distinct=sum(d==seed_count for d,_ in values),mixed_question=sum(m for _,m in values)))
    return result, shared


def csv_bytes(rows):
    sink = io.StringIO(newline='')
    writer = csv.DictWriter(sink, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return sink.getvalue().encode('utf-8')


def public_rows(spec, lock, features):
    expected = slot_jobs(spec, lock['preflight']['token_envelope'])
    rows = []
    with (RESULTS / 'slots.csv').open(newline='',encoding='utf-8') as file:
        for (meta, _, _, _), row in zip(expected, csv.DictReader(file), strict=True):
            if any(str(value) != row[key] for key,value in meta.items()):
                raise ValueError('A public slot does not match the exact frozen inventory')
            status, attempted = row['status'], int(row['attempted'])
            if attempted not in (0,1) or (status == 'unattempted') != (attempted == 0):
                raise ValueError('Attempt counts and status disagree')
            measures = {k:row[k] for k in ('chars','text_sha256',*features)}
            if status == 'completed':
                for key in ('chars', *features):
                    measures[key] = int(measures[key])
                digest = measures['text_sha256']
                if not measures['chars'] > 0 or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
                    raise ValueError('Completed slot has no valid text measurement')
                if any(measures[k] not in (0,1) for k in features):
                    raise ValueError('Literal features must be 0 or 1')
            elif any(measures.values()):
                raise ValueError('Missing outcomes should retain empty measurement fields')
            rows.append(dict(**meta, status=status, attempted=attempted, **measures))
    return rows


def tables(rows, spec, features):
    diversity, matched_diversity = repeated(rows,spec)
    return {'slots.csv': rows, 'levels.csv':levels(rows,features), 'matched.csv':contrasts(rows,spec,features),
            'field-effects.csv':field_effects(rows,spec,features), 'repeated.csv':diversity,
            'diversity-matched.csv':matched_diversity}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('score','verify','verify-receipts'))
    action = parser.parse_args().action
    spec, lock = frozen()
    features = literal_features()
    outputs = {}
    if action == 'verify':
        rows = public_rows(spec, lock, features)
        coverage = read(RESULTS / 'coverage.json')
        status = defaultdict(Counter)
        for row in rows:
            status[row['model']][row['status']] += 1
        if coverage['requests_sha256'] != lock['requests_sha256'] or dict(status) != {m:v['status'] for m,v in coverage['models'].items()}:
            raise ValueError('Coverage does not match the frozen outcomes')
    else:
        if preflight_record(spec) != lock['preflight']:
            raise ValueError('The preflight receipt journal changed')
        rows, coverage, _ = generation(spec, lock, features)
        outputs['coverage.json'] = (json.dumps(coverage, indent=2, sort_keys=True) + '\n').encode()
    outputs.update({name:csv_bytes(data) for name,data in tables(rows,spec,features).items()})
    if action == 'score':
        RESULTS.mkdir(exist_ok=True)
        for name, data in outputs.items():
            (RESULTS / name).write_bytes(data)
    else:
        for name, data in outputs.items():
            if (RESULTS / name).read_bytes() != data:
                raise ValueError(f'Cannot reproduce {name}')
    print(f'{action}: {len(rows):,} slots, {sum(r["status"]=="completed" for r in rows):,} eligible replies')


if __name__ == '__main__':
    main()
