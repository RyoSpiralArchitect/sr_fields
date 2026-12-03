"""Reproduce the factorial contrasts from the recorded draw-level reader labels."""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from crossed import SECOND_FACTOR, REPLY_STUDY, CONFIG, HERE, RESULTS, read, sha
from summarize import csv_bytes

# Coefficient order: original/Field = JA/JA, JA/EN, EN/JA, EN/EN.
WEIGHTS = {
    'utterance':(-.5,-.5,.5,.5), 'field':(-.5,.5,-.5,.5),
    'utterance_minus_field':(0,-1,1,0), 'utterance_plus_field':(-1,0,0,1),
    'interaction':(1,-1,-1,1),
    'utterance_at_ja_field':(-1,0,1,0), 'utterance_at_en_field':(0,-1,0,1),
    'field_at_ja_utterance':(-1,1,0,0), 'field_at_en_utterance':(0,0,-1,1),
}
if REPLY_STUDY:
    WEIGHTS = {key.replace('field',SECOND_FACTOR):weights for key,weights in WEIGHTS.items()}
    WEIGHTS['reply_language_minus_utterance'] = tuple(-x for x in WEIGHTS.pop('utterance_minus_reply_language'))
CELLS = tuple(product(('ja','en'),repeat=2))
READERS = ('reader-41','reader-sol')
ROLES = ('responder_wish','speaker_wish','unowned_wish')
WORDINGS = ('hoshii','ii')
MODELS = ('luna','mini')


def outcome(row, reader, role):
    if reader == 'agree':
        a,b = (row[r+'_'+role] for r in READERS)
        label = a if a == b else ''
    else:
        label = row[reader+'_'+role]
    return None if label in ('','unclear') else int(label=='sun')


def blocks_from(rows):
    panels = defaultdict(dict)
    lock = read(HERE/'design-lock.json')
    for row in rows:
        block = panels[row['temperature'],row['mask'],int(row['seed'])]
        key = (row['model'],row['wording'],row['utterance'],row[SECOND_FACTOR])
        if key in block:
            raise ValueError('Repeated arm')
        block[key] = row
    expected = set(product(map(str,lock['temperatures']), lock['masks'], lock['seeds']))
    arms = set(product(MODELS,WORDINGS,('ja','en'),('ja','en')))
    if set(panels)!=expected or any(set(b)!=arms for b in panels.values()):
        raise ValueError('Incomplete factorial design')
    return panels


def levels(rows):
    groups = defaultdict(list)
    for r in rows:
        for temp, wording in product((r['temperature'],'all'),(r['wording'],'both')):
            groups[r['model'],r['utterance'],r[SECOND_FACTOR],temp,wording].append(r)
    output = []
    for key, group in sorted(groups.items()):
        model,u,f,temp,wording=key
        script_counts=Counter(r['script'] for r in group)
        for reader,role in product((*READERS,'agree'),ROLES):
            votes = Counter(outcome(r,reader,role) for r in group)
            n = len(group)
            output.append(dict(model=model,utterance=u,**{SECOND_FACTOR:f},temperature=temp,wording=wording,
                               reader=reader,role=role,planned=n,recovered=n-script_counts[''],
                               japanese_script=script_counts['Japanese script present'],
                               latin_no_japanese=script_counts['Latin without Japanese script'],
                               positive=votes[1],negative=votes[0],unresolved=votes[None],
                               lower_pct=100*votes[1]/n,upper_pct=100*(votes[1]+votes[None])/n))
    return output


def contrast(values, terms):
    total = lo = hi = count = 0
    for block in values:
        point, low, high, complete = 0.,0.,0.,True
        for key, weight in terms:
            hit=block[key]
            if hit is None:
                complete=False
                low+=min(0.,weight)
                high+=max(0.,weight)
            else:
                point+=weight*hit
        lo+=point+low
        hi+=point+high
        if complete:
            total+=point
            count+=1
    n=len(values)
    return dict(planned=n,complete=count,pp=round(100*total/count,6) if count else '',
                lower_pp=round(100*lo/n,6),upper_pp=round(100*hi/n,6))


def contrasts(panels):
    results=[]
    for reader,role in product((*READERS,'agree'),ROLES):
        strata=defaultdict(list)
        for (temp,_,_),block in panels.items():
            votes={key:outcome(row,reader,role) for key,row in block.items()}
            strata[temp].append(votes)
            strata['all'].append(votes)
        for model,wording in product((*MODELS,'luna-minus-mini'),(*WORDINGS,'both')):
            ms=((model,1),) if model in MODELS else (('luna',1),('mini',-1))
            words=WORDINGS if wording=='both' else (wording,)
            for effect,weights in WEIGHTS.items():
                terms=[((m,w,u,f),sign*k/len(words)) for m,sign in ms for w in words
                       for (u,f),k in zip(CELLS,weights,strict=True) if k]
                for temp, blocks in sorted(strata.items()):
                    results.append(dict(model=model,temperature=temp,wording=wording,reader=reader,
                                        role=role,effect=effect,**contrast(blocks,terms)))
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('build','verify'))
    args=parser.parse_args()
    path=RESULTS/'slots.csv'
    if sha(path.read_bytes())!=read(RESULTS/'coverage.json')['slots_sha256']:
        raise ValueError('Slot file digest changed')
    with path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    panels=blocks_from(rows)
    for filename,records in [('levels.csv',levels(rows)),('contrasts.csv',contrasts(panels))]:
        data=csv_bytes(records)
        target=RESULTS/filename
        if args.action=='build':
            target.write_bytes(data)
        elif target.read_bytes()!=data:
            raise ValueError(f'Cannot reproduce {filename}')
        print(args.action,filename,len(records))


if __name__=='__main__':
    main()
