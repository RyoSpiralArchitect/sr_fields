import csv,sys,math
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H));from features import words
with (H.parents[1]/'.runs/text-diversity/replies.csv').open() as f:rows=list(csv.DictReader(f))
out=[]
for exp in sorted({r['experiment'] for r in rows}):
 for variant in ['0','1']:
  for item in ['all',*map(str,range(8))]:
   group=[r for r in rows if r['experiment']==exp and r['variant']==variant and (item=='all' or r['item']==item) and r['status']=='completed']
   counts=Counter(tuple(words(r['reply'])) for r in group);n=sum(counts.values())
   entropy=-sum(v/n*math.log2(v/n) for v in counts.values()) if n else None
   out.append(dict(experiment=exp,variant=variant,item=item,n=n,unique_normalized=len(counts),entropy=entropy,effective_forms=2**entropy if n else None,top5_share=sum(v for _,v in counts.most_common(5))/n if n else None))
with (H/'results/diversity.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
