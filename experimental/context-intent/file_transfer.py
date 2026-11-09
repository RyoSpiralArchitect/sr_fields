"""Alternate single-file transport after reconciled upload failure; no generations."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import verified,batch,read,sha,write_once


def transfer(seed):
    _,sub,run,data=verified(seed)
    key=os.environ.get('OPENAI_API_KEY')
    if not key or any(ord(c)<33 for c in key) or key.encode() in data:
        raise ValueError('Credential preflight failed')
    if (run/'create-attempt.json').exists():raise ValueError('Generation already attempted')
    if (run/'upload.json').exists():return
    filename='context-intent-'+str(seed)+'-'+sha(data)[:12]+'.jsonl'
    page=json.loads(batch.api('GET','files?purpose=batch&order=desc&limit=100'))
    matches=[f for f in page['data'] if f['filename']==filename and f['bytes']==len(data)]
    if matches:file=matches[0]
    elif (run/'curl-file-receipt.json').exists():file=read(run/'curl-file-receipt.json')
    else:
        write_once(run/'curl-attempt.json',{'sha256':sha(data),'bytes':len(data),'matching_complete_files':0})
        # The credential travels on stdin, never in argv, a persisted config, or normal output.
        if any(c in key for c in ('"','\\')):raise ValueError('Invalid credential format')
        config='header = "Authorization: Bearer '+key+'"\n'
        result=subprocess.run(['curl','-q','--http1.1','--config','-','--silent','--show-error','--max-time','900',
            '--request','POST','https://api.openai.com/v1/files','--form','purpose=batch',
            '--form','file=@'+str(run/'requests.jsonl')+';filename='+filename+';type=application/jsonl',
            '--write-out','\n%{http_code}'],input=config.encode(),capture_output=True)
        if key.encode() in result.stdout or key.encode() in result.stderr:raise ValueError('Credential output guard')
        if result.returncode:
            write_once(run/'curl-error.json',{'exit_code':result.returncode,'stderr':result.stderr.decode(errors='replace')[:500]})
            raise RuntimeError('File transfer failed; reconcile before retrying')
        raw,code=result.stdout.rsplit(b'\n',1)
        if code not in (b'200',b'201'):
            write_once(run/'curl-error.json',{'http_code':code.decode(),'body':raw.decode(errors='replace')[:2000]})
            raise RuntimeError('Provider rejected file transfer; see private receipt')
        file=json.loads(raw);write_once(run/'curl-file-receipt.json',file)
    remote=batch.api('GET','files/'+batch.resource_id(file['id'])+'/content',limit=200_000_000,timeout=300)
    if file['filename']!=filename or file['purpose']!='batch' or file['bytes']!=len(data) or sha(remote)!=sha(data):
        raise ValueError('Remote input differs')
    write_once(run/'verified-file.json',{'sha256':sha(remote),'bytes':len(remote)})
    write_once(run/'upload.json',file)
    print(f'Seed {seed}: input file verified, no generation submitted',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--seed',type=int,required=True,choices=[101,202,303])
    transfer(p.parse_args().seed)
