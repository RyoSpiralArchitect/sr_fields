"""Freeze and execute the ten matched weather preference prompts."""
import argparse
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from location import DIRECTORY as HERE
PARENT = HERE.parent / 'weather-utterances'
RUN = HERE.parents[1] / '.runs' / HERE.name
RESULTS = HERE / 'results'
sys.path.insert(0, str(PARENT))
import weather
from summarize import csv_bytes, status_of
from weather import packed, read, read_journal, sha, write_locked
from run import meter

CONFIG = read(HERE / 'protocol.json')
READERS = read(PARENT / 'protocol.json')['reader_rates']
RATES = read(weather.PRIOR / 'protocol.json')['rates']
ENGLISH = CONFIG.get('language') == 'en'
LEGACY = (HERE if ENGLISH else PARENT) / 'reading-rubric.md'
PHRASES = (HERE if ENGLISH else PARENT / 'secondary') / 'wish-phrases.json'
CASES = {f'{sky}-{tail}': dict(text=prefix + suffix, forecast=sky, wish=tail.split('-')[0],
                               wording=tail.split('-')[-1])
         for sky, prefix in CONFIG['forecasts'].items() for tail, suffix in CONFIG['tails'].items()}
LOCK = HERE / 'design-lock.json'


def keyed(*args):
    return sha(packed([HERE.name, *args]))


def settings():
    prior = read(PARENT / 'design-lock.json')
    original, _, models, _, _, instructions = weather.inputs()
    if CONFIG['models'] != models or CONFIG['temperature'] != original['temperature']:
        raise ValueError('Generator settings do not match the preceding experiment')
    if ENGLISH:
        japanese = HERE.with_name('weather-wish-attribution')
        reference = read(japanese / 'protocol.json')
        for key in ('seeds','anchors','temperature','models','reader_models','chunk_size','max_completion_tokens'):
            if CONFIG[key] != reference[key]:
                raise ValueError('English conditions diverge at '+key)
        masks = [int(m,16) for m in read(japanese/'design-lock.json')['masks']]
        fields = read(weather.FIELDS)['fields_in_bit_order']
        prompts = {}
        for mask in masks:
            active = [name for i,name in enumerate(fields) if mask & (1 << i)]
            prompts[mask] = weather.compile_prompt('custom','structured' if active else 'baseline',
                                                    language='en',field_ids=active)['instructions']
        previous = read(weather.PRIOR/'protocol.json')['instructions']
        if any(prompts[m] != previous[f'en-{m:03x}'] for m in (0,4095)) or len(set(prompts.values())) != 16:
            raise ValueError('Unexpected English instructions')
        envelopes = {m:{f'{mask:03x}':len(prompt.encode())+128 for mask,prompt in prompts.items()} for m in models}
        return masks, prompts, envelopes
    if set(original['seeds']) & set(CONFIG['seeds']):
        raise ValueError('Requested seeds must be fresh')
    masks = {int(m, 16) for m in CONFIG['anchors']}
    candidates = [m for m in instructions if m < (m ^ 4095) and m not in masks and (m ^ 4095) not in masks]
    for m in sorted(candidates, key=lambda m: keyed('mask-pair',m))[:6]:
        masks.update((m, m ^ 4095))
    if len(masks) != 16 or any(sum(bool(m & 1 << i) for m in masks) != 8 for i in range(12)):
        raise ValueError('The Field panel must be complement balanced')
    for m in masks:
        if sha(instructions[m].encode()) != prior['instructions_sha256'][f'{m:03x}']:
            raise ValueError('Field instructions have changed')
    return sorted(masks), instructions, prior['preflight']['token_envelope']


def rows_and_jobs():
    masks, instructions, envelope = settings()
    blocks = sorted(product(masks, CONFIG['seeds']), key=lambda b: keyed('block',*b))
    conditions = list(product(CASES, CONFIG['models'], enumerate(CONFIG['temperature'])))
    extra = max(len(t.encode()) for t in CONFIG['tails'].values()) + 8
    for mask, seed in blocks:
        for case, model, (ti, temp) in sorted(conditions, key=lambda c: keyed('order', mask, seed, *c)):
            key = f'{mask:03x}'
            id_ = f'{case}-m{key}-s{seed}-{model}-t{ti}'
            detail = CASES[case]
            row = dict(id=id_, case=case, forecast=detail['forecast'], wish=detail['wish'],
                       wording=detail['wording'], mask=key, seed=seed, model=model, temperature=temp)
            limit = CONFIG['max_completion_tokens']
            raw = weather.request(CONFIG['models'][model], temp, seed, instructions[mask], detail['text'], limit)
            upper = envelope[model][key] + extra
            yield row, (id_, model, raw, upper + limit, weather.job_cost(upper, limit, RATES[model]))


def identity(jobs):
    return sha(packed([(j[0], sha(j[2])) for j in jobs]))


def inventory():
    jobs = list(rows_and_jobs())
    masks = sorted({r['mask'] for r,_ in jobs})
    paths = (HERE/'protocol.json', HERE/'rubric.md', HERE/'plan.md', LEGACY, PHRASES, PARENT/'design-lock.json',
             weather.PRIOR/'protocol.json', PARENT/'protocol.json')
    if ENGLISH:
        paths += (HERE/'calibration.json', HERE.with_name('weather-wish-attribution')/'design-lock.json',
                  HERE.with_name('weather-wish-attribution')/'protocol.json')
    cap = sum(j[4] for _,j in jobs)
    if len({r['id'] for r,_ in jobs}) != len(jobs) or len(jobs)!=10240 or cap>CONFIG['budgets_usd']['generation']:
        raise ValueError('Unexpected inventory size or allowance')
    return dict(requests=len(jobs), requests_sha256=identity(j for _,j in jobs), masks=masks,
                inputs={k:v['text'] for k,v in CASES.items()}, estimated_generation_upper_usd=round(cap,8),
                file_sha256={str(p.relative_to(HERE.parent)):sha(p.read_bytes()) for p in paths})


def locked():
    lock = read(LOCK)
    if inventory() != lock:
        raise ValueError('The study has changed since it was frozen')
    return lock


def execute(name, jobs, digest, budget, rates, workers, expected, speed):
    weather.execute(name, jobs, digest, budget, dict(CONFIG, requests_per_second=speed), rates,
                    workers, expected, network_failure_limit=10, directory=RUN)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'probe', 'start'))
    parser.add_argument('--workers', type=int, default=52)
    parser.add_argument('--speed', type=int, default=29)
    args = parser.parse_args()
    if args.action=='freeze':
        lock=inventory()
        write_locked(LOCK,lock)
        print(f"Frozen {lock['requests']:,} slots; maximum generation estimate ${lock['estimated_generation_upper_usd']:.2f}")
        return
    lock=locked()
    jobs=list(rows_and_jobs())
    probes=[j for r,j in jobs if r['mask']=='000' and r['seed']==CONFIG['seeds'][0] and r['case']=='sun-none']
    if len(probes)!=8:
        raise ValueError('The first requests must cover all eight model and temperature cells')
    if args.action=='probe':
        execute('generation',probes,lock['requests_sha256'],CONFIG['budgets_usd']['generation'],RATES,2,8,2)
        return
    if not 1<=args.workers<=64 or not 1<=args.speed<=CONFIG['requests_per_second']:
        raise ValueError('Invalid dispatch settings')
    receipts=read_journal('generation',lock['requests_sha256'],directory=RUN)
    for id_,m,raw,_,_ in probes:
        rec=receipts[id_]
        if rec['request_sha256']!=sha(raw) or status_of(rec,m,CONFIG['models'][m])[0]!='completed':
            raise ValueError(f'Initial generation observation unavailable at {id_}')
    execute('generation',(j for _,j in jobs),lock['requests_sha256'],CONFIG['budgets_usd']['generation'],
            RATES,args.workers,len(jobs),args.speed)


if __name__=='__main__':
    main()
