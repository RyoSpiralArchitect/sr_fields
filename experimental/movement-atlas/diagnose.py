"""Count nearest-neighbor matches using original distances, including ties."""
from pathlib import Path
import csv
import json
import math
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build


def shared(a, b):
    # A tie is a uniform random choice inside the tie, independent in the two lists.
    return sum(len(set(x) & set(y)) / len(x) / len(y) for x, y in zip(a, b, strict=True))


def rows(data):
    for n in (8, 9):
        panels = data[str(n)]
        names = data['names'][:n]
        for key, group in panels.items():
            if key in ['word', 'literal']:
                continue
            system, line, subset = key.split('-')
            for axis in build.AXES:
                p = group[axis]
                nn = p['near']
                xy = p['xy']
                shown = []
                for i, x in enumerate(xy):
                    d = [math.dist(x, y) if i != j else math.inf for j, y in enumerate(xy)]
                    shown.append([j for j, v in enumerate(d) if v == min(d)])
                metal = p['d'][6]
                yield [n, system, line, subset, axis, p['stress'],
                       *[round(shared(nn, other), 4) for other in
                         (panels['word']['near'], panels['literal']['near'], shown)],
                       '/'.join(names[i] for i in nn[0]), metal, round(math.dist(xy[0], xy[7]), 6),
                       1 + sum(d < metal for d in p['d'][:n-1])]


def main():
    here = Path(__file__).parent
    a, b = (here / 'template.html').read_text().split('%%DATA%%')
    data = json.loads((here / 'index.html').read_text()[len(a):-len(b)])
    import io
    out = io.StringIO()
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow('words system line subset axis stress word_hits id_hits plot_hits heart_nearest metal_gap metal_plotted metal_rank'.split())
    writer.writerows(rows(data))
    path = here / 'neighbors.csv'
    if sys.argv[1:] == ['--write']:
        path.write_text(out.getvalue())
    elif sys.argv[1:] != ['--check'] or path.read_text() != out.getvalue():
        raise SystemExit('Specify --write to regenerate or --check to verify neighbors.csv')
    print('520 behavioral diagnostics')


if __name__ == '__main__':
    main()
