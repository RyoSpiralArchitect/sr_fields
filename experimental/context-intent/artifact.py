"""Create an offline bilingual response reader and standalone quantitative figure."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import HERE,ROOT,RUN,read,sha,cases,bindings
from measures import METRICS,measure


def table(name):
    with (HERE/'results'/name).open() as f:return list(csv.DictReader(f))


def main():
    p=read(HERE/'protocol.json');old=read(HERE.parent/'english-powerset'/'protocol.json')
    fields,seeds,case_list=old['fields_in_bit_order'],p['seeds'],list(cases())
    dest=ROOT/'build'/'context-intent';dest.mkdir(parents=True,exist_ok=True)
    with (RUN/'replies.csv').open() as f:rows=list(csv.DictReader(f))
    public={(r['case'],r['mask'],r['seed']):r for r in table('slot-features.csv')}
    assert len(rows)==49152 and len(public)==49152
    seen=set();forms=sorted({r['reply'] for r in rows if r['status']=='completed'});lookup={t:i for i,t in enumerate(forms)}
    slots=[[None]*12 for _ in range(4096)]
    for r in rows:
        key=r['case'],r['mask'],r['seed'];assert key not in seen;seen.add(key)
        assert public[key]['status']==r['status']
        if r['status']!='completed':continue
        calculated=measure(r['reply'],r['context'])
        assert all(int(public[key][m])==calculated[m] for m in METRICS)
        slots[int(r['mask'])][seeds.index(int(r['seed']))*4+case_list.index(r['case'])]=lookup[r['reply']]
    rates={c:{} for c in case_list};effects={c:{f:{} for f in fields} for c in case_list}
    for r in table('rates.csv'):
        if r['seed']=='all':rates[r['case']][r['measure']]={'n':int(r['n']),'mean':float(r['mean']) if r['mean'] else None}
    for r in table('field-effects.csv'):
        effects[r['case']][r['field']][r['measure']]={'n':int(r['matched_blocks']),'delta':float(r['delta']) if r['delta'] else None}
    coverage=read(HERE/'results'/'coverage.json')
    data={'cases':case_list,'fields':fields,'seeds':seeds,'prompts':cases(),'forms':forms,'slots':slots,'rates':rates,'effects':effects,
          'eligible':sum(r['status']=='completed' for r in rows),'cost':sum(c['listed_cost_usd'] for c in coverage.values())}
    encoded=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
    html=(HERE/'reader.html').read_text().replace('%%DATA%%',encoded)
    (dest/'index.html').write_text(html)
    projection={'cases':case_list,'seeds':seeds,'fields':fields,'forms':forms,'slots':slots}
    (HERE/'results'/'reply-projection.json').write_text(json.dumps(projection,ensure_ascii=False,separators=(',',':'))+'\n')
    plt.rcParams.update({'svg.hashsalt':'context-intent','font.size':10,'figure.facecolor':'#f8f7ef','axes.facecolor':'#f8f7ef'})
    fig,axes=plt.subplots(1,3,figsize=(14,6.8),layout='constrained')
    for ax,metric,title in zip(axes,['question','suggestion_marker','listening_marker'],['Question mark','Suggestion expression','Listening expression']):
        a=np.array([[effects[c][f][metric]['delta'] if effects[c][f][metric]['delta'] is not None else np.nan for c in case_list] for f in fields])
        image=ax.imshow(a,cmap='BrBG',vmin=-50,vmax=50,aspect='auto')
        ax.set_xticks(range(4),['Deadline\nlisten','Deadline\naction','Creative\nlisten','Creative\naction'],rotation=30,ha='right')
        ax.set_yticks(range(12),fields);ax.set_title(title,pad=12)
        for y in range(12):
            for x in range(4):ax.text(x,y,'—' if not np.isfinite(a[y,x]) else f'{a[y,x]:+.1f}',ha='center',va='center',fontsize=8,color='white' if abs(a[y,x])>32 else '#183633')
    fig.suptitle('One Field added, four conversational requests\nON − OFF at the same other Fields and seed',fontsize=17)
    fig.colorbar(image,ax=axes,shrink=.72,label='Percentage points (color capped at ±50; cells show exact differences)')
    fig.savefig(dest/'field-effects.png',dpi=180)
    fig.savefig(HERE/'results'/'field-effects.svg',metadata={'Date':None})
    plt.close(fig)
    svg=HERE/'results'/'field-effects.svg'
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    for src,name in [(ROOT/'LICENSE','LICENSE'),(ROOT/'NOTICE','NOTICE'),(HERE/'observations.md','report.md'),(HERE/'observations.ja.md','report.ja.md')]:
        if src.exists():(dest/name).write_bytes(src.read_bytes())
    receipt={'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
             'design':read(HERE/'design-lock.json'),'coverage':coverage,'projection_sha256':sha((HERE/'results'/'reply-projection.json').read_bytes()),
             'artifact_sources_sha256':{n:sha((HERE/n).read_bytes()) for n in ['reader.html','artifact.py','analyze.py','decode.py','verify.py','spectrum.py','spectrum-plan.md']},
             'files':{f.name:sha(f.read_bytes()) for f in sorted(dest.iterdir()) if f.is_file() and f.suffix in ('.html','.png','.md')}}
    (dest/'receipt.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    with zipfile.ZipFile(dest/'sr-fields-context-intent.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(dest.iterdir()):
            if f.is_file() and f.suffix!='.zip':z.write(f,f.name)
        for f in sorted((HERE/'results').iterdir()):
            if f.suffix in ('.csv','.json'):z.write(f,'results/'+f.name)
    print(json.dumps({'eligible':data['eligible'],'distinct_exact_replies':len(forms),'artifact':str(dest/'index.html')}))


if __name__=='__main__':main()
