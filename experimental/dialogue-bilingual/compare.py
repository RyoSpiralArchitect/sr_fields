"""Compare GPT-4.1 mini and GPT-6 Luna on identical bilingual slots."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from itertools import product
import json
from pathlib import Path
import runpy
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from luna import BASE_RUN, RUN, RATES, design, freeze, write_locked

BASE = runpy.run_path(str(HERE/'analyze.py'))
MODELS = ('mini', 'luna')
LANGUAGES, FAMILIES = BASE['LANGUAGES'], BASE['FAMILIES']
MARKERS = BASE['NAMES']
SAVE_CSV = BASE['save_csv']
RESULTS = HERE/'results'/'model-comparison'
SLOT_KEYS = ('shard','block','scene','opening','wording','mask','seed','user_lang','field_lang','family','in_reading')
SEMANTIC = ('action','information')
LANGUAGE_LABELS = ('en','ja','mixed','other','unclear')


def datasets():
    lock = freeze()
    mini, _, mini_runs, protocol = BASE['reconcile'](BASE_RUN, provider_details=True)
    luna, _, luna_runs, luna_protocol = BASE['reconcile'](RUN, replay_lock=lock, provider_details=True)
    rows = {'mini':mini,'luna':luna}
    provider = {'mini':(mini_runs,protocol),'luna':(luna_runs,luna_protocol)}
    for a, b in zip(mini,luna,strict=True):
        if any(a[k]!=b[k] for k in SLOT_KEYS):
            raise ValueError('Mini and Luna do not have the same ordered slots')
    return rows, provider, protocol, lock


def packet(rows):
    distinct = {(r['scene'],r['reply']) for items in rows.values() for r in items
                if r['in_reading'] and r['status']=='completed'}
    ordered = sorted(distinct,key=lambda pair:design.sha(design.packed(['paired-bilingual-v1',*pair])))
    return [dict(id=f'{i:03}',scene=scene,reply=reply) for i,(scene,reply) in enumerate(ordered,1)]


def write_packet(forms):
    buffer = io.StringIO(newline='')
    writer = csv.DictWriter(buffer,fieldnames=['id','scene','reply'],delimiter='\t',lineterminator='\n')
    writer.writeheader()
    writer.writerows(forms)
    write_locked(RUN/'blind-reading.tsv', buffer.getvalue().encode())


def apply_labels(rows, forms):
    with (RUN/'blind-reading.tsv').open(newline='') as f:
        if list(csv.DictReader(f,delimiter='\t'))!=forms:
            raise ValueError('The reading packet differs from the exact eligible scene and reply forms')
    path = RUN/'blind-labels.tsv'
    with path.open(newline='') as f:
        entries = list(csv.DictReader(f, delimiter='\t'))
    labels = {r['id']:r for r in entries}
    if len(entries)!=len(labels) or (set(labels)!={form['id'] for form in forms}):
        raise ValueError('Reading labels do not cover the exact distinct forms')
    binary = {'0':0, '1':1, '?':None}
    index = {}
    for form in forms:
        r = labels[form['id']]
        if r['language'] not in LANGUAGE_LABELS:
            raise ValueError('Unknown language label in reading')
        index[form['scene'],form['reply']] = (binary[r['action']],binary[r['information']],r['language'])
    receipt = dict(packet_sha256=design.sha(design.packed(forms)), labels_sha256=design.sha(path.read_bytes()),
                   distinct_forms=len(forms), reader='one model reader; only scene and reply visible')
    write_locked(RUN/'reading-lock.json', (json.dumps(receipt,indent=2)+'\n').encode())
    for values in rows.values():
        for r in values:
            if r['in_reading'] and r['status']=='completed':
                action, info, lang = index[r['scene'],r['reply']]
            else:
                action, info, lang = None, None, ''
            r.update(action=action, information=info, observed_language=lang)
    return receipt


def paired_rows(rows):
    pairs, blocks = [], {}
    for a, b in zip(rows['mini'],rows['luna'],strict=True):
        row = {k:a[k] for k in SLOT_KEYS}
        for name, source in zip(MODELS, (a,b)):
            row.update({f'{name}_{k}':source[k] for k in ('status',*MARKERS,*SEMANTIC,'observed_language')})
            row[f'{name}_chars'] = len(source['reply'].strip()) if source['status']=='completed' else None
        condition = tuple(row[k] for k in ('user_lang','field_lang','family'))
        blocks.setdefault(row['block'], {})[condition] = row
        pairs.append(row)
    if len(pairs)!=24576 or len(blocks)!=3072 or any(len(b)!=8 for b in blocks.values()):
        raise ValueError('Incomplete slot design')
    return pairs, list(blocks.values())


def scopes(blocks, protocol):
    for scope in BASE['scopes'](protocol):
        subset = []
        group, scene, level = (scope[k] for k in ('group','scene','level'))
        for block in blocks:
            row = next(iter(block.values()))
            if scene!='all' and row['scene']!=scene:
                continue
            if group=='wording' and row['wording']!=level:
                continue
            if group=='seed' and row['seed']!=level:
                continue
            subset.append(block)
        yield scope, subset
    by_mask = defaultdict(list)
    for block in blocks:
        by_mask[next(iter(block.values()))['mask']].append(block)
    for mask in protocol['masks']:
        yield dict(group='mask',scene='all',level=f'{mask:03x}'), by_mask[mask]


def jointly_scored(blocks, cells, metric):
    complete = []
    for block in blocks:
        values = tuple(block[c][f'{model}_{metric}'] for model in MODELS for c in cells)
        if None not in values:
            complete.append(values)
    return complete


def percent(numerator, denominator):
    return 100*numerator/denominator if denominator else None


def question_contrast(values, planned):
    n = len(values)
    mt, mh, lt, lh = [sum(v[i] for v in values) for i in range(4)]
    return dict(planned=planned,n=n,mini_talk=mt,mini_help=mh,luna_talk=lt,luna_help=lh,
                mini_delta_pp=percent(mh-mt,n),luna_delta_pp=percent(lh-lt,n),shift_pp=percent((lh-lt)-(mh-mt),n))


def contrasts(blocks, protocol):
    effects, interactions = [], []
    for scope, subset in scopes(blocks,protocol):
        for user, field, marker in product(LANGUAGES,LANGUAGES,MARKERS):
            cells = [(user,field,family) for family in FAMILIES]
            observed = jointly_scored(subset,cells,marker)
            effects.append(dict(**scope,user_lang=user,field_lang=field,measure=marker,
                                **question_contrast(observed,len(subset))))
        if scope['group'] in ('wording','mask'):
            continue
        for varied, fixed in product(('user','field'),LANGUAGES):
            cells = ([(lang,fixed,family) for lang,family in product(LANGUAGES,FAMILIES)] if varied=='user'
                     else [(fixed,lang,family) for lang,family in product(LANGUAGES,FAMILIES)])
            observed = jointly_scored(subset,cells,'question')
            n = len(observed)
            mini = sum((v[3]-v[2])-(v[1]-v[0]) for v in observed)
            luna = sum((v[7]-v[6])-(v[5]-v[4]) for v in observed)
            interactions.append(dict(**scope,varied=varied,fixed_lang=fixed,planned=len(subset),n=n,
                                     mini_interaction_pp=percent(mini,n),luna_interaction_pp=percent(luna,n),
                                     shift_pp=percent(luna-mini,n)))
    return effects, interactions


def levels(pairs):
    summaries = []
    conditions = [('all','all','all'),*BASE['CONDITIONS']]
    for u,f,b in conditions:
        selected = [r for r in pairs if u=='all' or (r['user_lang'],r['field_lang'],r['family'])==(u,f,b)]
        complete = [r for r in selected if r['mini_status']==r['luna_status']=='completed']
        shifts = Counter((r['mini_question'],r['luna_question']) for r in complete)
        row = dict(user_lang=u,field_lang=f,family=b,planned=len(selected),n=len(complete),
                   mini_eligible=sum(r['mini_status']=='completed' for r in selected),
                   luna_eligible=sum(r['luna_status']=='completed' for r in selected),
                   both_question=shifts[1,1],mini_only_question=shifts[1,0],
                   luna_only_question=shifts[0,1],neither_question=shifts[0,0])
        for model in MODELS:
            row[f'{model}_median_chars'] = median(r[f'{model}_chars'] for r in complete) if complete else None
        summaries.append(row)
    return summaries


def repetition(rows, protocol):
    by_prompt = {model:defaultdict(dict) for model in MODELS}
    for model, items in rows.items():
        for r in items:
            if r['status']=='completed':
                prompt = r['block'].rsplit('-s',1)[0]
                cell = (r['user_lang'],r['field_lang'],r['family'])
                by_prompt[model][(*cell,prompt)][r['seed']] = r['reply'].strip()
    summaries = []
    planned = len(protocol['cases'])*len(protocol['masks'])//(len(LANGUAGES)*len(FAMILIES))
    for condition in BASE['CONDITIONS']:
        eligible = [key for key,cells in by_prompt['mini'].items() if key[:3]==condition
                    and len(cells)==len(protocol['seeds'])
                    and len(by_prompt['luna'].get(key,{}))==len(protocol['seeds'])]
        row = dict(zip(('user_lang','field_lang','family'),condition),planned=planned,n=len(eligible))
        for name in MODELS:
            unique = Counter(len(set(by_prompt[name][key].values())) for key in eligible)
            for i in range(1,len(protocol['seeds'])+1):
                row[f'{name}_unique_{i}'] = unique[i]
        summaries.append(row)
    return summaries


def semantic_contrasts(blocks):
    sample = [b for b in blocks if next(iter(b.values()))['in_reading']]
    summaries = []
    for user, field, metric in product(LANGUAGES,(*LANGUAGES,'all'),SEMANTIC):
        fields = LANGUAGES if field=='all' else (field,)
        observed = []
        for lang in fields:
            observed.extend(jointly_scored(sample,[(user,lang,b) for b in FAMILIES],metric))
        summaries.append(dict(user_lang=user,field_lang=field,measure=metric,
                              **question_contrast(observed,len(sample)*len(fields))))
    return summaries


def coverage(rows, provider):
    summary = {}
    for model, (runs, protocol) in provider.items():
        usage = Counter()
        for r in runs.values():
            usage.update(r['usage'])
        if model=='mini':
            price = .20*usage['input']+.80*usage['output']
        else:
            uncached = usage['input']-usage['cached_input']-usage['cache_write']
            assert uncached>=0
            price = (RATES['input']*uncached+RATES['cached_input']*usage['cached_input']
                     +RATES['cache_write']*usage['cache_write']+RATES['output']*usage['output'])
        summary[model] = dict(model=protocol['model'],statuses=dict(Counter(r['status'] for r in rows[model])),
                              usage=dict(usage),estimated_listed_batch_usd=round(price/1e6,9),shards=runs)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('blind','reveal'))
    args = parser.parse_args()
    rows, provider, protocol, lock = datasets()
    forms = packet(rows)
    if args.action=='blind':
        write_packet(forms)
        print(f'{len(forms)} distinct eligible scene/reply forms in the fixed 512-slot reading.')
        return
    reading = apply_labels(rows,forms)
    pairs, blocks = paired_rows(rows)
    effects, interactions = contrasts(blocks,protocol)
    RESULTS.mkdir(parents=True,exist_ok=True)
    counts = coverage(rows,provider)
    summary = dict(models=counts,reading=reading,replay_lock_sha256=design.sha((HERE/'luna-lock.json').read_bytes()),
                   planned_per_model=lock['requests'])
    for name, records in {
        'slots.csv': pairs,
        'effects.csv': effects,
        'language-interactions.csv': interactions,
        'response-levels.csv': levels(pairs),
        'exact-repetition.csv': repetition(rows,protocol),
        'reading.csv': [dict(model=name,**r) for name in MODELS for r in BASE['reading_summary'](rows[name])],
        'reading-effects.csv': semantic_contrasts(blocks),
    }.items():
        SAVE_CSV(RESULTS/name,records)
    (RESULTS/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({'models':{k:v['statuses'] for k,v in counts.items()},'reading':reading}))


if __name__=='__main__':
    main()
