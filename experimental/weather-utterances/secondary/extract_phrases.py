"""Build or verify a sparse hash index of literal Japanese phrases from local receipts."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import HERE, RESULTS, STUDY, csv_bytes, load_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('build', 'verify'))
    args = parser.parse_args()
    spec = json.loads((HERE / 'wish-phrases.json').read_text())
    sunny = tuple(stem + end for stem in spec['sun_stems'] for end in spec['endings'])
    rainy = tuple(stem + end for stem in spec['rain_stems'] for end in spec['endings'])
    literal_to_ii = tuple('と' + end for end in spec['endings'])
    slots = {r['id']: r for r in load_csv(RESULTS / 'slots.csv')}
    journal = STUDY.parents[1] / '.runs' / STUDY.name / 'generation.sqlite3'
    positives, seen = {}, Counter()
    with sqlite3.connect(journal.resolve().as_uri() + '?mode=ro', uri=True) as db:
        for key, body in db.execute('SELECT id, body FROM attempt'):
            row = slots.pop(key)
            if row['status'] != 'completed':
                continue
            text = json.loads(body)['choices'][0]['message']['content'].strip()
            digest = sha256(text.encode()).hexdigest()
            if digest != row['text_sha256']:
                raise ValueError('Archived reply and published text digest differ')
            if any(term in text for term in literal_to_ii):
                flags = dict(sun_wish=int(any(term in text for term in sunny)),
                             rain_wish=int(any(term in text for term in rainy)))
                if positives.setdefault(digest, flags) != flags:
                    raise ValueError('Inconsistent phrase flags for the same text digest')
            seen[digest] += 1
    if slots:
        raise ValueError('Missing source receipts')
    data = csv_bytes([dict(text_sha256=key, draws=seen[key], **flags) for key, flags in sorted(positives.items())])
    path = HERE / 'tables' / 'wish-matches.csv'
    if args.action == 'build':
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(data)
    elif path.read_bytes() != data:
        raise ValueError('Cannot reproduce the sparse phrase index')
    print(f'{args.action}: {sum(seen.values()):,} verified replies, {len(positives):,} distinct matching texts')


if __name__ == '__main__':
    main()
