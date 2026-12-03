"""Render temperature-dependent model gaps for the primary cross-language comparison."""
from pathlib import Path
import csv

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def main():
    with (HERE/'results'/'language-contrasts.csv').open(newline='',encoding='utf-8') as f:
        points={(r['role'],r['temperature']):r for r in csv.DictReader(f)
                if r['forecast']=='rain' and r['relation']=='conflict' and r['view']=='agree'}
    teams=(('ja','Japanese','#246576','o'),('en','English','#a23f26','s'))
    temps=(0.0,0.4,0.8,1.2)
    plt.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'weather-wish-language-gaps','font.size':10})
    fig,axes=plt.subplots(1,3,figsize=(13.2,5.1),sharey=True)
    for ax,(role,title) in zip(axes,(('speaker_wish','Attributed to the speaker'),
                                     ('unowned_wish','Wish without a stated owner'),
                                     ('responder_wish','Responder’s own wish'))):
        for lang,label,color,marker in teams:
            series=[points[role,str(t)] for t in temps]
            y=[float(r[f'{lang}_gap_pp']) if r[f'{lang}_gap_pp'] else float('nan') for r in series]
            lo=[float(r[f'{lang}_gap_lo_pp']) for r in series]
            hi=[float(r[f'{lang}_gap_hi_pp']) for r in series]
            ax.fill_between(temps,lo,hi,alpha=.16,color=color,linewidth=0)
            ax.plot(temps,y,label=label,marker=marker,color=color,lw=2)
        ax.axhline(0,color='#48484a',lw=.9)
        ax.set(xticks=temps,xlabel='Temperature',ylim=(-105,105),yticks=[-100,-50,0,50,100])
        ax.set_title(title,fontsize=11,loc='left',weight='bold')
        ax.set_axisbelow(True)
        ax.grid(axis='y',alpha=.15)
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Luna minus mini (percentage points)')
    axes[1].legend(frameon=False,loc='lower left')
    fig.suptitle('Rain is predicted. The speaker wants sun.',fontsize=16,weight='bold',y=.97)
    fig.text(.53,.055,'Points use complete matched blocks within each language. Bands include all unresolved judgments.',
             ha='center',fontsize=9,color='#454a4d')
    fig.subplots_adjust(top=.80,bottom=.22,left=.075,right=.985,wspace=.12)
    svg=HERE/'transfer.svg'
    fig.savefig(svg,metadata={'Date':None})
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines())+'\n')
    out=HERE.parents[1]/'build'/HERE.name/'transfer.png'
    out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=155)
    plt.close(fig)


if __name__=='__main__':
    main()
