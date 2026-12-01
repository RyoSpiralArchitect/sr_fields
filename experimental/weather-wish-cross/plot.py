"""Display the full range of each language-switch effect under unresolved readings."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cross_context import DIRECTORY as HERE


def main():
    with (HERE/'results'/'contrasts.csv').open(newline='') as f:
        data={(r['model'],r['temperature'],r['effect']):r for r in csv.DictReader(f)
              if (r['reader'],r['role'],r['wording'])==('agree','responder_wish','both')}
    temps=('0.0','0.4','0.8','1.2','all')
    effects=(('utterance','Utterance','#15666d',.14,'o'),('field','Field instructions','#a34522',-.14,'D'))
    if HERE.name == 'weather-wish-reply-language':
        effects=(effects[0],('reply_language','Requested reply','#a34522',-.14,'D'))
    plt.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'crossed-wish','font.size':10})
    fig,axes=plt.subplots(1,2,figsize=(10,4.9),sharey=True)
    for ax,(model,title) in zip(axes,(('luna','GPT-6 Luna'),('mini','GPT-4.1 mini'))):
        for i,t in enumerate(temps):
            for eff,_,color,delta,marker in effects:
                r=data[model,t,eff]
                y=4-i+delta
                ax.hlines(y,float(r['lower_pp']),float(r['upper_pp']),color=color,linewidth=4,alpha=.55)
                if r['pp']:
                    ax.plot(float(r['pp']),y,marker=marker,ls='none',ms=5,color=color)
        ax.axvline(0,color='#48484a',linewidth=1)
        ax.axhline(.5,color='#888',linewidth=.7)
        ax.set(xlim=(-104,104),xticks=[-100,-50,0,50,100],ylim=(-.5,4.5))
        ax.set_title(title,loc='left',fontsize=12,weight='bold')
        ax.set_axisbelow(True)
        ax.grid(axis='x',alpha=.15)
        ax.spines[['top','right','left']].set_visible(False)
        ax.tick_params(axis='y',length=0)
    axes[0].set_yticks([4,3,2,1,0],['T = '+t for t in temps[:-1]]+['Pooled'])
    fig.suptitle('When does the responder express its own wish for sun?',fontsize=15,weight='bold',y=.98)
    fig.legend(handles=[Line2D([],[],marker=mk,color=c,label=name) for _,name,c,_,mk in effects],
               loc='upper center',bbox_to_anchor=(.5,.92),ncol=2,frameon=False)
    fig.text(.53,.13,'Change in rate when switching Japanese to English (percentage points)',ha='center',fontsize=10)
    fig.text(.53,.045,'Dots use complete matched blocks. Bars span unresolved judgments across all planned blocks.',
             ha='center',fontsize=9)
    fig.subplots_adjust(left=.1,right=.98,top=.76,bottom=.23,wspace=.11)
    out=HERE/'switch-effects.svg'
    fig.savefig(out,metadata={'Date':None})
    out.write_text('\n'.join(s.rstrip() for s in out.read_text().splitlines())+'\n')
    preview=HERE.parents[1]/'build'/HERE.name/'switch-effects.png'
    preview.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(preview,dpi=145)
    plt.close(fig)


if __name__=='__main__':
    main()
