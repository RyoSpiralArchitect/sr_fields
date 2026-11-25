"""Plot the matched B-question contrasts for both models at the same scale."""
import csv
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
SCENES = {
    'all':'All scenes',
    'book-club':'Start a book club discussion',
    'calendar':'Resolve a meeting overlap',
    'clay':'Even out a clay bowl rim',
    'instructions':'Clarify a first instruction',
    'photos':'Organize old phone photos',
    'plants':'Separate crowded seedlings',
    'poster':'Make a poster title readable',
    'repair-note':'Write a flickering light report',
}
LANGUAGES = list(product(('en','ja'),repeat=2))


def main():
    with (HERE/'results/model-comparison/effects.csv').open(newline='') as handle:
        effects = {(r['scene'],r['user_lang'],r['field_lang']):r for r in csv.DictReader(handle)
                   if r['group'] in ('all','scene') and r['measure']=='question'}
    columns = ('mini_delta_pp','luna_delta_pp','shift_pp')
    by_scene = [[effects[(scene,*langs)] for langs in LANGUAGES] for scene in SCENES]
    matrices = np.array([[[float(row[col]) if row[col] else np.nan for row in group]
                          for group in by_scene] for col in columns])
    finite = np.abs(matrices[np.isfinite(matrices)])
    limit = max(20, float(finite.max())) if len(finite) else 20
    fig, axes = plt.subplots(1,3,figsize=(15.6,6.7),sharey=True,layout='constrained')
    for ax,matrix,title in zip(axes,matrices,('GPT-4.1 mini','GPT-6 Luna','Luna minus mini')):
        heatmap = ax.imshow(matrix,cmap='BrBG_r',vmin=-limit,vmax=limit,aspect='auto')
        for y,x in product(range(len(SCENES)),range(len(LANGUAGES))):
            value = matrix[y,x]
            label = (f'{value:+.1f}' if abs(value)>=.05 else '0.0') if np.isfinite(value) else '—'
            ax.text(x,y,label,ha='center',va='center',color='white' if abs(value)>.66*limit else '#192f30',
                    fontweight='bold' if y==0 else 'normal')
        ax.set_xticks(range(len(LANGUAGES)),[f'{u.upper()} / {f.upper()}' for u,f in LANGUAGES])
        ax.set_xlabel('Dialogue / Field instructions',fontsize=10,labelpad=9)
        ax.axhline(.5,color='white',lw=2)
        ax.tick_params(length=0)
        ax.set_title(title,fontsize=13,pad=10)
    axes[0].set_yticks(range(len(SCENES)),list(SCENES.values()))
    fig.suptitle('Question-mark rate: “help with” minus “talk about”',fontsize=17,weight='semibold')
    fig.colorbar(heatmap,ax=axes,shrink=.75,label='Percentage points')
    out = HERE.parents[1]/'build'/HERE.name
    out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/'paired-model-question-contrast.png',dpi=170)
    plt.close(fig)


if __name__=='__main__':
    main()
