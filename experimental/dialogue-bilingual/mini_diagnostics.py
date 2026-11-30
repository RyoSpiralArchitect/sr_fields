"""Describe the mini baseline across Field masks and through the fixed semantic reading."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE/'results'
LANGUAGES = ('en','ja')
FAMILIES = ('talk','help')


def question_effect(cells):
    counts = Counter((int(talk['question']),int(help_['question'])) for talk,help_ in cells)
    n = sum(counts.values())
    removed, added = counts[1,0], counts[0,1]
    return dict(pairs=n,removed=removed,added=added,retained=counts[1,1],neither=counts[0,0],
                delta_pp=100*(added-removed)/n)


def sign_counts(values):
    return dict(decrease=sum(v<0 for v in values),increase=sum(v>0 for v in values),
                tied=sum(v==0 for v in values))


def diagnostics():
    slots = RESULTS/'slots.csv'
    with slots.open(newline='') as f:
        rows = list(csv.DictReader(f))
    protocol = json.loads((HERE/'protocol.json').read_text())
    prior_effects = {}
    with (RESULTS/'effects.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            if r['group']=='all' and r['measure']=='question':
                prior_effects[r['user_lang'],r['field_lang']] = (int(r['n']),float(r['delta_pp']))
    assert len(rows)==24576 and all(r['status']=='completed' for r in rows)
    blocks = defaultdict(dict)
    for r in rows:
        slots_in_block = blocks[r['block']]
        key = (r['user_lang'],r['field_lang'],r['family'])
        assert key not in slots_in_block
        slots_in_block[key] = r
    assert len(blocks)==3072 and all(len(b)==8 for b in blocks.values())

    summaries = {}
    for u,f in product(LANGUAGES,repeat=2):
        cells = [tuple(b[u,f,q] for q in FAMILIES) for b in blocks.values()]
        overall = question_effect(cells)
        assert (overall['pairs'],overall['delta_pp'])==prior_effects[u,f]
        mask = {f'{m:03x}':question_effect([c for c in cells if int(c[0]['mask'])==m]) for m in protocol['masks']}
        by_scene = {s:question_effect([c for c in cells if c[0]['scene']==s]) for s in protocol['scenes']}
        omitted = {s:question_effect([c for c in cells if c[0]['scene']!=s]) for s in protocol['scenes']}
        seeds = {seed:question_effect([c for c in cells if int(c[0]['seed'])==seed]) for seed in protocol['seeds']}
        assert {x['pairs'] for x in mask.values()}=={96}
        assert {x['pairs'] for x in by_scene.values()}=={384}
        assert {x['pairs'] for x in omitted.values()}=={2688}
        assert {x['pairs'] for x in seeds.values()}=={1024}
        summaries[u,f] = dict(dialogue=u,field=f,overall=overall,by_mask=mask,by_scene=by_scene,
                              omitted_scene=omitted,by_seed=seeds,
                              mask_directions=sign_counts([x['delta_pp'] for x in mask.values()]))

    changes = []
    for u in LANGUAGES:
        en = summaries[u,'en']['by_mask']
        ja = summaries[u,'ja']['by_mask']
        # The count difference preserves exact ties when computing the direction.
        by_mask = {m:100*((ja[m]['added']-ja[m]['removed'])-(e['added']-e['removed']))/e['pairs']
                   for m,e in en.items()}
        changes.append(dict(dialogue=u,by_mask_pp=by_mask,mask_directions=sign_counts(list(by_mask.values()))))

    fixed_reading = [r for r in rows if r['in_reading']=='1']
    assert len(fixed_reading)==256
    reading = []
    for u,q in product(LANGUAGES,('0','1')):
        selected = [r for r in fixed_reading if (r['user_lang'],r['question'])==(u,q)]
        info = Counter(r['information'] for r in selected)
        actions = Counter(r['action'] for r in selected)
        reading.append(dict(dialogue=u,question=int(q),replies=len(selected),information_yes=info['1'],
                            information_unclear=info[''],action_yes=actions['1'],action_unclear=actions[''],
                            action_yes_without_information=sum(r['action']=='1' and r['information']=='0' for r in selected)))
    return dict(model=protocol['model'],slots_sha256=hashlib.sha256(slots.read_bytes()).hexdigest(),
                slots=len(rows),conditions=list(summaries.values()),field_language_changes=changes,reading=reading)


def plot(data):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9.8,4.4),layout='constrained')
    for i, condition in enumerate(data['conditions']):
        mask = sorted(r['delta_pp'] for r in condition['by_mask'].values())
        omitted = [r['delta_pp'] for r in condition['omitted_scene'].values()]
        offsets = [((j*13)%9-4)*.027 for j in range(len(mask))]
        ax.scatter(mask,[i+o for o in offsets],s=22,c='#007d83',alpha=.65,lw=0,
                   label='32 Field masks' if i==0 else None)
        ax.plot([min(omitted),max(omitted)],[i+.22,i+.22],c='#873aa0',lw=3,solid_capstyle='round',
                label='Range when omitting any one scene' if i==0 else None)
        ax.scatter(condition['overall']['delta_pp'],i,s=65,c='#26263d',marker='D',edgecolor='white',
                   label='All scenes and masks' if i==0 else None,zorder=4)
    ax.axvline(0,c='#74747b',linestyle='--',lw=1)
    ax.set_ylim(3.55,-.52)
    ax.set_yticks(range(4),[f'{u.upper()} / {f.upper()}' for u,f in product(LANGUAGES,repeat=2)])
    ax.set_ylabel('Dialogue / Field instructions')
    ax.set_xlabel('Question-mark rate: “help with” minus “talk about” (percentage points)')
    ax.set_title('GPT-4.1 mini across Field masks',loc='left',fontsize=15,weight='semibold',pad=11)
    ax.grid(axis='x',alpha=.18)
    ax.legend(loc='lower left',bbox_to_anchor=(0,1.11),ncol=3,frameon=False,fontsize=9,handlelength=1.5)
    ax.spines[['top','right','left']].set_visible(False)
    ax.tick_params(axis='y',length=0)
    out = HERE.parents[1]/'build'/HERE.name
    out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/'mini-mask-robustness.png',dpi=165)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    data = diagnostics()
    (RESULTS/'mini-diagnostics.json').write_text(json.dumps(data,indent=2)+'\n')
    if args.plot:
        plot(data)
    print(f"Verified {data['slots']:,} slots and the original four overall contrasts.")


if __name__=='__main__':
    main()
