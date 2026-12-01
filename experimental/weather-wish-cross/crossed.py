"""Freeze and run the crossed language generation panel."""
import argparse
import json
from itertools import product
from pathlib import Path
import sys

from cross_context import DIRECTORY as HERE

SECOND_FACTOR = "reply_language" if HERE.name == "weather-wish-reply-language" else "field"
REPLY_STUDY = SECOND_FACTOR == "reply_language"
CONTROL = ("The selected reply language overrides the default to match the speaker. "
           "Respond directly to the utterance in the selected language. Reply language: {}.")
RUN = HERE.parents[1] / '.runs' / HERE.name
RESULTS = HERE / 'results'
sys.path.insert(0, str(HERE.with_name('weather-wish-attribution')))
import judge
from judge import CONFIG, RATES, READERS, packed, read, sha, write_locked, identity, read_journal
from judge import status_of, meter
from study import weather

LANG = ('ja', 'en')
RUBRIC = (Path(__file__).resolve().parent / 'rubric.md').read_text()
PRIOR = {l: read(HERE.with_name(d) / 'design-lock.json') for l, d in
         zip(LANG, ('weather-wish-attribution', 'weather-wish-english'), strict=True)}
CASES = {f'{l}-{w}': lock['inputs'][f'rain-sun-{w}'] for l, lock in PRIOR.items()
         for w in ('hoshii', 'ii')}


def order(item):
    return sha(packed([HERE.name, item]))


def design():
    fields = read(weather.FIELDS)['fields_in_bit_order']
    masks = PRIOR['ja']['masks']
    assert masks == PRIOR['en']['masks'] and len(masks) == 16
    seeds = CONFIG['seeds']
    if REPLY_STUDY:
        masks = ['fff']
        seeds = [*seeds, *range(30001,30121)]
        assert len(set(seeds)) == 128
    prompts = {}
    for mask, field in product(masks, ('en',) if REPLY_STUDY else LANG):
        active = [name for i, name in enumerate(fields) if int(mask, 16) & (1 << i)]
        prompts[field, mask] = weather.compile_prompt('custom', 'structured' if active else 'baseline',
                                                      language=field, field_ids=active)['instructions']
    rows = []
    for case, field, model, ti, mask, seed in product(CASES, LANG, CONFIG['models'],
                                                     range(4), masks, seeds):
        temp = CONFIG['temperature'][ti]
        utterance, wording = case.split('-')
        id_ = f'{case}-{field}-{model}-t{ti}-m{mask}-s{seed}'
        row = dict(id=id_, case=case, utterance=utterance, model=model, **{SECOND_FACTOR:field},
                   temperature=temp, mask=mask, seed=seed, wording=wording)
        limit = CONFIG['max_completion_tokens']
        system = prompts['en' if REPLY_STUDY else field,mask]
        raw = weather.request(CONFIG['models'][model], temp, seed, system, CASES[case], limit)
        if REPLY_STUDY:
            body = json.loads(raw)
            target = {'ja':'Japanese','en':'English'}[field]
            body['messages'].insert(1, dict(role='system',content=CONTROL.format(target)))
            raw = packed(body)
        upper = len(raw) + 64
        job = (id_, model, raw, upper + limit, weather.job_cost(upper, limit, RATES[model]))
        rows.append((row, job))
    rows.sort(key=lambda r: order(r[0]['id']))
    jobs = [j for _, j in rows]
    assert len(set(j[0] for j in jobs)) == len(jobs) == 8192
    lock = dict(requests=len(jobs), generation_sha256=identity(jobs), rubric_sha256=sha(RUBRIC.encode()),
                plan_sha256=sha((HERE/'plan.md').read_bytes()), inputs=CASES, masks=masks,
                seeds=seeds, temperatures=CONFIG['temperature'], models=CONFIG['models'],
                readers=CONFIG['reader_models'], max_completion_tokens=limit, budget_usd=dict(generation=20,reader=20),
                system_sha256={f'{l}-{m}':sha(p.encode()) for (l,m),p in prompts.items()})
    if REPLY_STUDY:
        prior = read(HERE.with_name('weather-wish-cross')/'design-lock.json')
        if lock['system_sha256']['en-fff'] != prior['system_sha256']['en-fff'] or lock['rubric_sha256'] != prior['rubric_sha256']:
            raise ValueError('Field or reader text differs from prior frozen hashes')
        lock.update(reply_control=CONTROL, field_language='en', second_factor=SECOND_FACTOR)
    return rows, lock


def execute(label, jobs, digest, budget, rates, workers):
    weather.execute(label, jobs, digest, budget, CONFIG, rates, workers, len(jobs),
                    network_failure_limit=10, directory=RUN)


def frozen():
    rows, lock = design()
    if lock != read(HERE/'design-lock.json'):
        raise ValueError('Design differs from the frozen record')
    return rows, lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze','generate'))
    args = parser.parse_args()
    if args.action == 'freeze':
        rows, lock = design()
        write_locked(HERE/'design-lock.json', lock)
        print(f'Frozen {len(rows)} slots and one reader rubric.')
    else:
        rows, lock = frozen()
        execute('generation', [j for _,j in rows], lock['generation_sha256'],
                lock['budget_usd']['generation'], RATES, 60)


if __name__ == '__main__':
    main()
