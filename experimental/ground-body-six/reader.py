"""Generate a self-contained bilingual reader from interim counts."""
import csv
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
OUT=HERE/'interim'


def rows(name):
    with (OUT/(name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))


def render():
    counts={r['value']:[int(r[t]) for t in ('twin_AB','twins','twin_QQ','tri_QAB','triples','tri_QQQ')]
            for r in rows('counts') if r['region']=='six' and r['axis'] in ('scene','cell')}
    orders={r['lang']+r['order']+r['value']:[int(r[t]) for t in ('named','other','ask')]
            for r in rows('story_orders') if r['axis'] in ('arm','all')}
    matches={r['lang']+r['y']:[int(r[t]) for t in ('NQ','QN','QQ','NN','n')]
             for r in rows('matched_orders') if r['x']=='NUQ'}
    data=dict(cases=json.loads((HERE/'prompts.json').read_text()),counts=counts,orders=orders,matches=matches)
    return (HERE/'template.html').read_text().replace('/*EVIDENCE*/',json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))


if __name__=='__main__':
    target=OUT/'explorer.html'
    if sys.argv[1:]==['--write']:
        target.write_text(render())
    elif sys.argv[1:]==['--check']:
        if target.read_text()!=render():
            raise ValueError('Reader changed')
    else:
        raise SystemExit('Specify --write or --check')
