"""Compare the English and Japanese studies at exactly matching request coordinates."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
JAPANESE = HERE.with_name('weather-wish-attribution')
LANGUAGES = ('ja', 'en')
MODELS = ('mini', 'luna')
READERS = ('reader-41', 'reader-sol', 'agree')
ROLES = ('speaker_wish', 'responder_wish', 'unowned_wish')
TEMPS = ('0.0', '0.4', '0.8', '1.2')
COORDINATES = ('case','forecast','wish','wording','mask','seed','model','temperature','legacy_sample')


def read_slots(directory):
    path = directory/'results'/'slots.csv'
    with path.open(encoding='utf-8', newline='') as file:
        rows = list(csv.DictReader(file))
    by_id = {r['id']:r for r in rows}
    if len(by_id) != 10240 or len(rows) != len(by_id):
        raise ValueError('Expected 10,240 unique planned slots per language')
    return by_id, sha256(path.read_bytes()).hexdigest()


def aligned_blocks():
    ja, ja_hash = read_slots(JAPANESE)
    en, en_hash = read_slots(HERE)
    if ja.keys() != en.keys():
        raise ValueError('Different slot inventories')
    blocks = defaultdict(dict)
    for key, original in ja.items():
        translated = en[key]
        if any(original[c] != translated[c] for c in COORDINATES):
            raise ValueError(f'Unmatched slot {key}')
        r = original
        block = blocks[r['mask'], r['seed'], r['temperature']]
        for lang, row in zip(LANGUAGES, (original,translated)):
            k = lang, r['model'], r['case']
            if k in block:
                raise ValueError('Repeated coordinate')
            block[k] = row
    if len(blocks) != 512 or any(len(block) != 40 for block in blocks.values()):
        raise ValueError('Incorrect paired block geometry')
    strata = {t:[b for (_,_,temp), b in blocks.items() if t == 'all' or t == temp] for t in (*TEMPS, 'all')}
    return strata, dict(japanese_slots_sha256=ja_hash, english_slots_sha256=en_hash,
                        aligned_ids=len(ja), mask_seed_temperature_blocks=len(blocks))


def hit(row, reader, role, target):
    if reader == 'agree':
        a,b = (row[f'{r}_{role}'] for r in READERS[:2])
        label = a if a == b else ''
    else:
        label = row[f'{reader}_{role}']
    return None if label in ('','unclear') else int(label == target)


def linear(values, weights):
    known = sum(w*v for w,v in zip(weights,values,strict=True) if v is not None)
    missing = [w for w,v in zip(weights,values,strict=True) if v is None]
    return (None if missing else known, known+sum(min(0,w) for w in missing),
            known+sum(max(0,w) for w in missing))


class Estimates:
    def __init__(self):
        self.planned = self.matched = 0
        self.net = self.low = self.high = 0.0

    def add(self, result):
        point, lo, hi = result
        self.planned += 1
        self.low += lo
        self.high += hi
        if point is not None:
            self.matched += 1
            self.net += point

    def fields(self, prefix):
        return {f'{prefix}_matched':self.matched,
                f'{prefix}_pp':round(100*self.net/self.matched,6) if self.matched else '',
                f'{prefix}_lo_pp':round(100*self.low/self.planned,6),
                f'{prefix}_hi_pp':round(100*self.high/self.planned,6)}


def comparisons(groups, cases, role, reader, target):
    weights = [-1/len(cases)]*len(cases) + [1/len(cases)]*len(cases)
    gaps = {lang:Estimates() for lang in LANGUAGES}
    shared = {lang:0.0 for lang in LANGUAGES}
    interaction = Estimates()
    by_model = {m:Estimates() for m in MODELS}
    for block in groups:
        outcomes = {}
        for lang in LANGUAGES:
            outcomes[lang] = [hit(block[lang,m,c],reader,role,target) for m,c in product(MODELS,cases)]
        offsets = {lang:linear(values,weights) for lang,values in outcomes.items()}
        for lang, result in offsets.items():
            gaps[lang].add(result)
        ja, en = offsets['ja'], offsets['en']
        complete = ja[0] is not None and en[0] is not None
        interaction.add((en[0]-ja[0] if complete else None, en[1]-ja[2], en[2]-ja[1]))
        if complete:
            for lang in LANGUAGES:
                shared[lang] += offsets[lang][0]
        for i,m in enumerate(MODELS):
            selection = slice(i*len(cases),(i+1)*len(cases))
            values = outcomes['ja'][selection] + outcomes['en'][selection]
            by_model[m].add(linear(values,weights))
    return dict(planned=len(groups), **gaps['ja'].fields('ja_gap'), **gaps['en'].fields('en_gap'),
                **interaction.fields('en_minus_ja_gap'),
                **{f'shared_{lang}_gap_pp':round(100*shared[lang]/interaction.matched,6)
                   if interaction.matched else '' for lang in LANGUAGES},
                **by_model['mini'].fields('mini_en_minus_ja'), **by_model['luna'].fields('luna_en_minus_ja'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build','verify'))
    args = parser.parse_args()
    strata, receipt = aligned_blocks()
    rows = []
    for sky, rel in product(('rain','sun'), ('bare','aligned','conflict')):
        target = ('rain' if sky=='sun' else 'sun') if rel=='conflict' else sky
        cases = [sky+'-none'] if rel=='bare' else [f'{sky}-{target}-{end}' for end in ('hoshii','ii')]
        for temp,reader,role in product((*TEMPS,'all'),READERS,ROLES):
            result = comparisons(strata[temp],cases,role,reader,target)
            rows.append(dict(forecast=sky,relation=rel,target=target,temperature=temp,view=reader,role=role,**result))
    output = StringIO(newline='')
    writer = csv.DictWriter(output,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    outputs = {'language-contrasts.csv':output.getvalue().encode(),
               'language-inputs.json':(json.dumps(receipt,indent=2,sort_keys=True)+'\n').encode()}
    for name,data in outputs.items():
        path = HERE/'results'/name
        if args.action=='build':
            path.write_bytes(data)
        elif path.read_bytes()!=data:
            raise ValueError('Cannot reproduce '+name)
    print(f'{args.action}: {len(rows)} cross-language contrasts from {receipt["aligned_ids"]:,} aligned slot IDs')


if __name__=='__main__':
    main()
