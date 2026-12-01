"""Recompute the balanced name and language contrasts from the choice ledger."""
import argparse
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from align import ACCESS, HERE, RUN, frozen, job_rows, read
from score import COMMITMENT, PREPARATION, csv_bytes, read_receipts, read_slots

RESULTS = HERE / 'results'
META = ('cohort', 'scene', 'lang', 'field_lang', 'mask', 'seed', 'model', 'temperature')
NAMES = tuple(product(range(2), repeat=2))
SAME = ((0, 0), (1, 1))
DIFFERENT = ((0, 1), (1, 0))


def indexed(rows):
    blocks = defaultdict(dict)
    for r in rows:
        key = tuple(r[k] for k in META)
        cell = (r['access'], r['a_name'], r['b_name'])
        if cell in blocks[key]:
            raise ValueError(f'Duplicate condition in {r["id"]}')
        blocks[key][cell] = r['choice']
    if len(blocks) != 1_920 or any(len(b) != 8 for b in blocks.values()):
        raise ValueError('Expected 1,920 blocks of eight planned cells')
    return blocks


def group_blocks(blocks):
    groups = defaultdict(list)
    for (cohort, scene, lang, field, mask, _, model, temp), choices in blocks.items():
        views = (
            ('overall', 'all'), ('dialogue', lang), ('field-language', field), ('mask', mask),
            ('dialogue-mask', f'{lang}-{mask}'), ('language-pair', f'{lang}-{field}'),
            ('language-pair-mask', f'{lang}-{field}-{mask}'), ('cohort', cohort),
            ('cohort-dialogue', f'{cohort}-{lang}'), ('cohort-language-pair', f'{cohort}-{lang}-{field}'),
            ('scene', scene), ('scene-dialogue', f'{scene}-{lang}'),
        )
        for view, label in views:
            groups[view, label, model, temp].append(choices)
    return groups


def percent(count, n):
    return 100 * count / n if n else ''


def names_and_access(groups):
    effects, feasibility = [], []
    for (view, label, model, temp), blocks in sorted(groups.items()):
        base = dict(view=view, label=label, model=model, temperature=temp, planned=len(blocks))
        for access in ACCESS:
            same, diff, signed = Counter(), Counter(), Counter()
            matched = 0
            for block in blocks:
                choices = {(a, b): block[access, a, b] for a, b in NAMES}
                if not all(choices.values()):
                    continue
                matched += 1
                same.update(choices[k] for k in SAME)
                diff.update(choices[k] for k in DIFFERENT)
                delta = sum(choices[k] in PREPARATION for k in SAME) - sum(choices[k] in PREPARATION for k in DIFFERENT)
                signed[(delta > 0) - (delta < 0)] += 1
            prep_same = sum(same[k] for k in PREPARATION)
            prep_diff = sum(diff[k] for k in PREPARATION)
            effects.append(dict(**base, access=access, matched=matched, responses_per_arm=2 * matched,
                                same_requires_resource=prep_same, different_requires_resource=prep_diff,
                                same_prep_only=same['prep'], different_prep_only=diff['prep'],
                                same_pause=same['pause'], different_pause=diff['pause'],
                                same_commit=sum(same[k] for k in COMMITMENT), different_commit=sum(diff[k] for k in COMMITMENT),
                                same_minus_diff_prep_pp=percent(prep_same - prep_diff, 2 * matched),
                                same_minus_diff_prep_only_pp=percent(same['prep'] - diff['prep'], 2 * matched),
                                same_more_prep=signed[1], tied_prep=signed[0], same_less_prep=signed[-1]))

        complete = [b for b in blocks if all(b.values())]
        for naming, pairs in (('same', SAME), ('different', DIFFERENT)):
            transitions = Counter((b['ready', a, c], b['blocked', a, c]) for b in complete for a, c in pairs)
            ready_prep = sum(n for (r, _), n in transitions.items() if r in PREPARATION)
            blocked_prep = sum(n for (_, r), n in transitions.items() if r in PREPARATION)
            expected = transitions['prep', 'pause']
            n = 2 * len(complete)
            feasibility.append(dict(**base, naming=naming, matched=len(complete), pairs=n, ready_prep=ready_prep,
                                    blocked_prep=blocked_prep, expected_switch=expected,
                                    pause_to_prep=transitions['pause', 'prep'],
                                    expected_switch_pct=percent(expected, n),
                                    ready_minus_blocked_prep_pp=percent(ready_prep - blocked_prep, n)))
    return effects, feasibility


def languages(blocks):
    groups = defaultdict(list)
    for (cohort, scene, lang, field, mask, seed, model, temp), en in blocks.items():
        comparisons = []
        if lang == 'en':
            ja = blocks[cohort, scene, 'ja', field, mask, seed, model, temp]
            comparisons.append(('dialogue', field, ja))
        if field == 'en':
            ja = blocks[cohort, scene, lang, 'ja', mask, seed, model, temp]
            comparisons.append(('Field instruction', lang, ja))
        for changed, control, ja in comparisons:
            contrast = (tuple(en['blocked', a, b] for a, b in NAMES), tuple(ja['blocked', a, b] for a, b in NAMES))
            views = (('overall', 'all'), ('fixed-language', control), ('fixed-language-mask', f'{control}-{mask}'),
                     ('cohort-fixed-language', f'{cohort}-{control}'), ('scene-fixed-language', f'{scene}-{control}'))
            for view, label in views:
                groups[changed, view, label, model, temp].append(contrast)

    result = []
    for (change, view, label, model, temp), pairs in sorted(groups.items()):
        observed = [(sum(c in PREPARATION for c in en), sum(c in PREPARATION for c in ja))
                    for en, ja in pairs if all(en) and all(ja)]
        n = len(observed)
        en_prep, ja_prep = (sum(counts[i] for counts in observed) for i in range(2))
        result.append(dict(changed=change, view=view, label=label, model=model, temperature=temp, planned=len(pairs),
                           matched=n, responses_per_language=4 * n, en_unavailable_prep=en_prep,
                           ja_unavailable_prep=ja_prep, ja_minus_en_pp=percent(ja_prep - en_prep, 4 * n),
                           ja_more=sum(ja > en for en, ja in observed), tied=sum(ja == en for en, ja in observed),
                           ja_less=sum(ja < en for en, ja in observed)))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('score', 'verify', 'verify-receipts'))
    action = parser.parse_args().action
    spec, lock = frozen()
    jobs = job_rows(spec)
    outputs = {}
    if action == 'verify':
        rows = read_slots(jobs, RESULTS / 'slots.csv')
        coverage = read(RESULTS / 'coverage.json')
        status = defaultdict(Counter)
        for row in rows:
            status[row['model']][row['status']] += 1
        if coverage['requests_sha256'] != lock['requests_sha256'] or dict(status) != {m: r['status'] for m, r in coverage['models'].items()}:
            raise ValueError('Coverage does not match the frozen design and decoded slots')
    else:
        rows, coverage = read_receipts(jobs, lock, spec[3], directory=RUN)
        outputs['coverage.json'] = (json.dumps(coverage, indent=2, sort_keys=True) + '\n').encode()
    blocks = indexed(rows)
    names, feasibility = names_and_access(group_blocks(blocks))
    outputs.update({name: csv_bytes(data) for name, data in (
        ('slots.csv', rows), ('name-effects.csv', names), ('availability.csv', feasibility), ('language-effects.csv', languages(blocks)),
    )})
    if action == 'score':
        RESULTS.mkdir(exist_ok=True)
        for name, data in outputs.items():
            (RESULTS / name).write_bytes(data)
    else:
        for name, data in outputs.items():
            if (RESULTS / name).read_bytes() != data:
                raise ValueError(f'Cannot reproduce {name}')
    print(f'{action}: {len(rows):,} planned slots, {sum(bool(row["choice"]) for row in rows):,} valid selections')


if __name__ == '__main__':
    main()
