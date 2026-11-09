"""Frozen four-prompt sweep; one exclusive generation submission per seed."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARENT = HERE.parent / 'english-powerset'
RUN = ROOT / '.runs' / HERE.name
sys.path.insert(0, str(PARENT))
import batch
import design
from design import packed, read, sha, write_once


def bindings():
    return {name + '_sha256': sha((HERE / filename).read_bytes()) for name, filename in
            [('protocol', 'protocol.json'), ('features', 'measures.py'), ('plan', 'plan.md'), ('runner', 'run.py')] } | {
        'parent_features_sha256': sha((PARENT / 'features.py').read_bytes()),
        'parent_protocol_sha256': sha((PARENT / 'protocol.json').read_bytes())}


def cases():
    p = read(HERE / 'protocol.json')
    return {context + '-' + intent: '\n'.join([prefix, ending, p['suffix']])
            for context, prefix in p['contexts'].items() for intent, ending in p['intents'].items()}


def prepare():
    p = read(HERE / 'protocol.json')
    old = read(PARENT / 'protocol.json')
    old_lock = read(PARENT / 'design-lock.json')
    assert p['model'] == old['model'] and p['seeds'] == old['seeds']
    assert bindings()['parent_features_sha256'] == old_lock['features_sha256']
    assert bindings()['parent_protocol_sha256'] == old_lock['protocol_sha256']
    historical = design.RUN / 'output.jsonl'
    historical_hash = '3d65d06c9535246df663f4adfd98f0d103a9e4b32a2bb80947f69dee3401a222'
    assert sha(historical.read_bytes()) == historical_hash
    counted = {r['custom_id']: r['response']['body']['usage']['prompt_tokens']
               for r in map(json.loads, historical.read_bytes().splitlines())}
    rows = list(design.design())
    digest = hashlib.sha256()
    for row in rows:
        digest.update(packed(row) + b'\n')
    assert digest.hexdigest() == old_lock['input_jsonl_sha256']
    prompts = cases()
    # Retain all historical prompt tokens, then add one per new UTF-8 byte and framing.
    # This overcounts the old user message instead of needing a downloaded tokenizer.
    user_tokens = {k: len(v.encode('utf-8')) for k, v in prompts.items()}
    locks = {}
    for seed in p['seeds']:
        selected = [r for r in rows if r['body']['seed'] == seed]
        selected.sort(key=lambda r: sha((p['order_salt'] + r['custom_id']).encode()))
        data, total_tokens, ids = bytearray(), 0, set()
        for row in selected:
            for case in sorted(prompts, key=lambda c: sha((p['case_order_salt'] + row['custom_id'] + c).encode())):
                key = case + '-' + row['custom_id']
                assert key not in ids
                ids.add(key)
                body = {**row['body'], 'messages': [row['body']['messages'][0], {'role': 'user', 'content': prompts[case]}]}
                data.extend(packed({**row, 'custom_id': key, 'body': body}) + b'\n')
                total_tokens += counted[row['custom_id']] + user_tokens[case] + 64
        assert len(ids) == p['requests_per_seed_batch'] and len(data) < 200_000_000
        run = RUN / str(seed)
        run.mkdir(mode=0o700, parents=True, exist_ok=True)
        target = run / 'requests.jsonl'
        if target.exists():
            assert sha(target.read_bytes()) == sha(data)
        else:
            with os.fdopen(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as f:
                f.write(data)
        locks[str(seed)] = {'requests': len(ids), 'input_jsonl_bytes': len(data), 'input_jsonl_sha256': sha(data),
                            'input_token_estimate_with_allowance': total_tokens}
    maximum = sum(l['input_token_estimate_with_allowance'] for l in locks.values()) * p['listed_batch_usd_per_million']['input'] / 1e6
    maximum += p['expected_requests'] * old['max_completion_tokens'] * p['listed_batch_usd_per_million']['output'] / 1e6
    assert maximum <= p['cost_guard_usd'] and sum(l['requests'] for l in locks.values()) == p['expected_requests']
    lock = {**bindings(), 'parent_requests_sha256': digest.hexdigest(), 'batches': locks,
            'requests': p['expected_requests'], 'conservative_listed_max_usd': maximum,
            'token_count_method': 'historical prompt tokens + all new user UTF-8 bytes + 64',
            'historical_output_sha256': historical_hash, 'framing_allowance_per_request': 64}
    path = HERE / 'design-lock.json'
    if path.exists():
        assert read(path) == lock
    else:
        write_once(path, lock)
    return lock


def verified(seed):
    lock = read(HERE / 'design-lock.json')
    if any(lock[k] != v for k, v in bindings().items()):
        raise ValueError('Frozen definitions changed')
    sub = lock['batches'][str(seed)]
    run = RUN / str(seed)
    data = (run / 'requests.jsonl').read_bytes()
    if sha(data) != sub['input_jsonl_sha256'] or len(data) != sub['input_jsonl_bytes'] or data.count(b'\n') != sub['requests']:
        raise ValueError('Frozen requests changed')
    return lock, sub, run, data


def submit(seed):
    lock, sub, run, data = verified(seed)
    key = os.environ.get('OPENAI_API_KEY')
    if not key or key.encode() in data:
        raise ValueError('Credential preflight failed')
    p = read(HERE / 'protocol.json')
    # Keep one seed batch queued at a time; this also preserves within-batch contrasts.
    for prior in p['seeds'][:p['seeds'].index(seed)]:
        state = batch.status(RUN / str(prior))
        if state['status'] not in batch.TERMINAL:
            raise ValueError('Previous seed batch is still active')
    if (run / 'create-attempt.json').exists():
        raise ValueError('Generation was already attempted; reconcile it without replay')
    if not (run / 'upload.json').exists():
        if (run / 'stream-file-receipt.json').exists():
            file = read(run / 'stream-file-receipt.json')
        else:
            write_once(run / 'upload-attempt.json', {'sha256': sha(data), 'bytes': len(data)})
            boundary = 'observatory' + uuid.uuid4().hex
            filename = 'context-intent-' + str(seed) + '-' + sha(data)[:12] + '.jsonl'
            head = (f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\nbatch\r\n'
                    f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\n'
                    'Content-Type: application/jsonl\r\n\r\n').encode()
            tail = f'\r\n--{boundary}--\r\n'.encode()
            def pieces():
                yield head
                for start in range(0, len(data), 512 * 1024):
                    yield memoryview(data)[start:start + 512 * 1024]
                yield tail
            file = json.loads(batch.api('POST', 'files', pieces(), 'multipart/form-data; boundary=' + boundary,
                                        timeout=300, content_length=len(head) + len(data) + len(tail)))
            write_once(run / 'stream-file-receipt.json', file)
        raw = batch.api('GET', 'files/' + batch.resource_id(file['id']) + '/content', limit=200_000_000, timeout=300)
        if file['bytes'] != len(data) or file['purpose'] != 'batch' or sha(raw) != sha(data):
            raise ValueError('Remote request bytes differ')
        write_once(run / 'upload.json', file)
    job = {'input_file_id': read(run / 'upload.json')['id'], 'endpoint': '/v1/chat/completions', 'completion_window': '24h',
           'metadata': {'experiment': 'context-intent', 'seed': str(seed), 'design_sha256': sub['input_jsonl_sha256']}}
    write_once(run / 'create-attempt.json', job)
    record = json.loads(batch.api('POST', 'batches', packed(job)))
    write_once(run / 'batch.json', record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'submit', 'status', 'collect'])
    parser.add_argument('--seed', type=int, choices=[101, 202, 303])
    args = parser.parse_args()
    if args.action == 'prepare':
        print(json.dumps(prepare(), indent=2))
        return
    if args.seed is None:
        parser.error('--seed is required')
    record = submit(args.seed) if args.action == 'submit' else batch.status(RUN / str(args.seed))
    if args.action == 'collect':
        batch.collect(record, RUN / str(args.seed))
    print(json.dumps({k: record.get(k) for k in ['status', 'request_counts', 'errors', 'created_at', 'expires_at']}))


if __name__ == '__main__':
    main()
