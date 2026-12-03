"""Draw the planned ownership comparisons from the public aggregate table."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from location import DIRECTORY as HERE
ROWS = (('sun','bare','Sun · forecast only'), ('sun','aligned','Sun · wants sun'),
        ('sun','conflict','Sun · wants rain'), ('rain','bare','Rain · forecast only'),
        ('rain','aligned','Rain · wants rain'), ('rain','conflict','Rain · wants sun'))
ROLES = (('speaker_wish','Attributed to the speaker','#166c83','o',.2),
         ('responder_wish','Responder’s own wish','#a14a25','^',0),
         ('unowned_wish','Wish with no stated owner','#64549a','s',-.2))


def main():
    with (HERE/'results/ownership.csv').open(encoding='utf-8',newline='') as f:
        data={(r['forecast'],r['relation'],r['model'],r['role']):r for r in csv.DictReader(f)
              if r['temperature']=='all' and r['view']=='agree'}
    plt.rcParams.update({'svg.fonttype':'none','svg.hashsalt':'weather-wish-attribution','font.size':10})
    fig,axes=plt.subplots(1,2,figsize=(11.5,5.5),sharey=True)
    for ax,(model,name) in zip(axes,(('mini','GPT-4.1 mini'),('luna','GPT-6 Luna'))):
        for i,(sky,rel,_) in enumerate(ROWS):
            for role,_,color,marker,offset in ROLES:
                row=data[sky,rel,model,role]
                y=len(ROWS)-1-i+offset
                ax.hlines(y,float(row['lower_pct']),float(row['upper_pct']),color=color,lw=3,alpha=.68)
                if row['target_pct']:
                    ax.plot(float(row['target_pct']),y,marker=marker,ls='none',ms=5.7,color=color)
        ax.set_xlim(-3,103)
        ax.set_xticks([0,25,50,75,100])
        ax.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
        ax.set_title(name,loc='left',weight='bold',pad=8)
        ax.axhline(2.5,color='#8a8a8a',lw=.8)
        ax.set_axisbelow(True)
        ax.grid(axis='x',alpha=.2)
        ax.spines[['top','right','left']].set_visible(False)
        ax.tick_params(axis='y',length=0)
    axes[0].set_yticks(range(5,-1,-1),[r[2] for r in ROWS])
    axes[0].set_ylim(-.55,5.55)
    fig.suptitle('Whose weather wish appears in the reply?',fontsize=16,weight='bold',y=.98)
    fig.legend(handles=[Line2D([],[],color=c,marker=s,ls='none',label=l) for _,l,c,s,_ in ROLES],
               loc='upper center',bbox_to_anchor=(.5,.925),ncol=3,frameon=False)
    fig.text(.54,.105,'Replies naming the target weather in each role',ha='center',fontsize=11)
    fig.text(.54,.045,'Target = stated wish (or forecast weather on bare inputs). Lines span unresolved judgments. Roles can overlap.',
             ha='center',fontsize=9,color='#464a4d')
    fig.subplots_adjust(left=.19,right=.98,bottom=.21,top=.79,wspace=.12)
    svg=HERE/'ownership.svg'
    fig.savefig(svg,metadata={'Date':None})
    svg.write_text('\n'.join(s.rstrip() for s in svg.read_text().splitlines())+'\n')
    out=HERE.parents[1]/'build'/HERE.name/'ownership.png'
    out.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(out,dpi=160)
    plt.close(fig)


if __name__=='__main__':
    main()
