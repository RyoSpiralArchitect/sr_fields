"""Exploratory seed-label resampling for the competing switch estimates."""
from collections import defaultdict
import csv
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze as a

REPS = 5000
SEED = 134049
TERMS = ("M","Q","M_minus_Q","LM","HLMQ","MxQ","L","H")


def resample(blocks, order):
    # Preserve pairing across all language backgrounds, policies and temperatures.
    totals = defaultdict(lambda: [0]+[0 for _ in TERMS])
    for (o,p,t,s),b in blocks.items():
        if o != order or not all(b.values()):
            continue
        group = totals[s]
        group[0] += 1
        for idx,term in enumerate(TERMS,1):
            group[idx] += a.reversal({key:int(v=="S") for key,v in b.items()},a.CONTRASTS[term])
    if len(totals) != 48:
        raise ValueError("Need all seed labels")
    rows = [totals[s] for s in sorted(totals)]
    names = (*TERMS,"abs_M_minus_abs_Q","LM_minus_Q")
    def means(sample):
        n,*sums = map(sum,zip(*sample))
        values = [100*v/n for v in sums]
        return (*values,abs(values[0])-abs(values[1]),values[3]-values[1])
    rng = random.Random(SEED)
    ref = means(rows)
    draws = [means(rng.choices(rows,k=len(rows))) for _ in range(REPS)]
    for name,target,samples in zip(names,ref,zip(*draws)):
        samples = sorted(samples)
        yield dict(order=order,term=name,n=sum(r[0] for r in rows),labels=len(rows),
                   R=round(target,6),p025=round(samples[124],6),p975=round(samples[4874],6))


def main():
    blocks = {}
    with (a.OUT/"blocks.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            blocks[r["order"],r["policy"],r["temp"],int(r["seed"])] = {
                k:r["_".join(k)] for k in a.FIELDS}
    a.save("resampling",[row for o in a.ORDERS for row in resample(blocks,o)])


if __name__ == "__main__":
    main()
