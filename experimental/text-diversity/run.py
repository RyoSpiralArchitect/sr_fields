"""Submit once; resume safely, collect, and summarize by scenario item."""
import sys,json,os,subprocess,time,csv,statistics
from pathlib import Path
from collections import Counter
H=Path(__file__).resolve().parent;R=H.parents[1]/'.runs/text-diversity'
sys.path.insert(0,str(H.parent/'english-powerset'))
import batch,design
from analyze import outcome,save_csv
from features import features,words
p=design.read(H/'protocol.json');lock=design.read(H/'design-lock.json')
data=(R/'requests.jsonl').read_bytes()
assert design.sha(data)==lock['input_jsonl_sha256']
for key,file in [('protocol','protocol.json'),('features','features.py'),('plan','plan.md')]:assert design.sha((H/file).read_bytes())==lock[key+'_sha256']
requests=[json.loads(l) for l in data.splitlines()]
upper=sum(sum(len(m['content'].encode()) for m in r['body']['messages'])+64 for r in requests)*.2/1e6+len(requests)*64*.8/1e6
assert upper<6
print('Conservative listed cost bound:',round(upper,2),flush=True)
if not (R/'batch.json').exists():
 if (R/'create-attempt.json').exists():raise RuntimeError('Reconcile ambiguous creation before resuming')
 if not (R/'upload.json').exists():
  key=os.environ['OPENAI_API_KEY'];assert not any(c in key for c in '\n\r"\\')
  if not (R/'file-receipt.json').exists():
   design.write_once(R/'upload-attempt.json',{'sha256':design.sha(data)})
   cmd=['curl','-q','--http1.1','--config','-','--silent','--show-error','--max-time','900','https://api.openai.com/v1/files','--form','purpose=batch','--form','file=@'+str(R/'requests.jsonl')+';filename=text-diversity-'+design.sha(data)[:12]+'.jsonl','--write-out','\n%{http_code}']
   result=subprocess.run(cmd,input=('header = "Authorization: Bearer '+key+'"\n').encode(),capture_output=True)
   assert key.encode() not in result.stdout+result.stderr
   if result.returncode:raise RuntimeError('Upload transport failed; preserve marker and reconcile')
   raw,code=result.stdout.rsplit(b'\n',1)
   if code not in (b'200',b'201'):raise RuntimeError('Upload HTTP '+code.decode())
   design.write_once(R/'file-receipt.json',json.loads(raw))
  f=design.read(R/'file-receipt.json')
  remote=batch.api('GET','files/'+batch.resource_id(f['id'])+'/content',limit=30_000_000,timeout=300)
  assert design.sha(remote)==design.sha(data)
  design.write_once(R/'upload.json',f)
 batch.submit(H,R,experiment='text-diversity',expected=4608)
prior=None
while True:
 state=batch.status(R);safe={k:state.get(k) for k in ['status','request_counts']}
 if safe!=prior:print(json.dumps(safe),flush=True);prior=safe
 if state['status'] in batch.TERMINAL:batch.collect(state,R);break
 time.sleep(30)
receipt=design.read(R/'collection.json');returned={}
expected={r['custom_id']:r for r in requests}
for name,h in receipt['files'].items():
 raw=(R/name).read_bytes();assert design.sha(raw)==h
 for line in raw.splitlines():
  r=json.loads(line);k=r['custom_id'];assert k in expected and k not in returned;returned[k]=r
rows=[];usage=Counter()
for k,req in expected.items():
 case=k.rsplit('-m',1)[0];c=p['cases'][case];mask=int(k.rsplit('-m',1)[1].split('-')[0],16);seed=req['body']['seed']
 status,text,body=outcome(returned.get(k),p['model']);u=body.get('usage') or {};usage.update(input=u.get('prompt_tokens',0),output=u.get('completion_tokens',0))
 rows.append(dict(case=case,experiment=c['experiment'],item=c['item'],variant=c['variant'],mask=mask,seed=seed,status=status,reply=text,**(features(text) if status=='completed' else dict.fromkeys(features('')))))
save_csv(R/'replies.csv',rows)
results=H/'results';results.mkdir(exist_ok=True)
save_csv(results/'slot-features.csv',[{k:v for k,v in r.items() if k!='reply'} for r in rows])
index={(r['experiment'],r['item'],r['variant'],r['mask'],r['seed']):r for r in rows}
items=[]
for exp in sorted({r['experiment'] for r in rows}):
 for item in range(8):
  for seed_group in ['all',*p['seeds']]:
   pairs=[]
   for m in p['masks']:
    for s in p['seeds']:
     if seed_group!='all' and s!=seed_group:continue
     a=index[exp,item,0,m,s];b=index[exp,item,1,m,s]
     if a['status']==b['status']=='completed':pairs.append((a,b))
   for metric in features(''):
    scale=1 if metric=='words' else 100
    items.append(dict(experiment=exp,item=item,seed=seed_group,measure=metric,n=len(pairs),delta=scale*statistics.fmean(b[metric]-a[metric] for a,b in pairs) if pairs else None))
save_csv(results/'item-effects.csv',items)
summary=[]
for exp in sorted({r['experiment'] for r in rows}):
 for metric in features(''):
  vals=[r['delta'] for r in items if r['experiment']==exp and r['measure']==metric and r['seed']=='all' and r['delta'] is not None]
  summary.append(dict(experiment=exp,measure=metric,items=len(vals),mean=statistics.fmean(vals) if vals else None,median=statistics.median(vals) if vals else None,minimum=min(vals) if vals else None,maximum=max(vals) if vals else None))
save_csv(results/'experiment-effects.csv',summary)
coverage={'statuses':dict(Counter(r['status'] for r in rows)),'usage':dict(usage),'listed_cost_usd':(usage['input']*.2+usage['output']*.8)/1e6,'source_hashes':receipt['files'],'request_hash':lock['input_jsonl_sha256']}
(results/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
print(json.dumps(coverage),flush=True)
