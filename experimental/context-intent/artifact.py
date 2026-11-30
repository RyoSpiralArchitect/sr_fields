"""Create an offline bilingual response reader and standalone quantitative figure."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
import zipfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import HERE,ROOT,RUN,read,sha,cases
from measures import METRICS,measure

PUBLIC_RESULTS = (
    'common-forms.csv','composition-spectrum-status.json','composition-spectrum.csv',
    'context-by-intent.csv','coverage.json','decoding.json','field-by-intent.csv',
    'field-count.csv','field-effects.csv','field-pairs.csv','fingerprint-matched.csv',
    'paired-phrases.csv','prompt-differences.csv','rates.csv','reply-projection.json',
    'slot-features.csv','text-similarity.csv','wording-diversity.csv',
)
RECEIPT_SOURCES = ('reader.html','artifact.py','analyze.py','decode.py','verify.py','spectrum.py','spectrum-plan.md')


def table(name):
    with (HERE/'results'/name).open() as f:return list(csv.DictReader(f))


def main():
    protocol=HERE/'protocol.json'
    earlier_protocol=HERE.parent/'english-powerset'/'protocol.json'
    design_lock=HERE/'design-lock.json'
    reply_rows=RUN/'replies.csv'
    sources={name:HERE/name for name in RECEIPT_SOURCES}
    dest=ROOT/'build'/'context-intent'
    results=HERE/'results'
    copies={'LICENSE':ROOT/'LICENSE','NOTICE':ROOT/'NOTICE',
            'report.md':HERE/'observations.md','report.ja.md':HERE/'observations.ja.md'}
    generated={name:dest/name for name in ('index.html','field-effects.png',*copies)}
    public_members={f'results/{name}':results/name for name in PUBLIC_RESULTS}
    receipt_path=dest/'receipt.json'
    archive_path=dest/'sr-fields-context-intent.zip'
    svg=results/'field-effects.svg'
    inputs=(*copies.values(),*sources.values(),protocol,earlier_protocol,design_lock,reply_rows)
    for path in (*inputs,*generated.values(),*public_members.values(),receipt_path,archive_path,svg):
        if path.resolve()!=path or path.exists() and not path.is_file():
            raise ValueError(f'Artifact path must be a regular file without symlinks: {path.name}')
    p=read(protocol);old=read(earlier_protocol)
    fields,seeds,case_list=old['fields_in_bit_order'],p['seeds'],list(cases())
    dest.mkdir(parents=True,exist_ok=True)
    with reply_rows.open() as f:rows=list(csv.DictReader(f))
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
    html=sources['reader.html'].read_text().replace('%%DATA%%',encoded)
    generated['index.html'].write_text(html)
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
    fig.savefig(generated['field-effects.png'],dpi=180)
    fig.savefig(svg,metadata={'Date':None})
    plt.close(fig)
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    for name,src in copies.items():
        generated[name].write_bytes(src.read_bytes())
    contents={}
    for name,path in {**generated,**public_members}.items():
        if path.resolve()!=path or not path.is_file():
            raise ValueError(f'Artifact path must be a regular file without symlinks: {path.name}')
        contents[name]=path.read_bytes()
    receipt={'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
             'design':read(design_lock),'coverage':coverage,'projection_sha256':sha(contents['results/reply-projection.json']),
             'artifact_sources_sha256':{name:sha(path.read_bytes()) for name,path in sources.items()},
             'files':{name:sha(raw) for name,raw in contents.items()}}
    contents['receipt.json']=(json.dumps(receipt,indent=2,sort_keys=True)+'\n').encode()
    receipt_path.write_bytes(contents['receipt.json'])
    with NamedTemporaryFile(dir=dest,prefix='.context-intent-',delete=False) as temp:
        temporary=Path(temp.name)
    try:
        with zipfile.ZipFile(temporary,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for name,raw in sorted(contents.items()):
                z.writestr(name,raw)
        temporary.replace(archive_path)
    finally:
        temporary.unlink(missing_ok=True)
    print(json.dumps({'eligible':data['eligible'],'distinct_exact_replies':len(forms),'artifact':str(dest/'index.html')}))


if __name__=='__main__':main()
