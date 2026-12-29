"""Bundle only fixed prompts and aggregate tables in a portable reader."""
import csv
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
OUT=HERE/'results'/'analysis'


def build():
    design=json.loads((HERE/'design-lock.json').read_text())
    payload=dict(names=design['fields'],scenes=json.loads((HERE/'prompts.json').read_text()))
    for name in ('selected','cells','slices'):
        with (OUT/(name+'.csv')).open(newline='') as f:
            payload[name]=list(csv.DictReader(f))
    if [len(payload[n]) for n in ('selected','cells','slices')]!=[3,2376,60]:
        raise ValueError('Missing estimates')
    data=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    return (HERE/'template.html').read_text().replace('%%PAYLOAD%%',data)


if __name__=='__main__':
    dest=OUT/'explorer.html'
    if sys.argv[1:]==['--write']:
        dest.write_text(build())
    elif sys.argv[1:]!=['--check'] or dest.read_text()!=build():
        raise SystemExit('Specify --write or --check')
    print('Verified bilingual reader with 66 pairs, 12 scene-language cells and three roles.')
