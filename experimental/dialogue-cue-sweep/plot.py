"""Plot the matched scope and time-cue effects for both models across temperature."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def main():
    with (HERE/'results/matched-effects.csv').open(newline='') as f:
        rows = [r for r in csv.DictReader(f) if r['view']=='overall' and r['field_lang']=='all'
                and r['measure'] in ('scope','cue')]
    colors = {'mini':'#176f8a','luna':'#ac5026'}
    fig, axes = plt.subplots(2,2,figsize=(10.5,6.5),sharex=True,sharey=True,layout='constrained')
    for i,(metric,title) in enumerate((('scope','Scope (“which part” − “what”)'),('cue','Time cue (“first” − “right now”)'))):
        for j,(lang,name) in enumerate((('en','English dialogue'),('ja','Japanese dialogue'))):
            ax = axes[i,j]
            group = sorted((r for r in rows if r['measure']==metric and r['user_lang']==lang),key=lambda r:float(r['temp']))
            for model,label in (('mini','GPT-4.1 mini'),('luna','GPT-6 Luna')):
                x = [float(r['temp']) for r in group]
                y = [float(r[model+'_pp']) if r[model+'_pp'] else float('nan') for r in group]
                ax.plot(x,y,'o-',lw=2.2,ms=5.5,color=colors[model],label=label)
            ax.axhline(0,color='#70757d',ls='--',lw=.8)
            ax.grid(axis='y',alpha=.19)
            ax.spines[['right','top']].set_visible(False)
            ax.set_title(name if i==0 else '',loc='left',fontsize=12,weight='semibold')
            ax.set_xticks([0,.4,.8,1.2])
            if j==0:
                ax.set_ylabel(title+'\nPercentage points',fontsize=10)
            if i==1:
                ax.set_xlabel('Temperature')
    axes[0,1].legend(frameon=False,loc='best',fontsize=9)
    fig.suptitle('How B’s wording shifts the help-minus-talk difference',fontsize=16,weight='semibold')
    out = HERE.parents[1]/'build'/HERE.name
    out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/'wording-by-temperature.png',dpi=175)
    plt.close(fig)


if __name__=='__main__':
    main()
