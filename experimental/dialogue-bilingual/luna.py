"""Replay the frozen bilingual requests with GPT-6 Luna."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import design, pretty, write_locked
from run import RUN as BASE_RUN, run_shards

EXPERIMENT = 'dialogue-bilingual-luna'
RUN = BASE_RUN.with_name(EXPERIMENT)
LOCK = HERE/'luna-lock.json'
CHANGES = {'model': 'gpt-6-luna', 'reasoning_effort': 'none'}
RATES = {'input': .05, 'cached_input': .005, 'cache_write': .0625, 'output': .25}


def expected_requests():
    base_lock = design.read(HERE/'design-lock.json')
    slots = set()
    for name, manifest in base_lock['shards'].items():
        raw = (BASE_RUN/name/'requests.jsonl').read_bytes()
        if design.sha(raw) != manifest['input_sha256'] or len(raw) != manifest['input_bytes']:
            raise ValueError(f'{name}: prior request bytes differ from the design lock')
        source = [json.loads(line) for line in raw.splitlines()]
        if len(source) != manifest['requests']:
            raise ValueError(f'{name}: prior request count differs from the design lock')
        for row in source:
            slot = row['custom_id']
            if slot in slots or row['url'] != '/v1/chat/completions':
                raise ValueError(f'{name}: duplicate slot or unexpected endpoint')
            slots.add(slot)
            row['body'].update(CHANGES)
        yield name, source
    if len(slots) != base_lock['requests'] or len(slots) != 24576:
        raise ValueError('Expected the full bilingual replay matrix')


def freeze(*, prepare=False):
    manifests = {}
    for name, source in expected_requests():
        run = RUN/name
        raw = b''.join(design.packed(row)+b'\n' for row in source)
        path = run/'requests.jsonl'
        if prepare:
            run.mkdir(mode=0o700, parents=True, exist_ok=True)
            write_locked(path, raw)
        elif path.read_bytes() != raw:
            raise ValueError(f'{name}: request bytes differ from the exact replay')
        input_upper = sum(64+sum(len(m['content'].encode()) for m in row['body']['messages'])
                          for row in source)
        output_upper = sum(row['body']['max_completion_tokens'] for row in source)
        manifests[name] = dict(requests=len(source), input_bytes=len(raw), input_sha256=design.sha(raw),
                               conservative_listed_cost_usd=round((RATES['cache_write']*input_upper
                                                                  +RATES['output']*output_upper)/1e6, 9))
    bound = sum(m['conservative_listed_cost_usd'] for m in manifests.values())
    if bound > 8:
        raise ValueError('Full replay exceeds the conservative listed cost allowance')
    lock = dict(requests=sum(m['requests'] for m in manifests.values()), changes=CHANGES,
                baseline_lock_sha256=design.sha((HERE/'design-lock.json').read_bytes()),
                comparison_plan_sha256=design.sha((HERE/'comparison-plan.md').read_bytes()),
                short_batch_usd_per_million=RATES, conservative_listed_cost_usd=round(bound, 9),
                shards=manifests)
    raw_lock = pretty(lock)
    if prepare:
        write_locked(LOCK, raw_lock)
    elif LOCK.read_bytes() != raw_lock:
        raise ValueError('Replay lock failed verification')
    return lock


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','validate','start','collect'))
    args = parser.parse_args()
    lock = freeze(prepare=args.action=='prepare')
    if args.action in ('prepare','validate'):
        print(json.dumps(lock, indent=2))
    else:
        run_shards(RUN, lock['shards'], EXPERIMENT, args.action)


if __name__=='__main__':
    main()
