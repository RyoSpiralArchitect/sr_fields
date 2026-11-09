"""Reconcile all slots and calculate finite-design context/intent/Field contrasts."""
from collections import Counter
import csv
import importlib.util
from itertools import combinations
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from run import RUN, PARENT, bindings, cases, read, sha, verified
from measures import METRICS, measure
from features import words

spec = importlib.util.spec_from_file_location('parent_analysis', PARENT / 'analyze.py')
parent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parent)
save_csv, outcome = parent.save_csv, parent.outcome
P = read(HERE / 'protocol.json')
OLD = read(PARENT / 'protocol.json')
FIELDS, SEEDS, CASES = OLD['fields_in_bit_order'], P['seeds'], list(cases())
RESULTS = HERE / 'results'
COMPARISONS = [('deadline-listen','deadline-action'), ('creative-listen','creative-action'),
               ('deadline-listen','creative-listen'), ('deadline-action','creative-action')]


def collect():
    rows, coverage = [], {}
    for seed in SEEDS:
        lock, sub, run, _ = verified(seed)
        receipt = read(run / 'collection.json')
        job = receipt['batch']
        assert job['status'] in ('completed','failed','cancelled','expired')
        assert job['metadata']['design_sha256'] == sub['input_jsonl_sha256']
        expected = {f'{case}-m{mask:03x}-s{seed}': (case,mask) for case in CASES for mask in range(4096)}
        returned = {}
        for name, digest in receipt['files'].items():
            assert name in ('output.jsonl','errors.jsonl')
            raw = (run / name).read_bytes()
            assert sha(raw) == digest
            for line in raw.splitlines():
                item = json.loads(line)
                assert item['custom_id'] in expected and item['custom_id'] not in returned
                returned[item['custom_id']] = item
        if job['status'] == 'completed':
            assert job['request_counts']['total'] == len(expected)
        usage, statuses, backends = Counter(), Counter(), Counter()
        for key, (case,mask) in expected.items():
            status, text, body = outcome(returned.get(key), P['model'])
            context, intent = case.split('-')
            fp = body.get('system_fingerprint') or ''
            row = dict(case=case, context=context, intent=intent, mask=mask, seed=seed, active=mask.bit_count(),
                       status=status, backend=fp, reply=text)
            row.update(measure(text,context) if status == 'completed' else dict.fromkeys(METRICS))
            rows.append(row)
            statuses[status] += 1
            if status == 'completed':
                backends[fp or '(unreported)'] += 1
            u = body.get('usage') or {}
            if all(isinstance(u.get(k),int) and u[k]>=0 for k in ('prompt_tokens','completion_tokens')):
                usage.update(input=u['prompt_tokens'],output=u['completion_tokens'],reported_slots=1,
                             cached_input=(u.get('prompt_tokens_details') or {}).get('cached_tokens',0))
        coverage[str(seed)] = {'statuses':dict(statuses), 'usage':dict(usage), 'backends':dict(backends),
                               'files_sha256':receipt['files'], 'requests_sha256':sub['input_jsonl_sha256'],
                               'provider_counts':job['request_counts'], 'status':job['status'],
                               'times_unix':{k:job.get(k) for k in ('created_at','in_progress_at','finalizing_at','completed_at','failed_at','expired_at')},
                               'listed_cost_usd':(usage['input']*.20+usage['output']*.80)/1e6}
    RESULTS.mkdir(exist_ok=True)
    (RUN / 'replies.csv').touch(mode=0o600,exist_ok=True)
    save_csv(RUN / 'replies.csv',rows)
    save_csv(RESULTS / 'slot-features.csv',[{k:v for k,v in r.items() if k!='reply'} for r in rows])
    (RESULTS / 'coverage.json').write_text(json.dumps(coverage,indent=2,sort_keys=True)+'\n')
    return rows,coverage


def arrays(rows):
    values = {c:np.full((4096,3,len(METRICS)),np.nan) for c in CASES}
    texts = {c:{} for c in CASES}
    fps = {c:np.full((4096,3),'',dtype=object) for c in CASES}
    for r in rows:
        if r['status']!='completed': continue
        c,m,s=r['case'],int(r['mask']),int(r['seed'])
        values[c][m,SEEDS.index(s)] = [float(r[k]) for k in METRICS]
        texts[c][m,s] = tuple(words(r['reply']))
        fps[c][m,SEEDS.index(s)] = r['backend']
    return values,texts,fps


def estimates(label,diffs,metrics=METRICS):
    rows=[]
    for metric in metrics:
        a=diffs[:,:,METRICS.index(metric)]
        counts=np.isfinite(a).sum(axis=0)
        totals=np.nansum(a,axis=0)
        n=int(counts.sum())
        scale=1 if metric=='words' else 100
        row={**label,'measure':metric,'unit':'words' if metric=='words' else 'pp',
             'matched_blocks':n,'delta':float(totals.sum())*scale/n if n else None}
        for s,c,t in zip(SEEDS,counts,totals):
            row[f'n_s{s}']=int(c)
            row[f'delta_s{s}']=float(t)*scale/int(c) if c else None
        rows.append(row)
    return rows


def factorial(values,fps):
    mains,pairs,stimuli,switches,sensitivity=[],[],[],[],[]
    masks=np.arange(4096)
    intents={c:values[c+'-action']-values[c+'-listen'] for c in P['contexts']}
    cross=intents['creative']-intents['deadline']
    for a,b in COMPARISONS:
        label={'from_case':a,'to_case':b}
        delta=values[b]-values[a]
        stimuli.extend(estimates(label,delta))
        same=(fps[a]!='') & (fps[a]==fps[b])
        sensitivity.extend(estimates(label,np.where(same[:,:,None],delta,np.nan)))
    save_csv(RESULTS/'context-by-intent.csv',estimates({'contrast':'creative intent change minus deadline intent change'},cross))
    for i,field in enumerate(FIELDS):
        bit=1<<i
        off=masks[(masks&bit)==0]
        for c in CASES:
            d=values[c][off|bit]-values[c][off]
            mains.extend(estimates({'case':c,'field':field},d))
            same=(fps[c][off]!='') & (fps[c][off]==fps[c][off|bit])
            sensitivity.extend(estimates({'from_case':c+' OFF '+field,'to_case':c+' ON '+field},
                                         np.where(same[:,:,None],d,np.nan)))
        for context,delta in intents.items():
            switches.extend(estimates({'contrast':context+' action-minus-listen','field':field},delta[off|bit]-delta[off]))
        switches.extend(estimates({'contrast':'context-by-intent','field':field},cross[off|bit]-cross[off]))
    for i,j in combinations(range(12),2):
        x,y=1<<i,1<<j
        off=masks[(masks&(x|y))==0]
        for c,a in values.items():
            pairs.extend(estimates({'case':c,'first':FIELDS[i],'second':FIELDS[j]},
                                   a[off|x|y]-a[off|x]-a[off|y]+a[off],P['primary_metrics']))
    for name,rows in [('field-effects',mains),('field-pairs',pairs),('prompt-differences',stimuli),
                      ('field-by-intent',switches),('fingerprint-matched',sensitivity)]:
        save_csv(RESULTS/(name+'.csv'),rows)


def describe(values,texts):
    rates,variety,curves,phrases,similarities,common=[],[],[],[],[],[]
    for c,a in values.items():
        for si in [None,0,1,2]:
            selected=a if si is None else a[:,si:si+1]
            for j,metric in enumerate(METRICS):
                v=selected[:,:,j]
                n=int(np.isfinite(v).sum())
                rates.append({'case':c,'seed':'all' if si is None else SEEDS[si],'measure':metric,
                              'n':n,'sum':int(np.nansum(v)),'mean':float(np.nansum(v))/n if n else None})
        for count in range(13):
            selected=a[[m for m in range(4096) if m.bit_count()==count]]
            for j,metric in enumerate(METRICS):
                v=selected[:,:,j];n=int(np.isfinite(v).sum())
                curves.append({'case':c,'active':count,'measure':metric,'n':n,'mean':float(np.nansum(v))/n if n else None})
        forms=Counter(texts[c].values());n=sum(forms.values())
        entropy=-sum(v/n*math.log2(v/n) for v in forms.values()) if n else None
        variety.append({'case':c,'n':n,'unique_normalized':len(forms),'entropy_bits':entropy,
                        'effective_forms':2**entropy if n else None,'top5_share':sum(v for _,v in forms.most_common(5))/n if n else None})
        for tokens,count in forms.most_common(10):
            common.append({'case':c,'normalized_reply':' '.join(tokens),'count':count,'share':count/n})
    for a,b in COMPARISONS:
        keys=texts[a].keys()&texts[b].keys()
        support,delta=Counter(),Counter()
        same,jaccard=0,0
        for key in sorted(keys):
            x,y=texts[a][key],texts[b][key]
            bx,by=set(zip(x,x[1:])),set(zip(y,y[1:]))
            support.update(bx);support.update(by)
            delta.update(by-bx);delta.subtract(bx-by)
            same+=x==y
            union=set(x)|set(y)
            jaccard+=len(set(x)&set(y))/len(union) if union else 1
        n=len(keys)
        similarities.append({'from_case':a,'to_case':b,'n':n,'same_normalized':same,'mean_word_set_jaccard':jaccard/n if n else None})
        for sign in [-1,1]:
            candidates=sorted([t for t in delta if delta[t]*sign>0 and support[t]>=30],key=lambda t:(-sign*delta[t],t))
            for t in candidates[:15]:
                phrases.append({'from_case':a,'to_case':b,'phrase':' '.join(t),'pooled_support':support[t],
                                'delta_pp':100*delta[t]/n,'n':n})
    for name,rows in [('rates',rates),('field-count',curves),('wording-diversity',variety),('common-forms',common),
                      ('paired-phrases',phrases),('text-similarity',similarities)]:
        save_csv(RESULTS/(name+'.csv'),rows)


def main():
    rows,coverage=collect()
    values,texts,fps=arrays(rows)
    factorial(values,fps)
    describe(values,texts)
    print(json.dumps({'statuses':{s:c['statuses'] for s,c in coverage.items()},
                      'listed_cost_usd':sum(c['listed_cost_usd'] for c in coverage.values())},indent=2))


if __name__=='__main__': main()
