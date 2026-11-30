"""Draw the per-scene punctuation contrast from the portable effects table."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
names = {
    'apology':'Apologize to a friend',
    'bus-map':'Read a bus map',
    'hallway':'Clear the hallway',
    'story':'Revise a story opening',
    'vegetables':'Use vegetables soon',
    'workshop':'Choose a workshop',
    'deadline':'Meet a deadline',
    'guitar':'Practice guitar',
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--direct',action='store_true',help='Draw the separate one-seed check')
direct = parser.parse_args().direct
results = HERE/'results'
table = results/'direct-check/scene-effects.csv' if direct else results/'scene-effects.csv'
with table.open(newline='') as handle:
    effects = {r['scene']:float(r['delta_pp']) for r in csv.DictReader(handle)
               if r.get('wording','all')=='all' and r.get('metric','question')=='question' and r['delta_pp']}
protocol = json.loads((HERE/'protocol.json').read_text())
new, refs = protocol['new_scenes'], protocol['reference_scenes']
scenes = new + refs
fig, ax = plt.subplots(figsize=(8.5,5.4), layout='constrained')
ax.axvline(0,color='#778986',lw=1)
ax.axhline(len(new)-0.5,color='#d0dad7',lw=1)
missing = '—'
for y, scene in enumerate(scenes):
    color = '#17665f' if scene in new else '#885b35'
    delta = effects.get(scene)
    if delta is None:
        ax.annotate(missing,(0,y),xytext=(7,0),textcoords='offset points',va='center',color=color)
        continue
    ax.hlines(y,0,delta,color=color,alpha=.55,lw=2.2)
    ax.scatter(delta,y,color=color,s=44,zorder=3)
    ax.annotate(f'{delta:+.1f}' if delta else '0.0',(delta,y),xytext=(7 if delta>=0 else -7,0),
                textcoords='offset points',ha='left' if delta>=0 else 'right',va='center',color=color)
ax.set_yticks(range(len(scenes)),[names[s] for s in scenes])
ax.set_ylim(len(scenes)-.4,-.6)
values = [0,*effects.values()]
ax.set_xlim(min(values)-8,max(values)+8)
ax.spines[['top','right','left']].set_visible(False)
ax.tick_params(axis='y',length=0)
ax.set_xlabel('Change in replies with a question mark (percentage points)')
title = '“What would you like help with?” minus “What would you like to talk about?”'
if direct:
    title += '\nOne-seed check · 24 matched pairs per scene'
ax.set_title(title, loc='left',fontsize=11.5,pad=14)
ax.legend(handles=[
    Line2D([],[],linestyle='none',marker='o',color='#17665f',label='New scene'),
    Line2D([],[],linestyle='none',marker='o',color='#885b35',label='Concurrent reference'),
],loc='upper center',bbox_to_anchor=(.5,-.15),ncol=2,frameon=False)
out = HERE.parents[1]/'build'/HERE.name
out.mkdir(parents=True,exist_ok=True)
name = 'question-marks-direct-check.png' if direct else 'question-marks-by-scene.png'
fig.savefig(out/name,dpi=170)
plt.close(fig)
