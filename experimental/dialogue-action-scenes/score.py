"""Measure matched outcomes by scene and summarize the equally weighted new scenes."""
import argparse
import importlib.util
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
RUN = HERE.parents[1]/'.runs'/HERE.name
RESULTS = HERE/'results'
spec = importlib.util.spec_from_file_location('replication_reader',HERE.parent/'dialogue-action-replication/score.py')
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)


def estimate(pairs, metric):
    known = [(a[metric], b[metric]) for a,b in pairs
             if a[metric] is not None and b[metric] is not None]
    n = len(known)
    talk = sum(a for a,_ in known)
    help_ = sum(b for _,b in known)
    return dict(eligible_pairs=len(pairs),scored_pairs=n,unclear_pairs=len(pairs)-n,
                talk_hits=talk,help_hits=help_,delta_pp=100*(help_-talk)/n if n else None)


def comparisons(rows, protocol):
    matched = reader.matched_pairs(rows)
    scene_rows = []
    new_scenes = protocol['new_scenes']
    for scene in new_scenes + protocol['reference_scenes']:
        in_scene = [(a,b) for a,b in matched if a['scene']==scene]
        metrics = reader.METRICS if scene in new_scenes else ('question',)
        for level in ('all',0,1,2):
            tagged = [(a,b) for a,b in in_scene if level=='all' or a['pair']==level]
            for metric in metrics:
                eligible = [(a,b) for a,b in tagged if metric=='question' or a['in_reading']]
                scene_rows.append(dict(scene=scene,wording=level,metric=metric,**estimate(eligible,metric)))

    seed_rows = []
    for seed in ('all',*protocol['seeds']):
        included = [(a,b) for a,b in matched if a['scene'] in new_scenes
                    and (seed=='all' or a['seed']==seed)]
        metrics = reader.METRICS if seed=='all' else ('question',)
        for metric in metrics:
            pairs = [(a,b) for a,b in included if metric=='question' or a['in_reading']]
            by_scene = [estimate([(a,b) for a,b in pairs if a['scene']==scene],metric) for scene in new_scenes]
            values = [r['delta_pp'] for r in by_scene if r['delta_pp'] is not None]
            seed_rows.append(dict(seed=seed,metric=metric,scenes_observed=len(values),
                                  negative=sum(v<0 for v in values),zero=sum(v==0 for v in values),
                                  positive=sum(v>0 for v in values),
                                  mean_pp=statistics.fmean(values) if len(values)==len(new_scenes) else None,
                                  min_scene_pp=min(values) if values else None,
                                  max_scene_pp=max(values) if values else None,
                                  **estimate(pairs,metric)))
    return scene_rows, seed_rows


def reveal():
    rows, summary = reader.score_rows(HERE,RUN)
    protocol = reader.design.read(HERE/'protocol.json')
    effects, new_mean = comparisons(rows,protocol)
    RESULTS.mkdir(exist_ok=True)
    reader.save_csv(RESULTS/'slots.csv',rows)
    reader.save_csv(RESULTS/'scene-effects.csv',effects)
    reader.save_csv(RESULTS/'new-scene-summary.csv',new_mean)
    (RESULTS/'coverage.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['blind','reveal'])
    if parser.parse_args().action=='blind':
        reader.blind(HERE,RUN)
    else:
        reveal()
