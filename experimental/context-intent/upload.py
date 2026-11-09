"""Transfer the frozen input in recorded parts, with no generation side effect."""
import argparse
import hashlib
import json
import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import verified,batch,read,sha,packed,write_once


def upload(seed):
    _,sub,run,data=verified(seed)
    key=os.environ.get('OPENAI_API_KEY')
    if not key or key.encode() in data: raise ValueError('Credential preflight failed')
    if (run/'create-attempt.json').exists(): raise ValueError('Generation already attempted')
    if (run/'upload.json').exists(): return
    filename='context-intent-'+str(seed)+'-'+sha(data)[:12]+'.jsonl'
    page=json.loads(batch.api('GET','files?purpose=batch&order=desc&limit=100'))
    matches=[f for f in page['data'] if f['filename']==filename and f['bytes']==len(data)]
    if matches:
        file=matches[0]
    else:
        path=run/'multipart';path.mkdir(mode=0o700,exist_ok=True)
        if not (path/'upload.json').exists():
            write_once(path/'create-attempt.json',{'input_sha256':sha(data),'matching_files':0})
            record=json.loads(batch.api('POST','uploads',packed({'purpose':'batch','filename':filename,
                              'bytes':len(data),'mime_type':'application/jsonl'})))
            write_once(path/'upload.json',record)
        uid=batch.resource_id(read(path/'upload.json')['id']);base='uploads/'+uid
        part_ids=[];block=4*1024*1024
        for i,start in enumerate(range(0,len(data),block)):
            chunk=data[start:start+block];receipt=path/f'part-{i:02}.json'
            if not receipt.exists():
                write_once(path/f'attempt-{i:02}.json',{'offset':start,'bytes':len(chunk),'sha256':sha(chunk)})
                boundary='observatory'+uuid.uuid4().hex
                head=(f'--{boundary}\r\nContent-Disposition: form-data; name="data"; filename="part"\r\n'
                      'Content-Type: application/octet-stream\r\n\r\n').encode()
                tail=f'\r\n--{boundary}--\r\n'.encode()
                def pieces():
                    yield head
                    for at in range(0,len(chunk),128*1024):yield memoryview(chunk)[at:at+128*1024]
                    yield tail
                part=json.loads(batch.api('POST',base+'/parts',pieces(),'multipart/form-data; boundary='+boundary,
                                          timeout=180,content_length=len(head)+len(chunk)+len(tail)))
                if part.get('upload_id')!=uid:raise ValueError('Part owner differs')
                write_once(receipt,part)
            part_ids.append(batch.resource_id(read(receipt)['id']))
            print(f'Seed {seed}: part {i+1}/18 recorded',flush=True)
        if not (path/'complete.json').exists():
            write_once(path/'complete-attempt.json',{'part_ids':part_ids,'sha256':sha(data)})
            result=json.loads(batch.api('POST',base+'/complete',packed({'part_ids':part_ids,
                             'md5':hashlib.md5(data,usedforsecurity=False).hexdigest()}),timeout=180))
            write_once(path/'complete.json',result)
        complete=read(path/'complete.json')
        if complete['status']!='completed':raise ValueError('Upload not complete')
        file=complete['file']
    raw=batch.api('GET','files/'+batch.resource_id(file['id'])+'/content',limit=200_000_000,timeout=300)
    if file['filename']!=filename or file['bytes']!=len(data) or sha(raw)!=sha(data):raise ValueError('Uploaded content differs')
    write_once(run/'verified-file.json',{'sha256':sha(raw),'bytes':len(raw)})
    write_once(run/'upload.json',file)
    print(f'Seed {seed}: remote bytes verified; no generation submitted',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--seed',type=int,required=True,choices=[101,202,303])
    upload(parser.parse_args().seed)
