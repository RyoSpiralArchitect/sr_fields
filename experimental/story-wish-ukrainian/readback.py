"""Post-review analyses on the three published digits-only ledgers. No network."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import permutations, product
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import wish_grid as g
import wish_structure as models
from wish_tables import save

WAVES={
    "exchange":("../story-intent-exchange/results/exchange",16,0,
                "46cd5a1d61794970716256a39d3414e09a82ad70c9c8a82853c71baae7aaa4cc"),
    "wish":("../story-wish-format/results/wish",48,8,
            "8abb61d4c5ba89d3edd2e00bedce79fa009cc4ea43897b6a3e249ac8f0b901b2"),
    "three":("results/three",108,12,
             "1c636fce30db2d7a431d459f9c9d2e0c415f8b08da7324cac6d6066b8e5a0fd2"),
}
ARMS={"none":"base","GroundField":"ground","BodyField":"body",
      "GroundField+BodyField":"gb","BodyField+GroundField":"bg"}


def load(wave):
    path,m,f,digest=WAVES[wave]
    src=HERE/path/"observations.csv"
    if sha256(src.read_bytes()).hexdigest()!=digest:
        raise ValueError("Check published data before recalculating")
    panels={"main":defaultdict(dict)}
    if f:
        panels["fresh"]=defaultdict(dict)
    with src.open(newline="") as stream:
        for r in csv.DictReader(stream):
            item=r.get("object",r.get("item_cued"))
            menu=r["menu"]
            if sorted(menu)!=list("ABQ") or item not in ("A","B"):
                raise ValueError("Invalid menu or object")
            k=g.Slot(int(r["seed"]),float(r["temp"]),item,menu,ARMS[r["policy"]])
            data=panels[r.get("panel","main")][k]
            a=(r.get("host",r.get("lang")),r["cue"],r.get("form",r.get("frame")),r.get("style","inline"))
            if a in data:
                raise ValueError("Duplicate response")
            num=r["text"].strip()
            if r["status"]=="completed":
                if num not in ("1","2","3") or num!=r["position"] or r["item"]!=menu[int(num)-1]:
                    raise ValueError("Choice mismatch")
                data[a]=int(menu[int(num)-1]==item)
            else:
                if num or r["item"] or r["position"]:
                    raise ValueError("Failed choice has a response")
                data[a]=None
    for p,d in panels.items():
        if len(d)!=1440 or any(len(u)!=(m if p=="main" else f) for u in d.values()):
            raise ValueError("Unexpected panel size")
    return panels


def complete(data):
    return {k:u for k,u in data.items() if None not in u.values()}


def ordering(k):
    return "".join("Q" if x=="Q" else "N" if x==k.item else "U" for x in k.menu)


def order_results(wave,data):
    by_key=defaultdict(dict)
    for k,u in complete(data).items():
        by_key[k.seed,k.temp,k.item,k.policy][ordering(k)]=u
    blocks={k:d for k,d in by_key.items() if len(d)==6}
    langs=g.LANG if wave=="three" else ("en","ja")
    f="end_want" if wave=="exchange" else "original"
    for h,c in permutations(langs,2):
        for seed in ("all",*sorted({k.seed for k in data})):
            subset=[d for k,d in blocks.items() if seed=="all" or k[0]==seed]
            counts=Counter()
            for group in subset:
                for order,d in group.items():
                    counts[order]+=d[h,c,f,"inline"]-d[h,h,f,"inline"]
            n=len(subset)
            if not n:
                raise ValueError("Empty order stratum")
            first=sum(counts[k] for k in ("QNU","NQU","NUQ"))
            second=sum(counts[k] for k in ("QUN","UQN","UNQ"))
            paired={}
            for side in ("NU","UN"):
                hist=Counter((d[h,h,f,"inline"],d[h,c,f,"inline"]) for group in subset
                             for order,d in group.items() if order.replace("Q","")==side)
                paired[side+"_before"]=hist[1,0]+hist[1,1]
                paired[side+"_after"]=hist[0,1]+hist[1,1]
                paired[side+"_gain"]=hist[0,1]
                paired[side+"_loss"]=hist[1,0]
            yield dict(wave=wave,host=h,cue=c,seed=seed,blocks=n,each_side=3*n,
                       **paired,
                       **{k:counts[k] for k in ("QNU","NQU","NUQ","QUN","UQN","UNQ")},
                       N_first=100*first/(3*n),U_first=100*second/(3*n),
                       difference=100*(second-first)/(3*n))


def signs(wave,panel,data):
    matched=complete(data)
    blocks=Counter(k[:4] for k in matched)
    langs=g.LANG if wave=="three" else ("en","ja")
    hosts=langs if panel=="main" else ("en",)
    forms=g.FORMS if panel=="main" else ("original",)
    for support in ("within_policy","all_five"):
        for arm in ARMS.values():
            group=[u for k,u in matched.items() if k.policy==arm and
                   (support=="within_policy" or blocks[k[:4]]==5)]
            for h,c,f,s in product(hosts,langs,forms,g.STYLES):
                if h==c:
                    continue
                a=sum(u[h,h,f,s] for u in group)
                b=sum(u[h,c,f,s] for u in group)
                yield dict(wave=wave,panel=panel,support=support,policy=arm,host=h,cue=c,
                           form=f,style=s,body=int(arm in ("body","gb","bg")),
                           quote=int(s in ("quote","separate")),n=len(group),
                           before=a,after=b,points=100*(b-a)/len(group))


def prediction(data):
    # The grouping is computed solely from each prompt. Omit the same seed across groups.
    full={k:{cond:"N" if hit else "other" for cond,hit in u.items()} for k,u in complete(data).items()}
    assignments={
        "pooled":lambda k:0,
        "Q_position":lambda k:k.menu.index("Q"),
        "literal_menu":lambda k:k.menu,
        "relative_order":ordering,
        "menu_and_mention":lambda k:(k.menu,k.item),
    }
    for split,assign in assignments.items():
        groups=defaultdict(dict)
        for k,r in full.items():
            groups[assign(k)][k]=r
        folds=[]
        for group in groups.values():
            if {k.seed for k in group}!=set(g.study.SEEDS):
                raise ValueError("Missing label within a group")
            folds.extend(models.fold_rows(group))
        for row in models.pool(folds):
            if split=="pooled" and row["seed"]=="all":
                with (g.OUT/"prediction.csv").open(newline="") as src:
                    check=next(r for r in csv.DictReader(src) if r["seed"]=="all" and r["model"]==row["model"])
                if int(check["n"])!=row["n"] or abs(float(check["brier"])-row["brier"])>1e-8:
                    raise ValueError("Pooled scores differ from the original prediction")
            yield dict(split=split,groups=len(groups),**row)


def summarize():
    order,policy,forecast=[],[],[]
    for name in WAVES:
        panels=load(name)
        order.extend(order_results(name,panels["main"]))
        if name!="exchange":
            for panel,d in panels.items():
                policy.extend(signs(name,panel,d))
        if name=="three":
            forecast.extend(prediction(panels["main"]))
    return {"review_order":order,"review_policy":policy,"review_prediction":forecast}


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","check"))
    args=cli.parse_args()
    for name,rows in summarize().items():
        save(name,rows,args.mode)
        print(name,len(rows))
