"""Exploratory paired checks on top of the registered estimands."""
from pathlib import Path
import csv
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a

REPS = 4000
RANDOM = 136013


def resample(data,o,l,keys,policies):
    # Entire seed labels travel together. Reuse each draw for every policy.
    rng = random.Random(RANDOM)
    rows = []
    for seed in a.SEEDS:
        group = [k for k in keys if k[0]==seed]
        ts = a.contrasts(data,o,l,group,policies)
        rows.append((len(group),*(x for t in ts for x in t)))
    values = {k:[] for k in ("add","presence","difference","add_JJ","presence_JJ")}
    signs = [0]*4
    for _ in range(REPS):
        n,*v = map(sum,zip(*rng.choices(rows,k=len(rows))))
        if not n:
            continue
        ts = [v[j:j+4] for j in (0,4,8,12)]
        for j,t in enumerate(ts):
            signs[j] += all(x*w>0 for x,w in zip(t,a.TARGET))
        m,s,r,h = map(a.K,ts)
        for name,x in zip(values,(s-m,h-r,(s-m)-(h-r),ts[1][0]-ts[0][0],ts[3][0]-ts[2][0])):
            values[name].append(100*x/n)
    used = len(values["add"])
    if used != REPS:
        raise ValueError("Missing resamples")
    result = dict(zip(("baseline_signs","single_signs","removed_signs","all_signs"),signs))
    for name,v in values.items():
        v.sort()
        result[name+"_lo"] = round(v[99],6)
        result[name+"_hi"] = round(v[3899],6)
    return result


def order_gap(data,lang,field):
    """Exploratory BB minus BA, matching both orders inside each draw."""
    policies = a.arms(field)
    keys = a.selection(data,["BA","BB"],[lang],policies)
    clusters = []
    for seed in a.SEEDS:
        group = [k for k in keys if k[0]==seed]
        row = [len(group)]
        for order in ("BA","BB"):
            common,single,other,full = map(a.K,a.contrasts(data,order,lang,group,policies))
            row.extend((single-common,other-full))
        clusters.append(row)
    def estimate(rows):
        n,ba_add,ba_drop,bb_add,bb_drop = map(sum,zip(*rows))
        if not n:
            raise ValueError("No shared settings")
        return (n,a.pp(ba_add,n),a.pp(ba_drop,n),a.pp(bb_add,n),a.pp(bb_drop,n),
                a.pp(bb_add-ba_add,n),a.pp(bb_drop-ba_drop,n))
    result = dict(system=lang,field=field)
    result.update(zip(("n","BA_add","BA_remove","BB_add","BB_remove","gap_add","gap_remove"),
                      estimate(clusters)))
    rng = random.Random(RANDOM)
    draws = [estimate(rng.choices(clusters,k=len(clusters))) for _ in range(REPS)]
    for label,j in (("add",-2),("remove",-1)):
        col = sorted(r[j] for r in draws)
        result[label+"_lo"],result[label+"_hi"] = col[99],col[3899]
        result[label+"_first"] = estimate(clusters[:6])[j]
        result[label+"_last"] = estimate(clusters[6:])[j]
    return result


def order_counts(data):
    rows = []
    for lang,field in a.product(a.f.LANG,a.f.NAMES):
        policies = a.arms(field)
        keys = a.selection(data,["BA","BB"],[lang],policies)
        for temp in ("all",*a.TEMPS):
            group = [k for k in keys if temp=="all" or k[1]==temp]
            for o,p in a.product(("BA","BB"),policies):
                counts = a.count(data,o,lang,group,p)
                rows.append(dict(system=lang,field=field,temp=temp,order=o,policy=p,n=len(group),
                                 **{"_".join(k):x for k,x in zip(a.SLOTS,counts)},
                                 **a.properties(a.shifts(counts),len(group))))
    return rows


def run(data):
    a.save("order-stops",order_counts(data))
    a.save("order-gap",[order_gap(data,l,f) for l,f in a.product(a.f.LANG,a.f.NAMES)])
    draws,looser,cellwise = [],[],[]
    for o,l in a.product(a.ORDERS,a.f.LANG):
        for policy in a.f.POLICIES:
            for j,x in enumerate(a.CELLS):
                begin = 4*j
                total,missing_lo,missing_hi,usable = 0,0,0,[]
                for s,t in a.SETTINGS:
                    b = data[o,l,s,t,policy][begin:begin+4]
                    vals = [int(v=="S") for v in b]
                    turn = vals[2]-vals[3]-vals[0]+vals[1]
                    total += turn
                    if all(b):
                        usable.append(turn)
                    for value,weight in zip(b,(-1,1,1,-1)):
                        if not value:
                            missing_lo += min(weight,0)
                            missing_hi += max(weight,0)
                cellwise.append(dict(order=o,system=l,policy=policy,cell=x,n=len(usable),
                                     T=a.pp(sum(usable),len(usable)),minimum=a.pp(total+missing_lo,48),
                                     maximum=a.pp(total+missing_hi,48)))
        for field in a.f.NAMES:
            policies = a.arms(field)
            keys = a.selection(data,[o],[l],policies)
            draws.append(dict(order=o,system=l,field=field,n=len(keys),reps=REPS,
                              **resample(data,o,l,keys,policies)))
            for name,pair in [("add",policies[:2]),("presence",policies[2:])]:
                ok = a.selection(data,[o],[l],pair)
                t0,t1 = a.contrasts(data,o,l,ok,pair)
                looser.append(dict(order=o,system=l,field=field,contrast=name,n=len(ok),
                                   delta=a.pp(a.K(t1)-a.K(t0),len(ok))))
    a.save("resampling",draws)
    a.save("two-policies",looser)
    a.save("cell-bounds",cellwise)


if __name__=="__main__":
    with (a.OUT/"blocks.csv").open(newline="") as stream:
        blocks = {(r["order"],r["system"],int(r["seed"]),r["temp"],r["policy"]):
                  tuple(r["_".join(slot)] for slot in a.SLOTS) for r in csv.DictReader(stream)}
    run(blocks)
