"""Compare average levels and middle-wave dips across two overlapping studies."""
import csv
import io
import itertools
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/movement'
NAMES = ['Heart', 'Emotion', 'Stone', 'Veln']
TIMES = ['early', 'middle', 'late']
FACTORS = ['system', 'line', 'menu', 'insert', 'position']
ALL = list(itertools.product(['ja', 'en'], ['checked', 'ready'], ['AA', 'AB', 'BA', 'BB'],
                             ['ja', 'en'], ['XY', 'YX']))
FOCUS = ('ja', 'ready', 'BA', 'en', 'YX', 'Heart')


def paths(study):
    result = {}
    folder = ROOT / 'experimental' / ('movement-' + study) / 'results/analysis'
    with (folder / 'paths.csv').open(newline='') as f:
        for row in csv.DictReader(f):
            key = tuple(row[k] for k in FACTORS) + (int(row['seed']), row['temp'])
            if key in result:
                raise ValueError(f'Duplicate path {key}')
            suffix = 'Field' if study == 'lexicon' else ''
            result[key] = {m: tuple(row[w+'_'+m+suffix] for w in TIMES) for m in NAMES}
            if any(d not in ('', '1','2','3','4','5','6','7') for triple in result[key].values() for d in triple):
                raise ValueError(f'Unexpected action {key}')
    keys = {c + (s, t) for c in ALL for s in range(140001, 140013) for t in ['0', '0.4', '0.8', '1.2']}
    if set(result) != keys:
        raise ValueError(f'Unexpected path coverage in {study}')
    return result


def summarize(earlier, later, common=False, split=False):
    for c in ALL:
        keys = [k for k in earlier if k[:5] == c]
        for name in NAMES:
            required = NAMES if common else [name]
            valid = [k for k in keys if all(all(panel[k][m]) for panel in (earlier, later) for m in required)]
            record = []
            for side, panel in enumerate((earlier, later)):
                keep = [k for k in valid if not split or int(k[5] > 140006) == side]
                counts = [sum(panel[k][name][i] == '6' for k in keep) for i in range(3)]
                a, b, d = counts
                record.extend([len(keep), *counts, 100*sum(counts)/(3*len(keep)),
                               50*(a+d-2*b)/len(keep), int(b < min(a,d))])
            yield (*c, name, *record)


def summary(label, data, center=False):
    def correlation(offset):
        def vector(idx):
            y = [r[idx] for r in data]
            if center:
                means = {c: statistics.mean(r[idx] for r in data if r[:5] == c) for c in ALL}
                y = [r[idx]-means[r[:5]] for r in data]
            return y
        return statistics.correlation(vector(offset), vector(offset+7))
    return [label, len(data), round(correlation(10), 6), round(correlation(11), 6),
            sum(r[12] for r in data), sum(r[19] for r in data), sum(r[12]*r[19] for r in data)]


def emit(name, table):
    buf = io.StringIO()
    csv.writer(buf, lineterminator='\n').writerows(table)
    p = OUT / name
    if sys.argv[1:] == ['--write']:
        p.write_text(buf.getvalue())
    elif sys.argv[1:] != ['--check'] or p.read_text() != buf.getvalue():
        raise SystemExit('Specify --write to regenerate or --check to verify '+name)


def plot(data, checks):
    """Two scatterplots share a reference diagonal, with no jitter."""
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="548" '
           'viewBox="0 0 1000 548" role="img" aria-labelledby="title desc">',
           '<title id="title">Repeat stops across two experiments · 再停止の再現性</title>',
           '<desc id="desc">256 name and context combinations. Mean r = %.3f. Middle dip r = %.3f.</desc>'
           % tuple(checks[1][2:4]),
           '<rect width="100%" height="100%" fill="#fffdf7"/>',
           '<g font-family="system-ui,sans-serif" fill="#163a37">']
    for panel, (heading, idx, ticks) in enumerate([
            ('Mean · 平均再停止率 (%)', 10, [0,25,50,75,100]),
            ('Middle dip · 中間の落ち込み (pt)', 11, [-60,-30,0,30,60])]):
        dx = 80 + 490*panel
        svg.append(f'<text x="{dx}" y="35" font-size="19" font-weight="600">{heading}</text>')
        def x(v):
            return dx + 375 * (v-ticks[0])/(ticks[-1]-ticks[0])
        def y(v):
            return 440 - (x(v)-dx)
        for t in ticks:
            svg.append(f'<path d="M{x(t)} 65V440 M{dx} {y(t)}h375" stroke="#dce4df"/>')
            svg.append(f'<text x="{x(t)}" y="462" text-anchor="middle">{t}</text>')
            svg.append(f'<text x="{dx-9}" y="{y(t)+5}" text-anchor="end">{t}</text>')
        svg.append(f'<path d="M{dx} 440l375 -375" stroke="#718982" stroke-dasharray="6 5"/>')
        for row in sorted(data,key=lambda r:r[:6]==FOCUS):
            a, b = row[idx], row[idx+7]
            if not all(ticks[0] <= v <= ticks[-1] for v in (a,b)):
                raise ValueError('Check plot scale')
            highlight = row[:6]==FOCUS
            style = ('r="7" fill="#ba4323" stroke="#fffdf7" stroke-width="2"' if highlight
                     else 'r="4.3" fill="#077b72" fill-opacity="0.46"')
            svg.append(f'<circle cx="{x(a):.2f}" cy="{y(b):.2f}" {style}>'
                       f'<title>{" ".join(row[:6])} · {a:.2f} / {b:.2f}</title></circle>')
        svg.append(f'<text x="{dx+188}" y="490" text-anchor="middle">Four names · 4語実験</text>')
        svg.append(f'<text transform="translate({dx-53} 252) rotate(-90)" text-anchor="middle">'
                   'Nine names · 9語実験</text>')
        svg.append(f'<text x="{dx+375}" y="35" text-anchor="end" font-weight="600">'
                   f'r = {checks[1][panel+2]:.3f}</text>')
    svg += ['<circle cx="80" cy="524" r="6" fill="#ba4323"/>',
            '<text x="95" y="529">Heart · JA system · Ready (EN) · BA · Collapse → Heart</text>',
            '<text x="945" y="529" text-anchor="end">256 cells · 256条件</text>', '</g></svg>']
    return '\n'.join(svg)+'\n'


def main():
    old, new = paths('lexicon'), paths('distance')
    data = list(summarize(old, new))
    common = list(summarize(old, new, common=True))
    split = list(summarize(old, new, common=True, split=True))
    history = ROOT / 'experimental/movement-distance/results/analysis/history.csv'
    with history.open(newline='') as f:
        prior = list(csv.DictReader(f))
    lookup = {tuple(r[k] for k in FACTORS+['name']): r for r in prior}
    if len(lookup) != len(prior) or len(prior) != len(data):
        raise ValueError('History coverage')
    for r in data:
        source = lookup[r[:6]]
        if [int(source[k]) for k in ['n', *['prior_'+w for w in TIMES], *TIMES]] != list(r[6:10]+r[14:17]):
            raise ValueError(f'Wave totals disagree for {r[:6]}')
    fields = ['n', *TIMES, 'mean', 'depth', 'strict_dip']
    header = FACTORS + ['name'] + [s+'_'+k for s in ['old','new'] for k in fields]
    emit('overlap.csv', [header]+[[round(x, 6) if isinstance(x, float) else x for x in r] for r in data])
    checks = [
        ['sample','cells','mean_r','depth_r','raw_old_dips','raw_new_dips','raw_both_dips'],
        summary('per_name', data),
        summary('without_focus', [r for r in data if r[:6] != FOCUS]),
        summary('ready_without_focus', [r for r in data if r[1] == 'ready' and r[:6] != FOCUS]),
        summary('without_veln', [r for r in data if r[5] != 'Veln']),
        summary('complete_48', [r for r in data if r[6] == 48]),
        summary('four_names_complete', common),
        summary('within_context', common, True),
        summary('disjoint_seeds', split),
        summary('disjoint_within_context', split, True),
    ]
    for i in (0, 1, 2, 4, 5):
        for v in sorted(set(r[i] for r in data)):
            checks.append(summary(v, [r for r in data if r[i] == v]))
    emit('repeatability.csv', checks)
    figure = OUT / 'repeatability.svg'
    svg = plot(data, checks)
    if sys.argv[1:] == ['--write']:
        figure.write_text(svg)
    elif figure.read_text() != svg:
        raise ValueError('Plot changed')
    for row in checks[:7]:
        print(*row)


if __name__ == '__main__':
    main()
