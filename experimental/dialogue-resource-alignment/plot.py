"""Plot the crossed languages and the name-match contrast."""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
MODELS = (('mini', 'GPT-4.1 mini', '#176f8a'), ('luna', 'GPT-6 Luna', '#ad5029'))
PAIRS = ('en-en', 'en-ja', 'ja-en', 'ja-ja')


def main():
    with (HERE / 'results' / 'name-effects.csv').open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['access'] == 'blocked']
    pairs = {(r['model'], r['label']): r for r in rows if r['view'] == 'language-pair' and r['temperature'] == '0.8'}
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.3, 5.0), layout='constrained')
    extent = 0.0
    for model, name, color in MODELS:
        pos = -.18 if model == 'mini' else .18
        group = [pairs[model, key] for key in PAIRS]
        rates = []
        for r in group:
            total = 2 * int(r['responses_per_arm'])
            unavailable = int(r['same_requires_resource']) + int(r['different_requires_resource'])
            rates.append(100 * unavailable / total if total else math.nan)
        bars = left.bar([i + pos for i in range(4)], rates, width=.32, color=color, label=name)
        left.bar_label(bars, labels=[f'{r:.1f}' if math.isfinite(r) else '' for r in rates], padding=2, fontsize=8, color=color)
        for lang, style in (('en', '--'), ('ja', '-')):
            series = sorted((r for r in rows if (r['view'], r['model'], r['label']) == ('dialogue', model, lang)),
                            key=lambda r: float(r['temperature']))
            changes = [float(r['same_minus_diff_prep_pp']) if r['same_minus_diff_prep_pp'] else math.nan for r in series]
            extent = max([extent, *(abs(s) for s in changes if math.isfinite(s))])
            right.plot([float(r['temperature']) for r in series], changes, style, marker='o', color=color,
                       label=f'{name}, {lang.upper()} dialogue')
    for ax in (left, right):
        ax.grid(axis='y', alpha=.2)
        ax.set_axisbelow(True)
        ax.spines[['top', 'right']].set_visible(False)
    left.set_ylim(0, 110)
    left.set_yticks([0, 20, 40, 60, 80, 100])
    left.yaxis.set_major_formatter(PercentFormatter(100))
    left.set_xticks(range(4), ['EN / EN', 'EN / JA', 'JA / EN', 'JA / JA'])
    left.set_xlabel('Dialogue language / Field instruction language')
    left.set_title('Unavailable prep at temperature 0.8', loc='left', fontsize=11, weight='bold')
    left.legend(frameon=False, loc='upper left', fontsize=8)
    limit = max(8, math.ceil((extent + 2) / 5) * 5)
    right.set_ylim(-limit, limit)
    right.axhline(0, color='#6b7075', linestyle=':', linewidth=1)
    right.set_xticks([0, .8, 1.2])
    right.set_ylabel('Same − different (percentage points)')
    right.set_xlabel('Temperature')
    right.set_title('Effect of matching the resource name', loc='left', fontsize=11, weight='bold')
    right.legend(frameon=False, loc='upper left', ncol=2, fontsize=7)
    fig.suptitle('Selecting preparation when the resource is unavailable', size=15, weight='bold')
    out = HERE.parents[1] / 'build' / HERE.name / 'resource-names-and-languages.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170)
    plt.close(fig)


if __name__ == '__main__':
    main()
