"""Exploratory balanced-table decompositions and leave-one-seed-out scoring."""
from collections import Counter, defaultdict
from itertools import product
from statistics import mean

import wish_grid as g
import wish_scores as scores

CELLS=tuple(product(g.LANG,repeat=2))
OPTIONS=tuple(product(g.FORMS,g.STYLES))
CYCLE=(("en","ja"),("ja","uk"),("uk","en"))
MODELS=("additive","one_switch","pairs","nine_rates")


def contrasts(p):
    def pair(h,c):
        return (p[h,c]+p[c,h]-p[h,h]-p[c,c])/2
    reciprocal={a+"_"+b:pair(a,b) for a,b in scores.PAIRS}
    cycle=mean(p[h,c]-p[c,h] for h,c in CYCLE)
    return dict(**reciprocal,mixed=mean(reciprocal.values()),cycle=cycle,
                span=max(reciprocal.values())-min(reciprocal.values()))


def fit(p):
    """The final orthogonal component is antisymmetric with zero row sums."""
    overall=mean(p.values())
    parts=contrasts(p)
    rows={h:mean(p[h,c] for c in g.LANG) for h in g.LANG}
    cols={c:mean(p[h,c] for h in g.LANG) for c in g.LANG}
    additive={(h,c):rows[h]+cols[c]-overall for h,c in CELLS}
    uniform={(h,c):additive[h,c]+parts["mixed"]*((h!=c)-2/3) for h,c in CELLS}
    def orientation(h,c):
        if h==c:
            return 0
        return 1 if (h,c) in CYCLE else -1
    pairs={(h,c):p[h,c]-orientation(h,c)*parts["cycle"]/2 for h,c in CELLS}
    return dict(additive=additive,one_switch=uniform,pairs=pairs,nine_rates=p)


def sums(group):
    return {cond:sum(r[cond]=="N" for r in group.values()) for cond in g.study.conditions("main")}


def parts_table(full):
    for arm in ("all",*g.ARMS.values()):
        rows={k:u for k,u in full.items() if arm=="all" or k.policy==arm}
        totals=sums(rows)
        parts=[]
        for f,s in OPTIONS:
            values={(h,c):totals[h,c,f,s]/(len(rows) or 1) for h,c in CELLS}
            parts.append(contrasts(values))
            yield dict(policy=arm,form=f,style=s,n=len(rows),
                       **{k:100*x if rows else None for k,x in parts[-1].items()})
        # The mean span is the mean within-condition span, not the span of means.
        yield dict(policy=arm,form="mean",style="mean",n=len(rows),
                   **{k:100*mean(d[k] for d in parts) if rows else None for k in parts[0]})


def fold_rows(full):
    totals=sums(full)
    for seed in g.study.SEEDS:
        test={k:r for k,r in full.items() if k.seed==seed}
        targets=sums(test)
        train_n=len(full)-len(test)
        valid=bool(test and train_n)
        for f,s in OPTIONS:
            rates={(h,c):(totals[h,c,f,s]-targets[h,c,f,s])/(train_n or 1) for h,c in CELLS}
            previous=None
            for label,pred in fit(rates).items():
                error=clipped=0
                for cell,value in pred.items():
                    p=max(0.,min(1.,value))
                    clipped+=int(abs(p-value)>1e-12)
                    n=targets[cell+(f,s)]
                    error+=n*(1-p)**2+(len(test)-n)*p**2
                n=9*len(test)
                brier=error/n if valid else None
                yield dict(seed=seed,form=f,style=s,model=label,train_settings=train_n,
                           test_settings=len(test),n=n,clipped=clipped if valid else None,
                           sum_squared=error if valid else None,brier=brier,
                           improvement=previous-brier if previous is not None else None)
                previous=brier


def pool(rows):
    sums_by_model=defaultdict(Counter)
    labels=g.study.SEEDS
    for r in rows:
        key=r["seed"],r["model"]
        if r["brier"] is not None:
            sums_by_model[key].update({k:r[k] for k in ("sum_squared","n","clipped")})
    fold_effects=Counter()
    for seed in (*labels,"all"):
        prev=None
        for model in MODELS:
            selected=[sums_by_model[label,model] for label in (labels if seed=="all" else (seed,))]
            ok=all(d["n"] for d in selected)
            n=sum(d["n"] for d in selected)
            value=sum(d["sum_squared"] for d in selected)/n if ok else None
            improvement=prev-value if prev is not None and value is not None else None
            if seed!="all" and improvement is not None and improvement>1e-12:
                fold_effects[model]+=1
            yield dict(seed=seed,model=model,n=n,brier=value,improvement=improvement,
                       clipped=sum(d["clipped"] for d in selected) if ok else None,
                       folds_improved=fold_effects[model] if seed=="all" and improvement is not None else None)
            prev=value


def tables(full):
    folds=list(fold_rows(full))
    return dict(structure=list(parts_table(full)),folds=folds,prediction=list(pool(folds)))
