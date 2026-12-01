"""Render the four secondary findings from the aggregate tables."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter


HERE = Path(__file__).resolve().parent
MODELS = (('mini', 'GPT-4.1 mini', '#176c85'), ('luna', 'GPT-6 Luna', '#ac4a25'))
TEMPS = ('0.0', '0.4', '0.8', '1.2')


def lookup(table, keys):
    with (HERE / 'tables' / f'{table}.csv').open(encoding='utf-8', newline='') as file:
        return {tuple(row[k] for k in keys): row for row in csv.DictReader(file)}


def interval(ax, y, row, color):
    low, high = (float(row[k]) for k in ('lower_pp', 'upper_pp'))
    ax.hlines(y, low, high, color=color, linewidth=3)
    ax.plot([low, high], [y, y], '|', color=color, markersize=9)
    ax.plot(float(row['matched_pp']), y, 'o', color=color, markersize=6, zorder=3)


def main():
    plt.rcParams.update({'svg.fonttype': 'none', 'svg.hashsalt': 'weather-secondary',
                         'font.size': 10, 'axes.titlesize': 13, 'axes.labelsize': 10.5})
    keys = ('contrast', 'model', 'temperature', 'metric')
    surface = lookup('surface-contrasts', keys)
    reading = lookup('reader-contrasts', keys)
    phrases = lookup('wish-contrasts', ('model', 'wording', 'temperature', 'metric'))
    repeat = lookup('repetition', ('case', 'model', 'temperature'))
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 8.1), layout='constrained')
    for ax in axes.flat:
        ax.spines[['top', 'right']].set_visible(False)
        ax.set_axisbelow(True)
    ax, bx, cx, dx = axes.flat
    for a in (ax, cx):
        a.grid(axis='x', alpha=.18)
        a.axvline(0, color='#65686d', lw=1)
    for a in (bx, dx):
        a.grid(axis='y', alpha=.18)
    for j, (model, label, color) in enumerate(MODELS):
        for i, stance in enumerate(('wish', 'aversion')):
            row = surface[f'rain_minus_sun_{stance}', model, '0.8', 'question_mark']
            interval(ax, 1 - i + (.12 if j == 0 else -.12), row, color)
        cells = [phrases[model, s, 'pooled', 'aligned_wish'] for s in ('stated', 'possible', 'inferred')]
        rates = [100 * int(r['positive_arm_yes']) / int(r['matched']) for r in cells]
        bars = bx.bar([i + (j - .5) * .36 for i in range(3)], rates, width=.33, label=label, color=color)
        bx.bar_label(bars, fmt='%.1f', fontsize=9, padding=3)
        for i, sky in enumerate(('rain', 'sun')):
            row = reading[f'inferred_minus_possible_{sky}', model, 'pooled', 'agree.forecast']
            interval(cx, 1 - i + (.14 if j == 0 else -.14), row, color)
        for metric, style, point in (('same_text_pct', '-', 'o'), ('same_six_features_pct', '--', 's')):
            dx.plot(list(map(float, TEMPS)), [float(repeat['all', model, t][metric]) for t in TEMPS],
                    color=color, ls=style, marker=point, lw=2, markersize=5)
    ax.set_title('Question marks by stated preference', loc='left', weight='bold', pad=9)
    ax.set(yticks=[1, 0], yticklabels=['Welcomed', 'Unwanted'], ylim=(-.55, 1.55), xlim=(-64, 64),
           xlabel='Rain minus sun in question-mark rate (points), T = 0.8')
    bx.set_title('A wish in replies to a sunny statement', loc='left', weight='bold', pad=9)
    bx.set(xticks=range(3), xticklabels=['Stated', 'Might be sunny', 'Probably sunny'],
           ylabel='Sunny replies containing a sunny-wish phrase', ylim=(0, 55))
    bx.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    bx.legend(loc='upper left', frameon=False)
    cx.set_title('Replies judged to assert a forecast', loc='left', weight='bold', pad=9)
    cx.set(yticks=[1, 0], yticklabels=['Rain', 'Sun'], ylim=(-.55, 1.55), xlim=(-15, 82),
           xlabel='“Probably” minus “might” in forecast judgments (points)')
    dx.set_title('Repeated wording and repeated features', loc='left', weight='bold', pad=9)
    dx.set(xticks=list(map(float, TEMPS)), xlabel='Temperature', ylabel='Share of seed pairs matching',
           ylim=(-3, 83), yticks=range(0, 81, 20))
    dx.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    dx.legend(handles=[Line2D([], [], color='#41474a', marker='o', label='Exact reply'),
                       Line2D([], [], color='#41474a', ls='--', marker='s', label='Six features')],
              loc='upper right', frameon=False, fontsize=9)
    fig.suptitle('How two models answered Japanese weather statements', fontsize=17, weight='bold')
    fig.supxlabel('Left panels show matched estimates (dots) and the full range allowed by missing or unresolved outcomes (lines).',
                  fontsize=10, color='#454b50')
    fig.get_layout_engine().set(w_pad=.15, h_pad=.22, wspace=.07, hspace=.10)
    svg = HERE / 'weather-secondary.svg'
    fig.savefig(svg, metadata={'Date': None})
    lines = svg.read_text(encoding='utf-8').splitlines()
    svg.write_text('\n'.join(line.rstrip() for line in lines) + '\n', encoding='utf-8')
    output = HERE.parents[2] / 'build' / HERE.parent.name / 'weather-secondary.png'
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=150)
    plt.close(fig)


if __name__ == '__main__':
    main()
