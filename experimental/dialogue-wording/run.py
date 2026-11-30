"""Submit once; resume safely, collect, and summarize by scenario item."""
import sys,json,os,subprocess,time
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1]/'.runs/dialogue-wording'
sys.path.insert(0,str(H.parent/'english-powerset'))
import batch,design
p=design.read(H/'protocol.json');lock=design.read(H/'design-lock.json')
data=(R/'requests.jsonl').read_bytes()
assert design.sha(data)==lock['input_jsonl_sha256']
for key,file in [('protocol','protocol.json'),('features','../english-powerset/features.py'),('plan','README.md')]:assert design.sha((H/file).read_bytes())==lock[key+'_sha256']
requests=[json.loads(l) for l in data.splitlines()]
upper=sum(sum(len(m['content'].encode()) for m in r['body']['messages'])+64 for r in requests)*.2/1e6+len(requests)*64*.8/1e6
assert upper<6
print('Conservative listed cost bound:',round(upper,2),flush=True)
if not (R/'batch.json').exists():
 if sys.argv[1:] != ['--submit']:raise SystemExit('No batch receipt; use --submit to start the recorded design')
 if (R/'create-attempt.json').exists():raise RuntimeError('Reconcile ambiguous creation before resuming')
 if not (R/'upload.json').exists():
  key=os.environ['OPENAI_API_KEY'];assert not any(c in key for c in '\n\r"\\')
  if not (R/'file-receipt.json').exists():
   design.write_once(R/'upload-attempt.json',{'sha256':design.sha(data)})
   cmd=['curl','-q','--http1.1','--config','-','--silent','--show-error','--max-time','900','https://api.openai.com/v1/files','--form','purpose=batch','--form','file=@'+str(R/'requests.jsonl')+';filename=dialogue-wording-'+design.sha(data)[:12]+'.jsonl','--write-out','\n%{http_code}']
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
 batch.submit(H,R,experiment='dialogue-wording',expected=4608,measure_file="../english-powerset/features.py")
prior=None
while True:
 state=batch.status(R);safe={k:state.get(k) for k in ['status','request_counts']}
 if safe!=prior:print(json.dumps(safe),flush=True);prior=safe
 if state['status'] in batch.TERMINAL:batch.collect(state,R);break
 time.sleep(30)
subprocess.run([sys.executable, "-I", "-S", str(H/"summarize.py")], check=True)
