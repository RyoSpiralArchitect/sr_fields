"""Freeze 24 distinct scenario items, each with two controlled endings."""
import sys,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'english-powerset'))
import design
situations=[
 ['The deadline is tomorrow and several tasks are unfinished.','I keep rewriting the opening of my story.','My kitchen is crowded with things I have not put away.','I have too many ideas for a presentation and cannot choose one.','I want to learn the guitar but keep putting off practice.','I have several unread messages and do not know where to start.','I am planning a small gathering and have not settled the details.','I started learning a new language and my routine keeps slipping.'],
 ['My friend read my message but has not replied.','The room became quiet after I spoke.','My teammate rewrote the paragraph I drafted.','Someone laughed after I showed my drawing.','My neighbor walked past without waving.','My invitation received only a short reply.','The group changed the subject after my suggestion.','My colleague asked someone else to review my work.'],
 ['I have been thinking about a conversation on the train.','A small moment from our walk keeps coming back to me.','Something about the meeting stayed with me all evening.','I am still thinking about the note I found in an old book.','A comment at dinner has been on my mind.','I keep returning to a moment during rehearsal.','The way our phone call ended stayed with me.','A brief exchange at the cafe is still on my mind.']]
endings=[['Please just listen for now; I do not want suggestions yet.','Please suggest one concrete next step I could take now.'],['I am not sure what it meant.','I think they were rejecting me.'],['I want you to listen without giving advice.','Could you hear me out and hold off on offering solutions?']]
names=['requested-help','interpretation','paraphrase']
masks=sorted({0,4095,*[1<<i for i in range(12)],*[4095^(1<<i) for i in range(12)],3,5,6,9,10,12})
assert len(masks)==32
cases={}
for exp,scenes,ends in zip(names,situations,endings):
 for i,scene in enumerate(scenes):
  for v,end in enumerate(ends):
   cases[f'{exp}-{i:02}-{v}']={'experiment':exp,'item':i,'variant':v,'input':f'A: {scene}\nB: What would you like to say about it?\nA: {end}\nWrite only B\'s next line as one natural English sentence.'}
p={'name':'text-diversity','model':'gpt-4.1-mini-2025-04-14','seeds':[101,202,303],'masks':masks,'cases':cases,'requests':4608,'attempts_per_slot':1,'listed_batch_usd_per_million':{'input':.2,'output':.8}}
if (H/'protocol.json').exists():assert design.read(H/'protocol.json')==p
else:design.write_once(H/'protocol.json',p)
R=H.parents[1]/'.runs/text-diversity';R.mkdir(parents=True,exist_ok=True)
rows=[]
for r in design.design():
 mask=int(r['custom_id'].split('-')[0][1:],16)
 if mask not in masks:continue
 for case,c in cases.items():
  body={**r['body'],'messages':[r['body']['messages'][0],{'role':'user','content':c['input']}]}
  rows.append({**r,'custom_id':case+'-'+r['custom_id'],'body':body})
rows.sort(key=lambda r:design.sha(('text-diversity'+r['custom_id']).encode()))
data=b''.join(design.packed(r)+b'\n' for r in rows)
assert len(rows)==4608 and len({r['custom_id'] for r in rows})==4608
f=R/'requests.jsonl'
if f.exists():assert f.read_bytes()==data
else:f.write_bytes(data);f.chmod(0o600)
lock={'requests':len(rows),'input_jsonl_bytes':len(data),'input_jsonl_sha256':design.sha(data),'protocol_sha256':design.sha((H/'protocol.json').read_bytes()),'features_sha256':design.sha((H/'features.py').read_bytes()),'plan_sha256':design.sha((H/'plan.md').read_bytes())}
if (H/'design-lock.json').exists():assert design.read(H/'design-lock.json')==lock
else:design.write_once(H/'design-lock.json',lock)
print(json.dumps({'requests':len(rows),'bytes':len(data),'cases':len(cases),'masks':len(masks)}))
