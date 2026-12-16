"""Reconstruct comparative metric MDS maps from the published dissimilarities."""
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'movement-distance/results/analysis/pairs.csv'
NAMES = 'Heart Emotion Feeling Mind Body Hand Stone Metal Veln'.split()
SLICES = 'full AA AB BA BB ja en XY YX temp_0 temp_0.4 temp_0.8 temp_1.2'.split()
WAVES = ['early', 'middle', 'late']
AXES = ['stop', *WAVES, 'tv']


def pairs(n):
    return list(itertools.combinations(range(n), 2))


def stress(points, targets):
    residual = sum((abs(points[i] - points[j]) - d) ** 2
                   for (i, j), d in zip(pairs(len(points)), targets))
    return math.sqrt(residual / sum(d * d for d in targets))


def align(z, ref):
    """Least squares alignment of centered configurations, including reflection."""
    def rotate(x):
        dot = sum(a.conjugate() * b for a, b in zip(x, ref))
        return [v * dot / (abs(dot) or 1) for v in x] if dot else x
    candidates = [rotate(z), rotate([v.conjugate() for v in z])]
    return min(candidates, key=lambda x: sum(abs(a - b) ** 2 for a, b in zip(x, ref)))


def embed(n, targets):
    """Complete unit-weight SMACOF. Each contribution is a complex 2-vector."""
    edges = list(zip(pairs(n), targets, strict=True))
    if not all(math.isfinite(d) and d > 0 for d in targets):
        raise ValueError('Expected positive finite dissimilarities')
    rng = random.Random(240901)
    best = math.inf
    for _ in range(6):
        x = [complex(rng.random(), rng.random()) for _ in range(n)]
        for _ in range(500):
            y = [0j] * n
            for (i, j), d in edges:
                delta = x[i] - x[j]
                u = delta * (d / (n * abs(delta))) if delta else 0j
                y[i] += u
                y[j] -= u
            step = sum(abs(a - b) ** 2 for a, b in zip(x, y))
            x = y
            if step < 1e-16 * sum(abs(a) ** 2 for a in x):
                break
        score = stress(x, targets)
        if score < best:
            best, result = score, x
    return result


def pack(values, ref=None):
    n = 8 if len(values) == 28 else 9
    x = embed(n, values)
    if ref:
        x = align(x, ref)
    order = [[] for _ in range(n)]
    for (i, j), d in zip(pairs(n), values):
        order[i].append((d, j))
        order[j].append((d, i))
    nearest = [[j for d, j in row if d == min(row)[0]] for row in order]
    return dict(d=values, xy=[[round(a.real, 6), round(a.imag, 6)] for a in x],
                stress=round(stress(x, values), 7), near=nearest), x


def build():
    groups = {}
    with SOURCE.open(newline='') as f:
        for r in csv.DictReader(f):
            key = r['system'], r['line'], r['subset']
            groups.setdefault(key, []).append(r)
    grid = list(itertools.product(['en', 'ja'], ['ready', 'checked'], SLICES))
    if set(groups) != set(grid):
        raise ValueError('Unexpected panels')
    for rows in groups.values():
        if [(r['a'], r['b']) for r in rows] != list(itertools.combinations(NAMES, 2)):
            raise ValueError('Unexpected name pairs')
    result = dict(source=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                  names=NAMES, slices=SLICES)
    for n in (8, 9):
        panels = result[str(n)] = {}
        for syslang, line, subset in grid:
            rows = [r for r in groups[syslang, line, subset] if r['b'] in NAMES[:n]]
            for k in ('word', 'literal'):
                ds = [float(r[k]) for r in rows]
                if k not in panels:
                    panels[k] = pack(ds)[0]
                if panels[k]['d'] != ds:
                    raise ValueError('Semantic distances must stay fixed')
            key = '-'.join([syslang, line, subset])
            panel = panels[key] = {k: int(rows[0][k]) for k in ['n', 'contexts']}
            for k in AXES:
                ds = [float(r[k]) for r in rows]
                if k == 'stop':
                    panel[k], base = pack(ds, None if key == 'en-ready-full' else reference)
                    if key == 'en-ready-full':
                        reference = base
                else:
                    panel[k] = pack(ds, base)[0]
    return result


def compare(actual, expected):
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(compare(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(map(compare, actual, expected))
    if isinstance(expected, float):
        return abs(actual - expected) < 0.000002
    return actual == expected


def main():
    if sys.argv[1:] not in (['--write'], ['--check']):
        raise SystemExit('Specify --write or --check')
    template = (HERE / 'template.html').read_text()
    result = build()
    output = HERE / 'index.html'
    if sys.argv[1:] == ['--write']:
        output.write_text(template.replace('%%DATA%%', json.dumps(result, separators=(',', ':'))))
    else:
        prefix, suffix = template.split('%%DATA%%')
        text = output.read_text()
        if not (text.startswith(prefix) and text.endswith(suffix)
                and compare(json.loads(text[len(prefix):-len(suffix)]), result)):
            raise SystemExit('Map or template drift')
    print('524 metric MDS fits, 52 panels, two vocabularies, source', result['source'])


if __name__ == '__main__':
    main()
