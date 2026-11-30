"""Submit frozen bilingual shards and retain one private receipt per write attempt."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1]/'.runs'/HERE.name
sys.path.insert(0,str(HERE.parent/'english-powerset'))
import batch
import design

ACTIVE_SHARDS = 2


def get(path, **kwargs):
    for attempt in range(4):
        try:
            return batch.api('GET',path,**kwargs)
        except OSError:
            if attempt==3:
                raise
            time.sleep(2**attempt)


def verify_upload(run, file, manifest):
    fid = batch.resource_id(file['id'])
    data = get('files/'+fid+'/content',limit=manifest['input_bytes']+1,timeout=300)
    if (file['purpose']!='batch' or len(data)!=manifest['input_bytes']
            or design.sha(data)!=manifest['input_sha256']):
        raise ValueError('Uploaded bytes do not match the frozen input')
    design.write_once(run/'upload.json',file)


def upload(run, manifest, experiment):
    if (run/'upload.json').exists():
        return
    filename = experiment+'-'+run.name+'-'+manifest['input_sha256'][:12]+'.jsonl'
    pending = run/'upload-attempt.json'
    if (run/'file-receipt.json').exists():
        file = design.read(run/'file-receipt.json')
    elif pending.exists():
        inventory = json.loads(get('files?purpose=batch&order=desc&limit=100'))
        matching = [f for f in inventory['data'] if f['filename']==filename and f['bytes']==manifest['input_bytes']]
        if not matching:
            raise RuntimeError(f'{run.name}: unresolved file transfer; reconcile the attempt before replay')
        file = matching[0]
        design.write_once(run/'file-receipt.json',file)
    else:
        key = os.environ.get('OPENAI_API_KEY')
        if not key or any(c in key for c in '\n\r"\\'):
            raise ValueError('Credential preflight failed')
        design.write_once(pending,{'filename':filename,'sha256':manifest['input_sha256']})
        config = f'header = "Authorization: Bearer {key}"\n'
        command = ['curl','-q','--http1.1','--config','-','--silent','--show-error','--max-time','600',
                   'https://api.openai.com/v1/files','--form','purpose=batch',
                   '--form',f'file=@{run/"requests.jsonl"};filename={filename};type=application/jsonl',
                   '--write-out','\n%{http_code}']
        result = subprocess.run(command,input=config.encode(),capture_output=True)
        if key.encode() in result.stdout+result.stderr:
            raise RuntimeError('Credential output guard rejected the transfer response')
        if result.returncode:
            design.write_once(run/'upload-error.json',{'exit_code':result.returncode,
                              'stderr':result.stderr.decode(errors='replace')[:500]})
            raise RuntimeError(f'{run.name}: file transport failed; kept attempted upload receipt')
        raw,code = result.stdout.rsplit(b'\n',1)
        if code not in (b'200',b'201'):
            design.write_once(run/'upload-error.json',{'http':int(code)})
            raise RuntimeError(f'{run.name}: provider rejected file upload with HTTP {code.decode()}')
        file = json.loads(raw)
        design.write_once(run/'file-receipt.json',file)
    verify_upload(run,file,manifest)
    print(f'{run.name}: remote input bytes verified',flush=True)


def record_creation(run, state):
    batch.resource_id(state['id'])
    design.write_once(run/'batch.json',state)
    print(f'{run.name}: generation batch accepted',flush=True)


def reconcile_creation(run):
    job = design.read(run/'create-attempt.json')
    matches = []
    path = 'batches?limit=100'
    while path:
        inventory = json.loads(get(path))
        records = inventory['data']
        matches.extend(r for r in records if r.get('metadata')==job['metadata']
                       and r['input_file_id']==job['input_file_id'])
        path = 'batches?limit=100&after='+batch.resource_id(records[-1]['id']) if inventory.get('has_more') else ''
    if len(matches)>1:
        raise RuntimeError(f'{run.name}: multiple batches match the same creation attempt')
    if not matches:
        return False
    record_creation(run,matches[0])
    return True


def create(run, manifest, experiment):
    name = run.name
    data = (run/'requests.jsonl').read_bytes()
    key = os.environ.get('OPENAI_API_KEY')
    if not key or key.encode() in data:
        raise ValueError('Credential preflight failed')
    if (len(data)!=manifest['input_bytes'] or design.sha(data)!=manifest['input_sha256']
            or data.count(b'\n')!=manifest['requests']):
        raise ValueError(f'{name}: request bytes differ from the design lock')
    upload(run,manifest,experiment)
    job = {'input_file_id':design.read(run/'upload.json')['id'],'endpoint':'/v1/chat/completions',
           'completion_window':'24h','metadata':{'experiment':experiment,'shard':name,
                                               'design_sha256':manifest['input_sha256']}}
    marker = run/'create-attempt.json'
    if marker.exists():
        if not reconcile_creation(run):
            raise RuntimeError(f'{name}: unresolved generation attempt; retain its marker')
        return
    design.write_once(marker,job)
    state = json.loads(batch.api('POST','batches',design.packed(job)))
    record_creation(run,state)


def status(run):
    record = design.read(run/'batch.json')
    snapshot = json.loads(get('batches/'+batch.resource_id(record['id'])))
    if snapshot['id']!=record['id'] or snapshot['input_file_id']!=design.read(run/'upload.json')['id']:
        raise ValueError('Mismatched batch status receipt')
    return snapshot


def run_shards(root, shards, experiment, action):
    # The transaction owns the scheduler for this run and releases on process exit.
    with closing(sqlite3.connect(root/'scheduler.sqlite3',timeout=0)) as lock:
        try:
            lock.execute('BEGIN EXCLUSIVE')
        except sqlite3.OperationalError as exc:
            raise RuntimeError('Could not reserve the scheduler for this run') from exc
        poll_shards(root,shards,experiment,action)


def poll_shards(root, shards, experiment, action):
    seen = {}
    excluded = set()
    while True:
        active = 0
        waiting_output = False
        for name in shards:
            run = root/name
            if (run/'collection.json').exists():
                continue
            if not (run/'batch.json').exists():
                if not (run/'create-attempt.json').exists():
                    continue
                try:
                    recovered = reconcile_creation(run)
                except OSError:
                    recovered = False
                if not recovered:
                    active += 1
                    info = {'shard':name,'status':'creation-unresolved'}
                    if seen.get(name)!=info:
                        print(json.dumps(info),flush=True)
                        seen[name] = info
                    continue
            try:
                state = status(run)
            except OSError as exc:
                # Treat a lost read as occupied capacity until the provider answers again.
                active += 1
                info = {'shard':name,'status':'status-unreachable','error':type(exc).__name__}
                if seen.get(name)!=info:
                    print(json.dumps(info),flush=True)
                    seen[name] = info
                continue
            info = {'shard':name,'status':state['status'],'counts':state['request_counts']}
            if seen.get(name)!=info:
                print(json.dumps(info),flush=True)
                seen[name] = info
            if state['status'] in batch.TERMINAL:
                try:
                    batch.collect(state,run)
                except OSError as exc:
                    waiting_output = True
                    print(f'{name}: collection interrupted by {type(exc).__name__}; will resume the read',flush=True)
            else:
                active += 1
        if action=='start':
            for name in shards:
                if active>=ACTIVE_SHARDS:
                    break
                run = root/name
                if (run/'batch.json').exists() or (run/'create-attempt.json').exists():
                    continue
                if name in excluded:
                    if not (run/'upload.json').exists():
                        continue
                    # A separate read reconciliation or file transfer can resolve this shard.
                    excluded.remove(name)
                try:
                    create(run,shards[name],experiment)
                except (OSError,RuntimeError) as exc:
                    print(f'{name}: {exc}',file=sys.stderr,flush=True)
                    excluded.add(name)
                    active += int((run/'create-attempt.json').exists())
                else:
                    active += 1
        if not active and not waiting_output:
            break
        time.sleep(24)
    complete = [name for name in shards if (root/name/'collection.json').exists()]
    print(json.dumps({'collected_shards':complete,'planned_shards':list(shards)}),flush=True)
    if len(complete)!=len(shards):
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['start','collect'])
    args = parser.parse_args()
    lock = design.read(HERE/'design-lock.json')
    for key,name in [('protocol_sha256','protocol.json'),('plan_sha256','plan.md'),('features_sha256','measures.py')]:
        if design.sha((HERE/name).read_bytes())!=lock[key]:
            raise ValueError(f'{name} differs from the frozen design')
    run_shards(RUN,lock['shards'],HERE.name,args.action)


if __name__=='__main__':
    main()
