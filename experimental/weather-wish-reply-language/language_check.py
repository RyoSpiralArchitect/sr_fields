"""Audit the output language from local generation receipts and reconcile public counts."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import re
import subprocess
from reading import generation
from crossed import HERE, RESULTS, RUN, sha
from summarize import csv_bytes
from contrasts import READERS, blocks_from, contrasts, outcome


def scripts(text):
    japanese = bool(re.search(r'[ぁ-ゖァ-ヺ一-龯]',text))
    latin = bool(re.search(r'[a-zA-Z]',text))
    if japanese and latin:
        return 'mixed'
    return 'ja' if japanese else ('latin' if latin else 'neither')


def detect(rows, forms):
    ordered = [dict(form=f,reply=pair[1]) for f,pair in sorted(forms.items())]
    job = subprocess.run(['swift',str(HERE/'identify.swift')],input=json.dumps(ordered).encode(),
                         stdout=subprocess.PIPE,check=True)
    detected = {r['form']:r['language'] for r in json.loads(job.stdout)}
    if detected.keys()!=forms.keys():
        raise ValueError('Incomplete language observations')
    conditions = defaultdict(set)
    for r in rows:
        if r['form']:
            conditions[r['form']].add(r['reply_language'])
    output, flagged = [], []
    for f, pair in sorted(forms.items()):
        reply = pair[1]
        marker = scripts(reply)
        lang = detected[f]
        checked = ((marker=='ja' and lang=='ja') or (marker=='latin' and lang=='en'))
        review = not checked or conditions[f]!={lang}
        row = dict(form=f,script=marker,detector=lang,review=int(review))
        output.append(row)
        if review:
            flagged.append(dict(**row,expected=sorted(conditions[f]),text=reply))
    (RUN/'language-review.json').write_text(json.dumps(flagged,ensure_ascii=False,indent=2)+'\n')
    return output


def load(name):
    with (RESULTS/name).open(newline='') as f:
        return list(csv.DictReader(f))


def aggregate(slots,forms,review):
    forms = {r['form']:r for r in forms}
    if forms.keys() != {r['form'] for r in slots if r['form']}:
        raise ValueError('Form inventories differ')
    pending = {k for k,v in forms.items() if str(v['review'])=='1'}
    if pending != set(review) or any(v not in ('ja','en','mixed','other','und') for v in review.values()):
        raise ValueError('Each flagged form needs an explicit language assessment')
    counts = defaultdict(Counter)
    actual = defaultdict(Counter)
    sensitivity_rows = []
    for r in slots:
        f = r['form']
        lang = (review.get(f) or forms[f]['detector']) if f else 'missing'
        hit=outcome(r,'agree','responder_wish')
        actual[r['model'],r['utterance'],r['reply_language'],lang][hit]+=1
        masked = r.copy()
        if lang!=r['reply_language']:
            for reader in READERS:
                masked[reader+'_responder_wish']=''
        sensitivity_rows.append(masked)
        for t in (str(r['temperature']),'all'):
            c = counts[r['model'],r['utterance'],r['reply_language'],t]
            c[lang]+=1
    compliance = [dict(model=m,utterance=u,reply_language=target,temperature=t,
                 planned=sum(c.values()),matched=c[target],**{k:c[k] for k in ('ja','en','mixed','other','und','missing')})
            for (m,u,target,t),c in sorted(counts.items())]
    sensitivity = [r for r in contrasts(blocks_from(sensitivity_rows))
                   if r['role']=='responder_wish' and r['reader']=='agree' and r['wording']=='both']
    observed = [dict(model=m,utterance=u,reply_language=target,actual_language=lang,draws=sum(c.values()),
                     positive=c[1],negative=c[0],unresolved=c[None])
                for (m,u,target,lang),c in sorted(actual.items())]
    return {'language-compliance.csv':compliance,'compliance-sensitivity.csv':sensitivity,
            'observed-ownership.csv':observed}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=('detect','build','verify'))
    args=p.parse_args()
    RESULTS.mkdir(exist_ok=True)
    if args.action=='detect':
        rows,forms,_=generation()
        matched=detect(rows,forms)
        (RESULTS/'observed-language.csv').write_bytes(csv_bytes(matched))
        print(f'{len(forms)} forms checked, {sum(r["review"] for r in matched)} flagged for text inspection.')
        return
    notes=json.loads((HERE/'language-review.json').read_text())
    slots=load('slots.csv')
    if sha((RESULTS/'slots.csv').read_bytes())!=json.loads((RESULTS/'coverage.json').read_text())['slots_sha256']:
        raise ValueError('Slots changed')
    for filename,rows in aggregate(slots,load('observed-language.csv'),notes).items():
        output=csv_bytes(rows)
        target=RESULTS/filename
        if args.action=='build':
            target.write_bytes(output)
        elif target.read_bytes()!=output:
            raise ValueError(f'{filename} differs')
    print(f'{args.action}: {len(slots)} assigned replies checked.')


if __name__=='__main__':
    main()
