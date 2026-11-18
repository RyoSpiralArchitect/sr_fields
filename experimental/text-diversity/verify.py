"""Independent public-table paired-effect verification."""
import csv,math,statistics,json
from pathlib import Path
H=Path(__file__).resolve().parent
p=json.loads((H/'protocol.json').read_text())
def read(n):
 with (H/'results'/n).open() as f:return list(csv.DictReader(f))
rows=read('slot-features.csv');assert len(rows)==4608
index={(r['experiment'],int(r['item']),int(r['variant']),int(r['mask']),int(r['seed'])):r for r in rows};assert len(index)==4608
for c in p['cases'].values():
 for m in p['masks']:
  for s in p['seeds']:assert (c['experiment'],c['item'],c['variant'],m,s) in index
for r in read('item-effects.csv'):
 diffs=[]
 for m in p['masks']:
  for s in p['seeds']:
   if r['seed']!='all' and int(r['seed'])!=s:continue
   a=index[r['experiment'],int(r['item']),0,m,s];b=index[r['experiment'],int(r['item']),1,m,s]
   if a['status']==b['status']=='completed':diffs.append(float(b[r['measure']])-float(a[r['measure']]))
 assert len(diffs)==int(r['n'])
 if diffs:assert math.isclose(float(r['delta']),sum(diffs)/len(diffs)*(1 if r['measure']=='words' else 100),abs_tol=1e-10)
for r in read('experiment-effects.csv'):
 vals=[float(x['delta']) for x in read('item-effects.csv') if x['experiment']==r['experiment'] and x['measure']==r['measure'] and x['seed']=='all' and x['delta']!='']
 assert int(r['items'])==len(vals)
 for key,val in [('mean',statistics.fmean(vals)),('median',statistics.median(vals)),('minimum',min(vals)),('maximum',max(vals))]:assert math.isclose(float(r[key]),val,abs_tol=1e-10)
print('Verified 4608 slots, 768 item contrasts and 24 experiment summaries')
