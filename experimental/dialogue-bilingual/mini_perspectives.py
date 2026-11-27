"""Read the saved mini replies by wording, speech act, punctuation and requested seed."""
import argparse
from collections import Counter, defaultdict
from itertools import product
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from compare import BASE, design
from mini_diagnostics import question_effect

LANGUAGES = ('en','ja')
FAMILIES = ('talk','help')
ENDINGS = re.compile(r'(いかがでしょうか|どうでしょうか|てみませんか|てみましょうか)([。？?！!.])\Z')


def compare_two_versions(pairs, axis):
    held_fixed = 'opening' if axis=='wording' else 'wording'
    matched = defaultdict(dict)
    for talk,help_ in pairs:
        key = tuple(talk[k] for k in ('scene','mask','seed',held_fixed))
        level = talk[axis]
        assert level not in matched[key]
        matched[key][level] = (talk,help_)
    assert all(set(g)=={0,1} for g in matched.values())
    first, second = [question_effect([g[level] for g in matched.values()]) for level in (0,1)]
    changes = {}
    for family, field in zip(FAMILIES,('removed','added')):
        changes[f'{family}_change_pp'] = 100*(second['retained']+second[field]-first['retained']-first[field])/len(matched)
    return dict(level_0=first,level_1=second,**changes,
                contrast_change_pp=changes['help_change_pp']-changes['talk_change_pp'])


def seed_views(pairs, expected_seeds):
    same_input = defaultdict(dict)
    for talk,help_ in pairs:
        key = tuple(talk[k] for k in ('scene','opening','wording','mask'))
        assert talk['seed'] not in same_input[key]
        same_input[key][talk['seed']] = (talk,help_)
    assert len(same_input)==1024 and all(g.keys()==set(expected_seeds) for g in same_input.values())
    repeats = list(same_input.values())
    patterns = Counter()
    for g in repeats:
        delta = tuple(sorted(h['question']-t['question'] for t,h in g.values()))
        patterns[delta] += 1
    metrics = {}
    for i,family in enumerate(FAMILIES):
        question, distinct = Counter(), Counter()
        punctuation_only = 0
        for g in repeats:
            rows = [pair[i] for pair in g.values()]
            question[sum(r['question'] for r in rows)] += 1
            texts = {r['reply'].strip() for r in rows}
            distinct[len(texts)] += 1
            periods = {t[:-1] for t in texts if t.endswith('。')}
            questions = {t[:-1] for t in texts if t.endswith(('？','?'))}
            punctuation_only += bool(periods & questions)
        metrics[family] = dict(question_draws={i:question[i] for i in range(4)},
                               variable_question=question[1]+question[2],
                               distinct_texts={i:distinct[i] for i in range(1,4)},
                               period_question_only=punctuation_only)
    return dict(configurations=len(repeats),**metrics,
                contrast_patterns=[dict(help_minus_talk=list(k),configurations=v) for k,v in sorted(patterns.items())],
                contrast_reversed=sum(v for k,v in patterns.items() if -1 in k and 1 in k))


def speech_acts(sample):
    assert len(sample)==64
    output = {}
    for i,family in enumerate(FAMILIES):
        rows = [pair[i] for pair in sample]
        question = [r for r in rows if r['question']]
        output[family] = dict(replies=len(rows),question=len(question),
                              information=sum(r['information']==1 for r in rows),
                              information_unclear=sum(r['information'] is None for r in rows),
                              question_information=sum(r['information']==1 for r in question),
                              question_action_without_information=sum(r['information']==0 and r['action']==1 for r in question),
                              question_other_without_information=sum(r['information']==0 and r['action']==0 for r in question),
                              question_unclear=sum(r['information'] is None or (r['information']==0 and r['action'] is None)
                                                   for r in question))
        a = output[family]
        assert a['question']==sum(a[k] for k in ('question_information','question_action_without_information',
                                                    'question_other_without_information','question_unclear'))
    return output


def perspectives(rows, groups, protocol):
    assert all(r['status']=='completed' for r in rows)
    conditions, samples = [], defaultdict(list)
    for u,f in product(LANGUAGES,repeat=2):
        pairs = [(block[u,f,'talk'],block[u,f,'help']) for block in groups]
        assert len(pairs)==3072
        samples[u].extend(pair for pair in pairs if pair[0]['in_reading'])
        by_scene = {s:compare_two_versions([c for c in pairs if c[0]['scene']==s],'wording') for s in protocol['scenes']}
        conditions.append(dict(dialogue=u,field=f,wording=compare_two_versions(pairs,'wording'),
                               opening=compare_two_versions(pairs,'opening'),wording_by_scene=by_scene,
                               seeds=seed_views(pairs,protocol['seeds'])))
    japanese = [r for r in rows if r['user_lang']=='ja']
    endings = defaultdict(Counter)
    for r in japanese:
        match = ENDINGS.search(r['reply'].strip())
        if match:
            form,punctuation = match.groups()
            endings[form][punctuation] += 1
    return dict(conditions=conditions,
                speech_acts={u:speech_acts(samples[u]) for u in LANGUAGES},
                japanese_literal_endings=dict(replies=len(japanese),counts=dict(endings)))


def analyze():
    rows,groups,_,protocol = BASE['reconcile']()
    reading = BASE['labels'](rows)
    return dict(model=protocol['model'],slots=len(rows),
                baseline_coverage_sha256=design.sha((HERE/'results/coverage.json').read_bytes()),
                reading=reading,**perspectives(rows,groups,protocol))


def plot(report):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(1,2,figsize=(11.2,4.7),sharey=True,layout='constrained')
    colors = ('#336191','#a55818')
    for y,c in enumerate(report['conditions']):
        wording = [c['wording'][f'level_{i}']['delta_pp'] for i in (0,1)]
        variable = [100*c['seeds'][family]['variable_question']/c['seeds']['configurations'] for family in FAMILIES]
        for ax,ends in zip(axes,(wording,variable)):
            ax.plot(ends,[y,y],color='#bac8cc',lw=2,zorder=1)
            for value,color in zip(ends,colors):
                ax.scatter(value,y,c=color,s=53,zorder=2,edgecolors='white',linewidths=.6)
    axes[0].set_yticks(range(4),[f"{c['dialogue'].upper()} / {c['field'].upper()}" for c in report['conditions']])
    axes[0].set_ylim(3.45,-.45)
    axes[0].axvline(0,color='#777',linestyle='--',lw=.8)
    axes[0].set_ylabel('Dialogue / Field instructions')
    axes[0].set_xlabel('Question-mark rate, help minus talk (points)')
    axes[1].set_xlabel('Prompts where question presence varied (%)')
    axes[1].set_xlim(0,55)
    markers = [Line2D([],[],marker='o',linestyle='none',color=c) for c in colors]
    for ax,title,labels in zip(axes,('Change B’s wording','Repeat each exact prompt with three seeds'),
                               (('Right now','Which part first'),('Talk','Help'))):
        ax.set_title(title,loc='left',fontsize=12,weight='semibold',pad=11)
        ax.legend(markers,labels,frameon=False,loc='lower left',bbox_to_anchor=(0,1.14),ncol=2,
                  handlelength=1,fontsize=9)
        ax.tick_params(axis='y',length=0)
        ax.spines[['top','right','left']].set_visible(False)
        ax.grid(axis='x',alpha=.18)
    fig.suptitle('GPT-4.1 mini question marks across wordings and seeds',fontsize=16,weight='semibold')
    out = HERE.parents[1]/'build'/HERE.name
    out.mkdir(parents=True,exist_ok=True)
    fig.savefig(out/'mini-wording-and-seeds.png',dpi=165)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plot',action='store_true')
    args = parser.parse_args()
    report = analyze()
    (HERE/'results/mini-perspectives.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,sort_keys=True)+'\n')
    if args.plot:
        plot(report)
    print(f"Analyzed {report['slots']:,} archived replies and the original fixed reading.")


if __name__=='__main__':
    main()
