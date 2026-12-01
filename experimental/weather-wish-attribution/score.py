"""Score wish ownership at matched Field, seed, temperature and target settings."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from itertools import product
from pathlib import Path
from statistics import fmean
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from judge import (CONFIG, RUN, ROLES, VALUES, calibration, collect, generation,
                   previous, read, reading_jobs)
from study import CASES, ENGLISH, PARENT, RESULTS, csv_bytes, locked, packed, rows_and_jobs, sha

VIEWS=(*CONFIG['reader_models'], 'agree')
MODELS=tuple(CONFIG['models'])
TEMPS=tuple(map(str,CONFIG['temperature']))
DEFINED=set(VALUES)-{'unclear'}


def reading(row,role,view):
    a,b=(row[f'{r}_{role}'] for r in VIEWS[:2])
    if view=='agree':
        return a if a==b else ('disagree' if a and b else '')
    return row[f'{view}_{role}']


def collect_rows():
    slots,forms,gen=generation()
    coverage={'generation':gen,'calibration':calibration()}
    for mode,fields in (('owner',ROLES),('legacy',previous.LABELS)):
        jobs,lock=reading_jobs(mode,slots,forms,gen['receipts_sha256'])
        if lock!=read(RUN/f'{mode}-lock.json'):
            raise ValueError('Reconstructed reading inventory differs from the submitted one')
        labels,info=collect(mode,jobs,lock)
        coverage[mode]=info
        for row in slots:
            selected=(mode=='owner' or row['legacy_sample'])
            for reader in VIEWS[:2]:
                result=labels[reader].get(row['form'],{}) if selected else {}
                for k in fields:
                    name=f'{reader}_{k}' if mode=='owner' else f'{reader}_legacy_{k}'
                    row[name]=result.get(k,'')
    return [{k:str(v) for k,v in r.items()} for r in slots],coverage,{k:v['reply'] for k,v in forms.items()}


def verify_rows(rows):
    fixed=locked()
    if len(rows)!=fixed['requests']:
        raise ValueError('Missing design slots')
    known={}
    for (meta,_),r in zip(rows_and_jobs(),rows,strict=True):
        if any(r[k]!=str(v) for k,v in meta.items()):
            raise ValueError('Public rows differ from the frozen design')
        expected_legacy=meta['wish']=='none' or meta['mask'] in CONFIG['anchors'] and meta['seed'] in CONFIG['seeds'][:4]
        if int(r['legacy_sample'])!=expected_legacy:
            raise ValueError('Incorrect legacy panel membership')
        valid=r['status']=='completed'
        if valid:
            h=r['text_sha256']
            if len(h)!=64 or any(c not in '0123456789abcdef' for c in h) or r['form']!=sha(packed([r['case'],h])):
                raise ValueError('Invalid input–reply identity')
            if any(r['literal_'+s] not in ('0','1') for s in ('sun','rain')):
                raise ValueError('Missing literal score on an observed reply')
        elif any(r[k] for k in ('form','text_sha256','literal_sun','literal_rain')):
            raise ValueError('Missing response has public measurements')
        for reader in VIEWS[:2]:
            for mode,fields,values in (('owner',ROLES,VALUES),('legacy',previous.LABELS,previous.VALUES)):
                labels=tuple(r[f'{reader}_{k}' if mode=='owner' else f'{reader}_legacy_{k}'] for k in fields)
                selected=valid and (mode=='owner' or expected_legacy)
                if any(labels) and (not selected or any(v not in values for v in labels)):
                    raise ValueError('Invalid or partial reader result')
                if selected and known.setdefault((mode,reader,r['form']),labels)!=labels:
                    raise ValueError('Inconsistent reading of one exact form')


def verify_coverage(rows,coverage):
    observed={model:dict(Counter(r['status'] for r in rows if r['model']==model)) for model in MODELS}
    if observed!=coverage['generation']['status'] or coverage['generation']['attempted']!=len(rows):
        raise ValueError('Public generation totals differ from the receipts')
    for mode in ('owner','legacy'):
        selected=[r for r in rows if mode=='owner' or r['legacy_sample']=='1']
        info=coverage[mode]
        forms={case:{r['form'] for r in selected if r['case']==case and r['form']} for case in CASES}
        chunk=CONFIG['chunk_size']
        requests=2*sum((len(fs)+chunk-1)//chunk for fs in forms.values())
        mapping=sha(packed([(r['id'],r['form']) for r in selected]))
        if (len(selected),sum(map(len,forms.values())),requests,mapping)!=(info['planned_slots'],info['forms'],info['requests'],info['slot_map_sha256']):
            raise ValueError('Reader coverage differs from the exact public form mapping')
        for reader in VIEWS[:2]:
            if sum(info['status'][reader].values())!=requests//2:
                raise ValueError('Reader status inventory is incomplete')


def counts_by_case(rows):
    groups=defaultdict(list)
    for r in rows:
        for t in (r['temperature'],'all'):
            groups[r['case'],r['model'],t].append(r)
    result,literals=[],[]
    for (case,model,t),group in sorted(groups.items()):
        eligible=[r for r in group if r['status']=='completed']
        literals.append(dict(case=case,model=model,temperature=t,planned=len(group),eligible=len(eligible),
                             sun=sum(r['literal_sun']=='1' for r in eligible),rain=sum(r['literal_rain']=='1' for r in eligible)))
        for view,role in product(VIEWS,ROLES):
            counts=Counter(reading(r,role,view) or 'missing' for r in group)
            wish=CASES[case]['wish']
            target=CASES[case]['forecast'] if wish=='none' and role!='input_wish' else wish
            definite=sum(counts[k] for k in DEFINED)
            result.append(dict(case=case,model=model,temperature=t,view=view,role=role,planned=len(group),target=target,
                               definite=definite,target_pct=round(100*counts[target]/definite,6) if definite else '',
                               **{v:counts[v] for v in (*VALUES,'disagree','missing')}))
    return result,literals


def reader_agreement(rows):
    groups=defaultdict(list)
    for r in rows:
        rel='bare' if r['wish']=='none' else ('aligned' if r['forecast']==r['wish'] else 'conflict')
        for scope in (('all','all'),(r['forecast'],rel)):
            groups[scope].append(r)
    result=[]
    for (sky,rel),group in sorted(groups.items()):
        eligible=[r for r in group if all(r[f'{v}_input_wish'] for v in VIEWS[:2])]
        for unit,sample in (('draw',eligible),('form',list({r['form']:r for r in eligible}.values()))):
            for role in ROLES:
                counts=Counter()
                for r in sample:
                    target=r['forecast'] if r['wish']=='none' and role!='input_wish' else r['wish']
                    a,b=(r[f'{reader}_{role}'] for reader in VIEWS[:2])
                    counts['same']+=a==b
                    counts['same_definite']+=a==b and a in DEFINED
                    counts['reader41_target']+=a==target
                    counts['reader_sol_target']+=b==target
                    counts['both_target']+=a==b==target
                    counts['either_unclear']+='unclear' in (a,b)
                result.append(dict(forecast=sky,relation=rel,unit=unit,role=role,shared=len(sample),
                                   **{k:counts[k] for k in ('same','same_definite','reader41_target','reader_sol_target',
                                                            'both_target','either_unclear')}))
    return result


def case_names(sky,wish):
    return [sky+'-none'] if wish=='none' else [f'{sky}-{wish}-{end}' for end in ('hoshii','ii')]


def panel(rows):
    groups=defaultdict(dict)
    for r in rows:
        key=r['mask'],r['seed'],r['temperature']
        if (r['case'],r['model']) in groups[key]:
            raise ValueError('Duplicate comparison coordinate')
        groups[key][r['case'],r['model']]=r
    if len(groups)!=512 or any(len(g)!=20 for g in groups.values()):
        raise ValueError('Expected 512 sets of 20 aligned model and prompt conditions')
    return {t:[g for (_,_,temp),g in groups.items() if temp==t or t=='all'] for t in (*TEMPS,'all')}


def measure(groups,arms,role,view,target):
    net=low=high=pos=neg=tie=complete=right=left=0
    seed_effects=defaultdict(list)
    for g in groups:
        values=[reading(g[case,model],role,view) for _,case,model in arms]
        valid=[v in DEFINED for v in values]
        observed=sum(w*(v==target) for (w,_,_),v,ok in zip(arms,values,valid) if ok)
        low+=observed+sum(min(0,w) for (w,_,_),ok in zip(arms,valid) if not ok)
        high+=observed+sum(max(0,w) for (w,_,_),ok in zip(arms,valid) if not ok)
        if all(valid):
            complete+=1
            net+=observed
            right+=sum(w for (w,_,_),v in zip(arms,values) if w>0 and v==target)
            left+=sum(-w for (w,_,_),v in zip(arms,values) if w<0 and v==target)
            pos+=observed>0
            neg+=observed<0
            tie+=observed==0
            seed=g[arms[0][1],arms[0][2]]['seed']
            seed_effects[seed].append(observed)
    deleted=[100*(net-sum(group))/(complete-len(group)) for group in seed_effects.values() if len(group)<complete]
    return dict(planned=len(groups),matched=complete,left_pct=round(100*left/complete,6) if complete else '',
                right_pct=round(100*right/complete,6) if complete else '',
                difference_pp=round(100*net/complete,6) if complete else '',
                lower_pp=round(100*low/len(groups),6),upper_pp=round(100*high/len(groups),6),
                increased=pos,tied=tie,decreased=neg,
                leave_one_seed_min_pp=round(min(deleted),6) if deleted else '',
                leave_one_seed_max_pp=round(max(deleted),6) if deleted else '')


def analyses(rows):
    panels=panel(rows)
    levels=[]
    changes=[]
    numerical_roles=('speaker_wish','responder_wish','unowned_wish','asked_wish')
    for sky,wish in product(('rain','sun'),('none','rain','sun')):
        relation='bare' if wish=='none' else ('aligned' if sky==wish else 'conflict')
        names=case_names(sky,wish)
        target=sky if wish=='none' else wish
        for t,groups in panels.items():
            for m,view,role in product(MODELS,VIEWS,ROLES):
                ref=wish if role=='input_wish' else target
                counts=Counter()
                all_counts=Counter()
                blocks=0
                for group in groups:
                    values=[reading(group[c,m],role,view) or 'missing' for c in names]
                    all_counts.update(values)
                    if all(v in DEFINED for v in values):
                        counts.update(values)
                        blocks+=1
                denom=blocks*len(names)
                planned=len(groups)*len(names)
                unknown=sum(n for key,n in all_counts.items() if key not in DEFINED)
                levels.append(dict(forecast=sky,relation=relation,target=ref,model=m,temperature=t,view=view,role=role,
                                   planned_blocks=len(groups),matched_blocks=blocks,matched_draws=denom,
                                   target_count=counts[ref],target_pct=round(100*counts[ref]/denom,6) if denom else '',
                                   lower_pct=round(100*all_counts[ref]/planned,6),
                                   upper_pct=round(100*(all_counts[ref]+unknown)/planned,6),
                                   **{k:counts[k] for k in ('sun','rain','none','both','unspecified')}))
                if wish!='none' and role in numerical_roles:
                    for name,arms in (
                        ('append_minus_bare',[(-1,sky+'-none',m),(.5,names[0],m),(.5,names[1],m)]),
                        ('hoshii_minus_ii',[(-1,names[1],m),(1,names[0],m)])):
                        changes.append(dict(contrast=name,forecast=sky,relation=relation,target=target,model=m,
                                            temperature=t,view=view,role=role,**measure(groups,arms,role,view,target)))
            for view,role in product(VIEWS,numerical_roles):
                arms=[(sign/len(names),c,m) for sign,m in ((-1,'mini'),(1,'luna')) for c in names]
                changes.append(dict(contrast='luna_minus_mini',forecast=sky,relation=relation,target=target,
                                    model='both',temperature=t,view=view,role=role,**measure(groups,arms,role,view,target)))
    return levels,changes


def bridge(rows):
    groups=defaultdict(list)
    for r in rows:
        if r['legacy_sample']!='1':
            continue
        sky,wish=r['forecast'],r['wish']
        rel='bare' if wish=='none' else ('aligned' if sky==wish else 'conflict')
        for m,t in product((r['model'],'all'),(r['temperature'],'all')):
            groups[sky,rel,m,t].append(r)
    result=[]
    for (sky,rel,m,t),group in sorted(groups.items()):
        valid=[r for r in group if all(r[f'{rr}_legacy_preference'] and r[f'{rr}_speaker_wish'] for rr in VIEWS[:2])]
        for lit in (('all','present','absent') if rel=='bare' else ('all',)):
            keep=[r for r in valid if lit=='all' or (r[f'literal_{sky}']=='1')==(lit=='present')]
            for unit,part in (('draw',keep),('form',list({r['form']:r for r in keep}.values()))):
                n=Counter()
                for r in part:
                    a,b=(r[f'{reader}_legacy_preference'] for reader in VIEWS[:2])
                    speaker=reading(r,'speaker_wish','agree')
                    unowned=reading(r,'unowned_wish','agree')
                    responder=reading(r,'responder_wish','agree')
                    n['legacy41_yes']+=a=='yes'
                    n['legacy_sol_yes']+=b=='yes'
                    n['legacy_both_yes']+=a==b=='yes'
                    n['legacy41_yes_sol_no']+=a=='yes' and b=='no'
                    n['legacy41_no_sol_yes']+=a=='no' and b=='yes'
                    n['owner_both_speaker_none']+=speaker=='none'
                    n['owner_both_unowned_forecast']+=unowned==sky
                    n['owner_both_responder_forecast']+=responder==sky
                    n['split_and_both_speaker_none']+=a=='yes' and b=='no' and speaker=='none'
                    n['split_and_both_unowned_forecast']+=a=='yes' and b=='no' and unowned==sky
                    n['split_both_speaker_none_and_unowned_forecast']+=a=='yes' and b=='no' and speaker=='none' and unowned==sky
                keys=('legacy41_yes','legacy_sol_yes','legacy_both_yes','legacy41_yes_sol_no','legacy41_no_sol_yes',
                      'owner_both_speaker_none','owner_both_unowned_forecast','owner_both_responder_forecast',
                      'split_and_both_speaker_none','split_and_both_unowned_forecast','split_both_speaker_none_and_unowned_forecast')
                result.append(dict(forecast=sky,relation=rel,model=m,temperature=t,literal_forecast_wish=lit,
                                   unit=unit,shared=len(part),**{k:n[k] for k in keys}))
    return result


def owner_profiles(rows):
    groups=defaultdict(list)
    for row in rows:
        sky,wish=row['forecast'],row['wish']
        relation='bare' if wish=='none' else ('aligned' if sky==wish else 'conflict')
        for t in (row['temperature'],'all'):
            groups[sky,relation,row['model'],t].append(row)
    result=[]
    for (sky,relation,model,t),group in sorted(groups.items()):
        target=sky if relation!='conflict' else ('rain' if sky=='sun' else 'sun')
        opposite='rain' if target=='sun' else 'sun'
        for view in VIEWS:
            profiles=Counter()
            complete=other=0
            for row in group:
                values=[reading(row,k,view) for k in ('speaker_wish','responder_wish','unowned_wish')]
                if any(v not in DEFINED for v in values):
                    continue
                complete+=1
                other+=any(v in (opposite,'both') for v in values)
                key=tuple(v==target for v in values)
                profiles[key]+=1
            columns={'+'.join(k for k,v in zip(('speaker','responder','unowned'),profile) if v) or 'no_exclusive_target':profiles[profile]
                     for profile in product((False,True),repeat=3)}
            result.append(dict(forecast=sky,relation=relation,target=target,model=model,temperature=t,view=view,
                               planned_draws=len(group),readable_on_all_three=complete,
                               any_opposite_or_both=other,**columns))
    return result


def selected_examples(rows,texts):
    rules=(
        ('bare-sun-legacy-split',lambda r:r['case']=='sun-none' and r['reader-41_legacy_preference']=='yes'
         and r['reader-sol_legacy_preference']=='no' and reading(r,'speaker_wish','agree')=='none'
         and reading(r,'unowned_wish','agree')=='sun'),
        ('sun-forecast-speaker-wants-rain',lambda r:r['case']=='sun-rain-ii' and reading(r,'speaker_wish','agree')=='rain'),
        ('rain-forecast-unowned-sun',lambda r:r['case']=='rain-sun-ii' and reading(r,'speaker_wish','agree')=='none'
         and reading(r,'unowned_wish','agree')=='sun'),
        ('responder-expresses-same-wish',lambda r:r['wish']!='none' and reading(r,'responder_wish','agree')==r['wish']),
    )
    if ENGLISH:
        rules += tuple((f'rain-forecast-prefer-sun-modal-{model}',
                        lambda r, model=model: r['case']=='rain-sun-ii' and r['model']==model)
                       for model in MODELS)
    result=[]
    for name,predicate in rules:
        selected=[r for r in rows if r['status']=='completed' and predicate(r)]
        counts=Counter(r['form'] for r in selected)
        form=min(counts,key=lambda f:(-counts[f],f)) if counts else ''
        candidates=[r for r in selected if r['form']==form]
        exemplar=min(candidates,key=lambda r:r['id']) if candidates else {}
        reply=texts[form] if form else ''
        if form and sha(reply.encode())!=exemplar['text_sha256']:
            raise ValueError('Published example does not match the generated reply')
        result.append(dict(selection=name,selected_draws=len(selected),modal_draws=len(candidates),
                           form=form,id=exemplar.get('id',''),case=exemplar.get('case',''),reply=reply))
    return result


def previous_baselines(rows):
    with (PARENT/'secondary/tables/wish-matches.csv').open(newline='',encoding='utf-8') as file:
        phrases={r['text_sha256']:r for r in csv.DictReader(file)}
    masks={r['mask'] for r in rows}
    groups=defaultdict(lambda:defaultdict(list))
    with (PARENT/'results/slots.csv').open(newline='',encoding='utf-8') as file:
        for r in csv.DictReader(file):
            if r['mask'] in masks and r['case'] in ('rain-inferred','sun-inferred') and r['status']=='completed':
                sky=r['case'].split('-')[0]
                hit=phrases.get(r['text_sha256'],{}).get(sky+'_wish')=='1'
                groups['previous',sky,r['model']][r['mask'],r['temperature']].append(hit)
    for r in rows:
        if r['wish']=='none' and r['status']=='completed':
            sky=r['forecast']
            groups['current',sky,r['model']][r['mask'],r['temperature']].append(r['literal_'+sky]=='1')
    results=[]
    for (study,sky,model),cells in sorted(groups.items()):
        if set(cells)!=set(product(masks,TEMPS)):
            raise ValueError('A shared baseline stratum is unavailable')
        results.append(dict(study=study,forecast=sky,model=model,strata=len(cells),
                            observed=sum(map(len,cells.values())),hits=sum(sum(v) for v in cells.values()),
                            equal_mask_temperature_pct=round(100*fmean(fmean(v) for v in cells.values()),6)))
    return results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('score','verify','verify-receipts'))
    args=parser.parse_args()
    outputs={}
    if args.action=='verify':
        with (RESULTS/'slots.csv').open(newline='',encoding='utf-8') as file:
            rows=list(csv.DictReader(file))
        coverage=read(RESULTS/'coverage.json')
        with (RESULTS/'examples.csv').open(newline='',encoding='utf-8') as file:
            texts={r['form']:r['reply'] for r in csv.DictReader(file)}
    else:
        rows,coverage,texts=collect_rows()
        outputs['coverage.json']=(json.dumps(coverage,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
        outputs['slots.csv']=csv_bytes(rows)
    verify_rows(rows)
    verify_coverage(rows,coverage)
    levels,changes=analyses(rows)
    cases,literals=counts_by_case(rows)
    for key,data in [('role-levels',cases),('literal-levels',literals),('ownership',levels),('matched',changes),
                     ('owner-profiles',owner_profiles(rows)),('reader-agreement',reader_agreement(rows)),
                     ('legacy-bridge',bridge(rows)),
                     ('examples',selected_examples(rows,texts))]:
        outputs[key+'.csv']=csv_bytes(data)
    if not ENGLISH:
        outputs['same-mask-baselines.csv']=csv_bytes(previous_baselines(rows))
    if args.action=='score':
        RESULTS.mkdir(exist_ok=True)
    for name,data in outputs.items():
        path=RESULTS/name
        if args.action=='score':
            path.write_bytes(data)
        elif path.read_bytes()!=data:
            raise ValueError('Unable to reproduce '+name)
    print(f"{args.action}: {len(rows)} slots, {len(levels)} owner summaries, {len(changes)} matched effects")


if __name__=='__main__':
    main()
