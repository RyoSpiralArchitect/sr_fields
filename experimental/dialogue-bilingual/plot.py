"""Visualize the B-question contrast for each scene and language combination."""
import csv
from itertools import product
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
SCENES = {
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
with (HERE/'results/effects.csv').open(newline='') as handle:
    values = {(r['scene'],r['user_lang'],r['field_lang']):float(r['delta_pp']) if r['delta_pp'] else np.nan
              for r in csv.DictReader(handle) if r['group'] in ('all','scene') and r['measure']=='question'}
scenes = ['all',*SCENES]
matrix = np.array([[values[(scene,*key)] for key in LANGUAGES] for scene in scenes])
limit = max(20, float(np.nanmax(np.abs(matrix)))) if np.isfinite(matrix).any() else 20
fig, ax = plt.subplots(figsize=(9.6,6.7),layout='constrained')
m = ax.imshow(matrix,cmap='BrBG_r',vmin=-limit,vmax=limit,aspect='auto')
for y,x in product(range(len(scenes)),range(len(LANGUAGES))):
    v = matrix[y,x]
    ax.text(x,y,(f'{v:+.1f}' if v else '0.0') if np.isfinite(v) else '—',ha='center',va='center',
            color='white' if abs(v)>.66*limit else '#192f30',fontweight='bold' if y==0 else 'normal')
ax.set_xticks(range(len(LANGUAGES)),[f'Dialogue {u.upper()}\nFields {f.upper()}' for u,f in LANGUAGES])
ax.set_yticks(range(len(scenes)),['All scenes',*SCENES.values()])
ax.tick_params(length=0)
ax.axhline(.5,color='#fff',lw=2)
fig.suptitle('How B’s question changes the reply across languages',fontsize=16)
ax.set_title('Question-mark rate: “help with” minus “talk about”',fontsize=11,pad=11)
fig.colorbar(m,ax=ax,shrink=.77,label='Percentage points')
out=HERE.parents[1]/'build'/HERE.name
out.mkdir(parents=True,exist_ok=True)
fig.savefig(out/'question-contrast-by-language.png',dpi=170)
plt.close(fig)
