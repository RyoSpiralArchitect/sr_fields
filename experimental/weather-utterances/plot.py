"""Plot forecast-check vocabulary and within-input sampling diversity."""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
MODELS = (('mini','GPT-4.1 mini','#176f8a'),('luna','GPT-6 Luna','#ad5029'))
CASES = [(f'{sky}-{stance}',f'{display} · {label}')
         for sky,display in (('rain','Rain'),('sun','Sun'))
         for stance,label in (('stated','stated'),('possible','possible'),('inferred','inferred'),
                              ('wish','welcome'),('aversion','unwelcome'))]
CASES += [('no-interest','No interest'),('missed-check','Forgot to check')]


def main():
    with (HERE/'results/levels.csv').open(newline='') as file:
        rates = {(r['case'],r['model']):r for r in csv.DictReader(file) if r['temperature']=='0.8'}
    with (HERE/'results/repeated.csv').open(newline='') as file:
        repeats = list(csv.DictReader(file))
    fig,(left,right) = plt.subplots(1,2,figsize=(11.5,6.2),layout='constrained')
    for model,name,color in MODELS:
        values = [rates[c,model] for c,_ in CASES]
        percentages = [int(v['check_word_count'])/int(v['valid']) if int(v['valid']) else math.nan for v in values]
        offset = -.17 if model=='mini' else .17
        left.barh([i+offset for i in range(len(CASES))],percentages,height=.31,color=color,label=name)

        temperatures = sorted({float(r['temperature']) for r in repeats})
        means = []
        for temp in temperatures:
            group = [r for r in repeats if r['model']==model and float(r['temperature'])==temp]
            total = sum(int(r['eligible_masks']) for r in group)
            distinct = sum(i*int(r[f'distinct_{i}']) for r in group for i in range(1,13))
            means.append(distinct/total if total else math.nan)
        right.plot(temperatures,means,marker='o',linewidth=2.2,color=color,label=name)
    left.set_yticks(range(len(CASES)),[label for _,label in CASES])
    left.invert_yaxis()
    for boundary in (4.5,9.5):
        left.axhline(boundary,color='#83858a',linewidth=.8,alpha=.5)
    left.set_xlim(0,1)
    left.xaxis.set_major_formatter(PercentFormatter(1))
    left.set_title('Words about checking at temperature 0.8',loc='left',fontsize=11,weight='bold')
    left.set_xlabel('Replies with a word such as “check” or “look up”')
    left.grid(axis='x',alpha=.18)
    right.set_title('Exact reply diversity across temperatures',loc='left',fontsize=11,weight='bold')
    right.set_ylabel('Mean distinct replies per 12 requested seeds')
    right.set_xlabel('Temperature')
    right.set_xticks([0,.4,.8,1.2])
    right.set_ylim(0,12.5)
    right.set_yticks([0,3,6,9,12])
    right.grid(axis='y',alpha=.18)
    right.legend(loc='lower right',frameon=False)
    for ax in (left,right):
        ax.set_axisbelow(True)
        ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Twelve utterances about tomorrow’s weather',fontsize=15,weight='bold')
    out = HERE.parents[1]/'build'/HERE.name/'weather-sweep.png'
    out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=165)
    plt.close(fig)


if __name__=='__main__':
    main()
