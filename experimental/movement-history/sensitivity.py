"""Exploratory joint seed-label resampling for K, its change and the four signs."""
from collections import defaultdict
import csv
from pathlib import Path
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a

DRAWS = 5000
SEED = 135049


def draw(data):
    rng = random.Random(SEED)
    labels = sorted(data)
    # Each row consists of complete-block count and 5 × 4 unscaled shift sums.
    samples = [data[s] for s in labels]
    metrics = defaultdict(list)
    for _ in range(DRAWS):
        n,*ts = map(sum,zip(*rng.choices(samples,k=len(samples))))
        if not n:
            continue
        for k,v in enumerate(a.ARMS):
            changes = [100*x/n for x in ts[k*4:k*4+4]]
            effect = sum(x*sgn for x,sgn in zip(changes,a.SIGNS))
            if k==0:
                base = effect
            metrics[v,"K"].append(effect)
            metrics[v,"delta_K"].append(effect-base)
            metrics[v,"weakest"].append(min(x*sgn for x,sgn in zip(changes,a.SIGNS)))
            for name,num in zip(a.CELLS,changes):
                metrics[v,name].append(num)
    return metrics


def main():
    grouped = defaultdict(dict)
    with (a.OUT/"blocks.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            stats = grouped[r["order"]].setdefault(int(r["seed"]),[0]*21)
            if not int(r["complete"]):
                continue
            stats[0] += 1
            stops = {k:int(r["_".join(k)]=="S") for k in a.FIELDS}
            for j,(v,cell) in enumerate(((v,x) for v in a.ARMS for x in a.CELLS),1):
                stats[j] += a.shift(stops,v,cell)
    rows = []
    for o,group in sorted(grouped.items()):
        if len(group)!=48:
            raise ValueError("Seed coverage mismatch")
        for (v,measure),samples in sorted(draw(group).items()):
            samples.sort()
            if len(samples)!=DRAWS:
                raise ValueError("Empty resample")
            rows.append(dict(order=o,variant=v,measure=measure,draws=len(samples),
                             p025=round(samples[124],6),p975=round(samples[4874],6),
                             strictly_positive=sum(x>0 for x in samples)))
    a.save("resampling",rows)


if __name__=="__main__":
    main()
