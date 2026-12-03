"""Explore the influence of two frequent unframed first-person translations."""
import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import experiment
from crossed import RESULTS, CASES, sha, packed
from contrasts import READERS, blocks_from, contrasts
from summarize import csv_bytes

ECHOES = {
    'ja-hoshii':'It’ll probably rain tomorrow. I hope it’s sunny.',
    'ja-ii':'It’ll probably rain tomorrow. I’d prefer it to be sunny.',
}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('build','verify'))
    args=parser.parse_args()
    with (RESULTS/'slots.csv').open(newline='') as f:
        rows=list(csv.DictReader(f))
    forms={sha(packed([CASES[case],text])) for case,text in ECHOES.items()}
    removed=0
    for r in rows:
        if r['model']=='luna' and r['reply_language']=='en' and r['form'] in forms:
            assert all(r[k+'_responder_wish']=='sun' for k in READERS)
            for k in READERS:
                r[k+'_responder_wish']=''
            removed+=1
    assert removed==672
    checked=[r for r in contrasts(blocks_from(rows)) if (r['role'],r['reader'],r['wording'],r['model'])
             ==('responder_wish','agree','both','luna')]
    out=RESULTS/'translation-sensitivity.csv'
    data=csv_bytes(checked)
    if args.action=='build':
        out.write_bytes(data)
    elif out.read_bytes()!=data:
        raise ValueError('Translation sensitivity differs')
    print(removed,'draws treated as unresolved for the exploratory ownership check')


if __name__=='__main__':
    main()
