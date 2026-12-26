"""Exploratory paired agreement at the interrupted and retake dates."""
import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import retake as b
from retake import a,s,x


def address(r):
    return r["scene"],r["lang"],r["layout"],r["temp"],int(r["seed"]),r["policy"]


def matched(previous, fresh):
    """Match earlier replies to the exact, alternate-seed and reversed-Field retakes."""
    early=s.SEEDS[:2]
    choices={address(r):r['item'] for r in fresh if r["variant"]=="single" and int(r["seed"]) in early}
    for r in previous:
        y=r["item"]
        if not y or r["variant"]!="single" or int(r["seed"]) not in early:
            continue
        c,l,m,t,n,p=key=address(r)
        counterpart=early[1] if n==early[0] else early[0]
        full=choices[key]
        diff_seed=choices[c,l,m,t,counterpart,p]
        fields=p.split("+")
        ispair=len(fields)==2
        diff_order=choices[c,l,m,t,n,"+".join(reversed(fields))] if ispair else None
        yield key,y,full,diff_seed,diff_order


def tally(cases,compare):
    # For sequence rows the seed comparator is also required, and vice versa.
    ok=[row for row in cases if all(row[1:4]) and row[4]!=""]
    records=Counter()
    for _,y,exact,other,reverse in ok:
        alt=other if compare=="seed" else reverse
        if alt is None:
            raise ValueError("Field reversal requires two Fields")
        records["both" if y==exact==alt else "exact_only" if y==exact else
                "alternative_only" if y==alt else "neither"]+=1
        records["retakes_agree"]+=exact==alt
    exact=records["both"]+records["exact_only"]
    alt=records["both"]+records["alternative_only"]
    n=len(ok)
    return dict(observed_before=len(cases),n=n,exact=exact,alternative=alt,
                exact_pct=100*exact/n if n else "",alternative_pct=100*alt/n if n else "",
                gap_pp=100*(exact-alt)/n if n else "",
                **{k:records[k] for k in ("both","exact_only","alternative_only","neither","retakes_agree")})


def report(matches):
    groups=defaultdict(list)
    for row in matches:
        c,l,m,t,n,p=row[0]
        for lang,(axis,value) in product((l,"all"),[("all","all"),("scene",c),("layout",m),("temp",t),("seed",n)]):
            groups[lang,axis,value].append(row)
    for (lang,axis,value),rows in sorted(groups.items()):
        pairs=[r for r in rows if r[4] is not None]
        for scope,sub,compare in (("all",rows,"seed"),("pairs",pairs,"seed"),("pairs",pairs,"order")):
            yield dict(lang=lang,axis=axis,value=value,policies=scope,comparison=compare,**tally(sub,compare))


def full_rows():
    previous=b.historical()
    _,new=b.load()
    return list(matched(previous.values(),new.values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("write","check"))
    args=parser.parse_args()
    x.configure()
    data=list(report(full_rows()))
    a.write_tables(dict(repeatability=data),args.mode)
    for r in data:
        if r["axis"]=="all":
            print(r["lang"],r["policies"],r["comparison"],r["n"],r["exact"],r["alternative"],round(r["gap_pp"],3))
