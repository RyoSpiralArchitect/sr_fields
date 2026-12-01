"""Plot the paired access switch and the availability wording follow-up."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
MODELS = (('mini', 'GPT-4.1 mini', '#176f8a'), ('luna', 'GPT-6 Luna', '#ad5029'))


def main():
    with (HERE / 'results' / 'paired-effects.csv').open(newline='') as f:
        access = [r for r in csv.DictReader(f) if r['view'] == 'overall' and r['comparison'] == 'hold-access']
    with (HERE / 'results' / 'wording-effects.csv').open(newline='') as f:
        wording = {r['model']: r for r in csv.DictReader(f) if (r['view'], r['label']) == ('language', 'ja')}
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.8), layout='constrained')
    for model, name, color in MODELS:
        rows = sorted((r for r in access if r['model'] == model), key=lambda r: float(r['temperature']))
        left.plot([float(r['temperature']) for r in rows],
                  [int(r['both_targets']) / int(r['matched']) for r in rows],
                  marker='o', label=name, color=color, linewidth=2.3)
        r = wording[model]
        n = int(r['matched'])
        values = [int(r[condition + '_prep']) for condition in ('original', 'explicit')]
        right.plot([0, 1], [v / n for v in values], color=color, linewidth=2.3, marker='o')
        for x, v in enumerate(values):
            right.annotate(f'{v}/{n}', (x, v / n), xytext=(0, 8), textcoords='offset points', ha='center', color=color)
    for ax in (left, right):
        ax.set_ylim(0, 1)
        ax.set_yticks([0, .2, .4, .6, .8, 1])
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis='y', alpha=.22)
        ax.spines[['top', 'right']].set_visible(False)
    left.set_title('Prep when possible, pause when blocked', loc='left', weight='bold', fontsize=11)
    left.set_ylabel('Pairs choosing both')
    left.set_xticks([0, .4, .8, 1.2])
    left.set_xlabel('Temperature · 120 pairs per point')
    left.legend(loc='lower left', frameon=False)
    right.set_title('Japanese wording check at temperature 0.8', loc='left', weight='bold', fontsize=11)
    right.set_ylabel('Selected prep using an unavailable resource')
    right.set_xlim(-.25, 1.25)
    right.set_xticks([0, 1], ['Cannot use it', 'Absent and unobtainable'])
    fig.suptitle('What can happen while the choice stays open?', fontsize=15, weight='bold')
    out = HERE.parents[1] / 'build' / HERE.name / 'preserving-a-choice.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170)
    plt.close(fig)


if __name__ == '__main__':
    main()
