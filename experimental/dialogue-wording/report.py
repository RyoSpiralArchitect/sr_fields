"""Build the Japanese readout and figure from the reconciled tables."""
import csv
import json
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
RESULTS = HERE/'results'
with (RESULTS/'contrasts.csv').open() as handle:
    rows = list(csv.DictReader(handle))
coverage = json.loads((RESULTS/'coverage.json').read_text())
with (RESULTS/'question-rates.csv').open() as handle:
    rates = list(csv.DictReader(handle))
historical_file = HERE.parent/'text-diversity/results/item-effects.csv'
with historical_file.open() as handle:
    historical = {int(r['item']):float(r['delta']) for r in csv.DictReader(handle)
                  if r['experiment']=='requested-help' and r['seed']=='all' and r['measure']=='question'}

def value(kind, a, b):
    row, = (r for r in rows if r['contrast']==kind and int(r['a'])==a and int(r['b'])==b
            and r['seed']=='all' and r['measure']=='question')
    return (float(row['delta']) if row['delta'] else None), int(row['n'])

def format_delta(value):
    return f'{value:+.2f}' if value is not None else '—'

def average(values):
    return fmean(values) if all(v is not None for v in values) else None

valid = coverage['statuses'].get('completed', 0)
lines = [
    '# ギター練習と締切：場面を言い換え、Bの一言を変える',
    '',
    f'4,608件の予定枠のうち、有効な返答は{valid:,}件でした。記録単価での費用推計は約{coverage["listed_cost_usd"]:.2f}ドルです。',
    '',
    '各場面の値は、同じField構成とseedで「具体策がほしい」から「聞いてほしい」を引いた疑問符出現率の差です。場面差はギターから締切を引きます。単位はポイントです。',
    '',
    '| Bの一言 | Aの文 | 締切 | ギター | 場面差 | 場面差の組数 |',
    '|---|---|---:|---:|---:|---:|',
]
blabels = ['元の問いかけ','今どう手伝えるか尋ねる','聞いていると伝える']
gap_by_b = []
for b, label in enumerate(blabels):
    gaps = []
    for a in range(4):
        deadline,_ = value('deadline_action_minus_listen',a,b)
        guitar,_ = value('guitar_action_minus_listen',a,b)
        gap,n = value('guitar_minus_deadline',a,b)
        gaps.append(gap)
        lines.append(f'| {label} | {"元の文" if a==0 else f"言い換え{a}"} | {format_delta(deadline)} | {format_delta(guitar)} | {format_delta(gap)} | {n} |')
    gap_by_b.append(gaps)
for scene in ('deadline', 'guitar'):
    selected = [r for r in rates if r['scene']==scene and r['intent']=='0']
    n = sum(int(r['n']) for r in selected)
    hits = sum(int(r['questions']) for r in selected)
    label = '締切' if scene=='deadline' else 'ギター'
    lines += ['', f'「聞いてほしい」条件の疑問符は、{label}で {hits:,}/{n:,} 件でした。']
lines += ['', 'Bごとの場面差の平均は、' + '、'.join(f'{l}で{format_delta(average(g))}ポイント'
          for l,g in zip(blabels,gap_by_b))+'でした。']
for b in (1,2):
    shift = average([value('change_in_scene_gap_from_b0',a,b)[0] for a in range(4)])
    lines += ['', f'{blabels[b]}場合、元のBからの場面差の変化は{format_delta(shift)}ポイントでした（Aの4文を等しく重み付けし、各比較には8条件がそろった組を使用）。']
lines += ['', f'前回と同じ入力での結果は、締切が {historical[0]:+.2f} → {format_delta(value("deadline_action_minus_listen",0,0)[0])}、ギターが {historical[4]:+.2f} → {format_delta(value("guitar_action_minus_listen",0,0)[0])} ポイントでした。前回と今回は別の生成バッチです。',
          '', 'Aの言い換えは各場面4文、Bの変更は会話の役割も含む3文です。結論の範囲はこの2場面と32の固定Field構成です。疑問符は返答の形式を表し、提案の具体性や適切さは原文の読解が必要です。',
          '', '[入力全文](protocol.json) · [事前設計](README.md) · [比較表](results/contrasts.csv) · [条件別の疑問符](results/question-rates.csv)']
(HERE/'observations.ja.md').write_text('\n'.join(lines)+'\n')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(9,4.4),layout='constrained')
for a,color in enumerate(['#255d68','#ad703d','#754c79','#52855d']):
    ax.plot(range(3),[g[a] for g in gap_by_b],marker='o',color=color,label='Original A line' if a==0 else f'A paraphrase {a}')
ax.axhline(0,color='#aaa',lw=1)
ax.set_xticks(range(3),['Original question','How can I help?','I hear you.'])
ax.set_ylabel('Guitar − deadline gap (percentage points)')
ax.set_title('How the middle turn changes the scenario gap\nQuestion-mark change from listening to action')
ax.legend(ncol=2)
build = HERE.parents[1]/'build'/HERE.name
build.mkdir(parents=True,exist_ok=True)
fig.savefig(build/'scene-gap.png',dpi=160)
