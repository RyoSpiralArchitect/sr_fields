import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
H=Path(__file__).resolve().parent
with (H/'results/item-effects.csv').open() as f:rows=list(csv.DictReader(f))
plt.rcParams.update({'svg.hashsalt':'text-diversity','font.size':11})
fig,axes=plt.subplots(1,3,figsize=(13,5),sharex=True,layout='constrained')
for ax,exp,title in zip(axes,['requested-help','interpretation','paraphrase'],['Listen → concrete step','Uncertain → rejection interpretation','Listening request paraphrase']):
 vals=[float(r['delta']) for r in rows if r['experiment']==exp and r['measure']=='question' and r['seed']=='all']
 ax.axvline(0,color='#a0aaa5',lw=1);ax.hlines(range(8),0,vals,color='#9fbbb0');ax.scatter(vals,range(8),color='#16695f',s=45)
 ax.axvline(sum(vals)/8,color='#976138',ls='--',label='Equal-item mean');ax.set_yticks(range(8),[f'Scenario {i+1}' for i in range(8)]);ax.invert_yaxis();ax.set_title(title,fontsize=11);ax.set_xlabel('Question mark change (percentage points)');ax.legend(fontsize=8)
fig.suptitle('Different scenarios, different response shifts\nEach dot: 32 fixed Field compositions × 3 seeds',fontsize=15)
dest=H.parents[1]/'build/text-diversity';dest.mkdir(parents=True,exist_ok=True)
fig.savefig(dest/'scenario-effects.png',dpi=160)
fig.savefig(H/'results/scenario-effects.svg',metadata={'Date':None})
f=H/'results/scenario-effects.svg';f.write_text('\n'.join(l.rstrip() for l in f.read_text().splitlines())+'\n')
