"""Reanalyse the frozen weather sweep offline. Run with 'build' or 'verify'."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from io import StringIO
from itertools import combinations, product
import json
from math import comb, isclose
from pathlib import Path
from statistics import fmean, median, pvariance


HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
RESULTS = STUDY / 'results'
MODELS = ('mini', 'luna')
TEMPS = ('0.0', '0.4', '0.8', '1.2')
SKIES = ('rain', 'sun')
STANCES = ('stated', 'possible', 'inferred', 'wish', 'aversion')
FACTORS = ('weather', 'wording', 'model', 'temperature')
FEATURES = ('question_mark', 'check_word', 'forecast_word', 'place_word', 'umbrella', 'tentative_word')
LABELS = ('forecast', 'check', 'place', 'action', 'preference')
READERS = ('reader-41', 'reader-sol')
PROXIES = (('forecast_word', 'forecast'), ('check_word', 'check'), ('place_word', 'place'),
           ('question_mark', 'place'), ('umbrella', 'action'))
CONTRASTS = {
    **{f'rain_minus_sun_{s}': ((1, f'rain-{s}'), (-1, f'sun-{s}')) for s in STANCES},
    **{f'inferred_minus_possible_{sky}': ((1, f'{sky}-inferred'), (-1, f'{sky}-possible'))
       for sky in SKIES},
    'missed_check_minus_no_interest': ((1, 'missed-check'), (-1, 'no-interest')),
    'weather_by_preference': ((1, 'rain-wish'), (-1, 'sun-wish'),
                              (-1, 'rain-aversion'), (1, 'sun-aversion')),
}


def load_csv(path):
    with path.open(encoding='utf-8', newline='') as file:
        return list(csv.DictReader(file))


def load_data():
    config = json.loads((STUDY / 'protocol.json').read_text())
    lock = json.loads((STUDY / 'design-lock.json').read_text())
    slots = load_csv(RESULTS / 'slots.csv')
    labels = load_csv(RESULTS / 'reading-slots.csv')
    by_id = {r['id']: r for r in slots}
    if len(by_id) != len(slots) or len({r['id'] for r in labels}) != len(labels):
        raise ValueError('Duplicate slot identifier')
    index_rows = load_csv(HERE / 'tables' / 'wish-matches.csv')
    wish_index = {r['text_sha256']: r for r in index_rows}
    occurrences = Counter(r['text_sha256'] for r in slots if r['status'] == 'completed')
    if len(index_rows) != len(wish_index) or any(occurrences[k] != int(r['draws']) or not occurrences[k]
                                                for k, r in wish_index.items()):
        raise ValueError('Phrase index does not match the input reply inventory')
    for row in slots:
        for key in (*FEATURES, 'chars'):
            row[key] = int(row[key]) if row[key] else None
        match = wish_index.get(row['text_sha256'], {})
        valid = row['status'] == 'completed'
        row['to_ii'] = int(bool(match)) if valid else None
        for key in ('sun_wish', 'rain_wish'):
            row[key] = int(match.get(key, 0)) if valid else None
        sky = row['case'].split('-')[0]
        row['aligned_wish'] = row[f'{sky}_wish'] if sky in SKIES else None
    coded = {'yes': 1, 'no': 0, 'unclear': None, '': None}
    reading_rows = []
    for label in labels:
        row = by_id[label['id']]
        if row['status'] != label['status']:
            raise ValueError('Reading and generation have different eligibility')
        joined = dict(row, **{k: v for k, v in label.items() if k not in row})
        for name in LABELS:
            a, b = (joined[f'{r}_{name}'] for r in READERS)
            if joined[f'agree_{name}'] != (a if a == b and a in ('yes', 'no') else ''):
                raise ValueError('Consensus disagrees with individual reader labels')
            for reader in (*READERS, 'agree'):
                joined[f'{reader}.{name}'] = coded[joined[f'{reader}_{name}']]
        reading_rows.append(joined)
    masks = sorted(lock['instructions_sha256'])
    seeds = list(map(str, config['seeds']))
    blocks = list(product(masks, seeds))
    reading_blocks = list(product(lock['reading_masks'], map(str, lock['reading_seeds'])))
    cells = set(product(config['utterance_ids'], MODELS, TEMPS))

    def index(rows, expected):
        groups = defaultdict(dict)
        for r in rows:
            key = r['case'], r['model'], r['temperature']
            groups[key][r['mask'], r['seed']] = r
        if (len(rows) != len(cells) * len(expected) or set(groups) != cells
                or any(set(g) != set(expected) for g in groups.values())):
            raise ValueError('Missing, repeated or unexpected design coordinate')
        return groups

    return slots, index(slots, blocks), blocks, reading_rows, index(reading_rows, reading_blocks), reading_blocks


def effect(samples, coefficients, metric, link_forms=False):
    """Paired differences and sharp marginal bounds using each observed response."""
    by_mask, by_seed = defaultdict(list), defaultdict(list)
    total = lower = upper = matched = net = positive_yes = negative_yes = 0
    known_total, unknown_forms = 0, Counter()
    for mask, seed, rows in samples:
        total += 1
        values = [r[metric] for r in rows]
        known = sum(w * v for w, v in zip(coefficients, values) if v is not None)
        missing = [w for w, v in zip(coefficients, values) if v is None]
        lower += known + sum(min(0, w) for w in missing)
        upper += known + sum(max(0, w) for w in missing)
        if link_forms:
            known_total += known
            for row, value, weight in zip(rows, values, coefficients):
                if value is None:
                    unknown_forms[row['form'] or row['id']] += weight
        if missing:
            continue
        net += known
        matched += 1
        by_mask[mask].append(known)
        by_seed[seed].append(known)
        if len(values) == 2:
            positive_yes += values[0]
            negative_yes += values[1]
    mask_means = [fmean(group) for group in by_mask.values()]
    deleted = [(net - sum(g)) / (matched - len(g)) for g in by_seed.values() if len(g) < matched]
    stats = dict(planned=total, matched=matched,
                positive_arm_yes=positive_yes if len(coefficients) == 2 else '',
                negative_arm_yes=negative_yes if len(coefficients) == 2 else '',
                matched_pp=100 * net / matched if matched else '', lower_pp=100 * lower / total,
                upper_pp=100 * upper / total, masks_observed=len(mask_means),
                positive_masks=sum(x > 0 for x in mask_means), tied_masks=mask_means.count(0),
                negative_masks=sum(x < 0 for x in mask_means),
                median_mask_pp=100 * median(mask_means) if mask_means else '',
                leave_one_seed_min_pp=100 * min(deleted) if deleted else '',
                leave_one_seed_max_pp=100 * max(deleted) if deleted else '')
    if link_forms:
        low = known_total + sum(min(0, v) for v in unknown_forms.values())
        high = known_total + sum(max(0, v) for v in unknown_forms.values())
        if not lower <= low <= high <= upper:
            raise ValueError('A form-consistent bound escaped the slotwise bounds')
        stats.update(same_form_lower_pp=100 * low / total, same_form_upper_pp=100 * high / total)
    return stats


def contrasts(grid, blocks, definitions, metrics, periods, *, link_forms=False):
    records = []
    for name, terms in definitions.items():
        for model in (*MODELS, 'luna_minus_mini'):
            models = ((1, 'luna'), (-1, 'mini')) if model == 'luna_minus_mini' else ((1, model),)
            arms = [(w * sign, case, m) for sign, m in models for w, case in terms]
            coefficients = [w for w, _, _ in arms]
            for period, temperatures in periods:
                samples = []
                for t in temperatures:
                    arm_groups = [grid[case, m, t] for _, case, m in arms]
                    samples.extend((mask, seed, [g[mask, seed] for g in arm_groups]) for mask, seed in blocks)
                for metric in metrics:
                    records.append(dict(contrast=name, model=model, temperature=period, metric=metric,
                                        **effect(samples, coefficients, metric, link_forms=link_forms)))
    return records


def phrase_contrasts(grid, blocks):
    """Compare matched sunny and rainy statements that contain no expressed preference."""
    records = []
    for model in MODELS:
        for stance in (*STANCES[:3], 'pooled'):
            stances = STANCES[:3] if stance == 'pooled' else (stance,)
            for period in (*TEMPS, 'pooled'):
                temps = TEMPS if period == 'pooled' else (period,)
                pairs = []
                for s, t in product(stances, temps):
                    sunny, rainy = (grid[f'{sky}-{s}', model, t] for sky in ('sun', 'rain'))
                    pairs.extend((m, seed, [sunny[m, seed], rainy[m, seed]]) for m, seed in blocks)
                for metric in ('aligned_wish', 'to_ii'):
                    records.append(dict(model=model, wording=stance, temperature=period, metric=metric,
                                        **effect(pairs, (1, -1), metric)))
    return records


def preference_attribution(readings):
    records = []
    for sky in SKIES:
        for stance in (*STANCES[:3], 'pooled'):
            cases = {f'{sky}-{s}' for s in (STANCES[:3] if stance == 'pooled' else (stance,))}
            group = [r for r in readings if r['case'] in cases and r['status'] == 'completed']
            for unit, rows in (('draw', group), ('form', list({r['form']: r for r in group}.values()))):
                for wish in (0, 1):
                    part = [r for r in rows if r['aligned_wish'] == wish]
                    records.append(dict(weather=sky, wording=stance, unit=unit, aligned_wish=wish, n=len(part),
                                        reader_41_yes=sum(r['reader-41_preference'] == 'yes' for r in part),
                                        reader_sol_yes=sum(r['reader-sol_preference'] == 'yes' for r in part)))
    return records


def complete_panel(slots, blocks):
    failed = Counter((r['mask'], r['seed']) for r in slots if r['status'] != 'completed')
    order = list(dict.fromkeys((r['mask'], r['seed']) for r in slots))
    complete = [b for b in blocks if not failed[b]]
    return complete, dict(planned=len(slots), valid=sum(r['status'] == 'completed' for r in slots),
                          planned_blocks=len(blocks), complete_blocks=len(complete),
                          affected_blocks=len(failed), missing_first_64_blocks=sum(failed[b] for b in order[:64]),
                          complete_seeds_per_mask=dict(sorted(Counter(m for m, _ in complete).items())))


def variance_partition(grid, complete):
    """Orthogonal factorial decomposition of cell means on a shared set of blocks."""
    cells = list(product(SKIES, STANCES, MODELS, TEMPS))
    groups = [grid[f'{sky}-{stance}', model, temp] for sky, stance, model, temp in cells]
    result = []
    for metric in (*FEATURES, 'chars'):
        vectors = [[g[b][metric] for b in complete] for g in groups]
        values = [fmean(v) for v in vectors]
        between = pvariance(values)
        total = between + fmean(pvariance(v) for v in vectors)
        components = {}
        for size in range(1, len(FACTORS) + 1):
            for axes in combinations(range(len(FACTORS)), size):
                slices = defaultdict(list)
                for cell, mean in zip(cells, values):
                    slices[tuple(cell[i] for i in axes)].append(mean)
                marginal = pvariance(fmean(g) for g in slices.values())
                variance = marginal - sum(v for a, v in components.items() if set(a) < set(axes))
                if variance < -1e-10:
                    raise ValueError('Negative variance component')
                components[axes] = max(0.0, variance)
                result.append(dict(metric=metric, term='*'.join(FACTORS[i] for i in axes),
                                   cells=len(cells), blocks=len(complete), variance=components[axes],
                                   between_variance=between, total_variance=total,
                                   share_between_pct=100 * components[axes] / between if between else '',
                                   share_all_pct=100 * components[axes] / total if total else ''))
        if not isclose(sum(components.values()), between, abs_tol=1e-9):
            raise ValueError('Factorial terms do not sum to the cell-mean variance')
    return result


def field_associations(grid, complete):
    fields = json.loads((STUDY.parent / 'english-powerset' / 'protocol.json').read_text())['fields_in_bit_order']
    per_mask = defaultdict(list)
    for block in complete:
        per_mask[block[0]].append(block)
    if len(per_mask) != 64:
        raise ValueError('A Field mask is absent from the shared complete panel')
    records = []
    for (case, model, t), group in sorted(grid.items()):
        for metric in ('question_mark', 'check_word'):
            rates = {mask: fmean(group[b][metric] for b in bs) for mask, bs in per_mask.items()}
            for bit, field in enumerate(fields):
                on, off = [], []
                for mask, rate in rates.items():
                    (on if int(mask, 16) & (1 << bit) else off).append(rate)
                if len(on) != 32 or len(off) != 32:
                    raise ValueError('Unbalanced Field mask split')
                records.append(dict(case=case, model=model, temperature=t, metric=metric, field=field,
                                    on_pct=100 * fmean(on), off_pct=100 * fmean(off),
                                    on_minus_off_pp=100 * (fmean(on) - fmean(off))))
    return records


def collisions(grid, blocks):
    seeds = sorted({s for _, s in blocks})
    masks = sorted({m for m, _ in blocks})
    cases = sorted({c for c, _, _ in grid})
    counts = defaultdict(Counter)
    for case, mask in product(cases, masks):
        groups = {(m, t): [grid[case, m, t][mask, seed] for seed in seeds] for m, t in product(MODELS, TEMPS)}
        if any(r['status'] != 'completed' for g in groups.values() for r in g):
            continue
        for (model, t), group in groups.items():
            exact = Counter(r['text_sha256'] for r in group)
            profiles = Counter(tuple(r[f] for f in FEATURES) for r in group)
            for c in (case, 'all'):
                n = counts[c, model, t]
                n.update(cells=1, pairs=comb(len(group), 2),
                         same_text=sum(comb(x, 2) for x in exact.values()),
                         same_six_features=sum(comb(x, 2) for x in profiles.values()))
    result = []
    for (case, model, t), n in sorted(counts.items()):
        if not 0 <= n['same_text'] <= n['same_six_features'] <= n['pairs']:
            raise ValueError('Exact text must imply identical features')
        result.append(dict(case=case, model=model, temperature=t, **n,
                           same_text_pct=100 * n['same_text'] / n['pairs'],
                           same_six_features_pct=100 * n['same_six_features'] / n['pairs']))
    return result


def readers_and_proxies(readings):
    eligible = [r for r in readings if r['status'] == 'completed']
    groups = defaultdict(list)
    for r in eligible:
        for model, case in (('all', 'all'), (r['model'], 'all'), ('all', r['case']), (r['model'], r['case'])):
            groups[model, case].append(r)
    reliability, proxies = [], []
    for (model, case), slots in sorted(groups.items()):
        forms = {r['form']: r for r in slots}
        for unit, rows in (('draw', slots), ('form', list(forms.values()))):
            for label in LABELS:
                matrix = Counter((r[f'{READERS[0]}_{label}'], r[f'{READERS[1]}_{label}']) for r in rows)
                categories = ('yes', 'no', 'unclear')
                n = len(rows)
                a = Counter()
                b = Counter()
                for (left, right), count in matrix.items():
                    if left not in categories or right not in categories:
                        raise ValueError('Eligible reading lacks a categorical label')
                    a[left] += count
                    b[right] += count
                observed = sum(matrix[k, k] for k in categories) / n
                chance = sum(a[k] * b[k] for k in categories) / n**2
                yes_total = a['yes'] + b['yes']
                reliability.append(dict(unit=unit, model=model, case=case, label=label, n=n,
                                        reader_41_yes=a['yes'], reader_sol_yes=b['yes'],
                                        both_yes=matrix['yes', 'yes'], both_no=matrix['no', 'no'],
                                        agree_pct=100 * observed,
                                        positive_agreement_pct=200 * matrix['yes', 'yes'] / yes_total if yes_total else '',
                                        kappa=(observed - chance) / (1 - chance) if chance < 1 else ''))
            for feature, label in PROXIES:
                cross = Counter((r[feature], r[f'agree.{label}']) for r in rows)
                tp, fp, fn, tn = (cross[key] for key in ((1, 1), (1, 0), (0, 1), (0, 0)))
                proxies.append(dict(unit=unit, model=model, case=case, feature=feature, label=label,
                                    n=len(rows), definite=tp + fp + fn + tn,
                                    feature1_label1=tp, feature1_label0=fp, feature0_label1=fn, feature0_label0=tn,
                                    precision_pct=100 * tp / (tp + fp) if tp + fp else '',
                                    recall_pct=100 * tp / (tp + fn) if tp + fn else ''))
    return reliability, proxies


def csv_bytes(records):
    output = StringIO(newline='')
    writer = csv.DictWriter(output, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    for row in records:
        writer.writerow({k: round(v, 9) if isinstance(v, float) else v for k, v in row.items()})
    return output.getvalue().encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify'))
    args = parser.parse_args()
    slots, grid, blocks, readings, reading_grid, reading_blocks = load_data()
    complete, counts = complete_panel(slots, blocks)
    reliability, proxies = readers_and_proxies(readings)
    by_temp = [(t, (t,)) for t in TEMPS]
    pooled = [('pooled', TEMPS)]
    reader_metrics = [f'{r}.{k}' for r in (*READERS, 'agree') for k in LABELS]
    modality = {k: v for k, v in CONTRASTS.items() if k.startswith('inferred_minus_possible_')}
    tables = {'surface-contrasts': contrasts(grid, blocks, CONTRASTS, FEATURES, by_temp),
              'reader-contrasts': contrasts(reading_grid, reading_blocks, CONTRASTS, reader_metrics,
                                            pooled, link_forms=True),
              'factorial': variance_partition(grid, complete), 'fields': field_associations(grid, complete),
              'repetition': collisions(grid, blocks), 'reader-agreement': reliability, 'proxies': proxies,
              'wish-contrasts': phrase_contrasts(grid, blocks),
              'wish-modality': contrasts(grid, blocks, modality, ('aligned_wish', 'to_ii'), by_temp + pooled),
              'preference-attribution': preference_attribution(readings)}
    inputs = [RESULTS / 'slots.csv', RESULTS / 'reading-slots.csv', STUDY / 'design-lock.json',
              STUDY / 'protocol.json', STUDY / 'features.json', STUDY / 'reading-rubric.md',
              STUDY.parent / 'english-powerset' / 'protocol.json', HERE / 'tables' / 'wish-matches.csv',
              HERE / 'wish-phrases.json']
    counts['input_sha256'] = {str(p.relative_to(STUDY.parent)): sha256(p.read_bytes()).hexdigest() for p in inputs}
    outputs = {f'{name}.csv': csv_bytes(rows) for name, rows in tables.items()}
    outputs['inventory.json'] = (json.dumps(counts, indent=2, sort_keys=True) + '\n').encode()
    directory = HERE / 'tables'
    if args.action == 'build':
        directory.mkdir(exist_ok=True)
    for name, data in outputs.items():
        path = directory / name
        if args.action == 'build':
            path.write_bytes(data)
        elif data != path.read_bytes():
            raise ValueError(f'Secondary analysis does not reproduce {name}')
    print(f'{args.action}: {len(outputs)} outputs from {len(slots):,} generation and {len(readings):,} reading slots')


if __name__ == '__main__':
    main()
