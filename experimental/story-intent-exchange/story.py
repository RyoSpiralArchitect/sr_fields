"""Read the new story panel. Contrast matched choices, preserving missing outcomes."""
import argparse
from collections import Counter, defaultdict, namedtuple
from itertools import product
from pathlib import Path
import csv
import io
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exchange as x

OUT = x.RESULTS / "analysis"
HOSTS = tuple(product(x.s.LANG, repeat=2))
ORDERS = ("NUQ", "UNQ", "NQU", "UQN", "QNU", "QUN")
POLICIES = dict(zip(x.ARMS, ("base", "ground", "body", "gb", "bg")))
ARMS = tuple(POLICIES.values())
Slot = namedtuple("Slot", "seed temp obj arm order")
Point = namedtuple("Point", "slot before after include")
FRAMES = x.FRAMES
ROLES = "NUQ"
FACT, WANT, OPEN_WANT, END_FACT = FRAMES


def write_tables(tables, mode, target=OUT):
    if mode == "write":
        target.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        buf = io.StringIO()
        out = csv.DictWriter(buf, fieldnames=tuple(rows[0]), lineterminator="\n")
        out.writeheader()
        for row in rows:
            out.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})
        file = target / (name+".csv")
        if mode == "write":
            file.write_bytes(buf.getvalue().encode())
        elif file.read_bytes()!=buf.getvalue().encode():
            raise ValueError(f"{name} differs")


def recode(text, obj):
    """Translate literal choices or menus to named, unmentioned or question."""
    return "".join("Q" if ch=="Q" else ("N" if ch==obj else "U") for ch in text)


def grid_from(rows):
    by_language = {l:defaultdict(dict) for l in HOSTS}
    for r in rows:
        k = Slot(int(r["seed"]),float(r["temp"]),r["item_cued"],POLICIES[r["policy"]],
                 recode(r["menu"],r["item_cued"]))
        entry = by_language[r["lang"],r["cue"]][k]
        if r["frame"] in entry:
            raise ValueError("Repeated slot")
        entry[r["frame"]] = recode(r["item"], k.obj)
    expected = {Slot(*k) for k in product(x.SEEDS,x.s.TEMPS,"AB",ARMS,ORDERS)}
    for g in by_language.values():
        if set(g)!=expected or any(set(row)!=set(FRAMES) for row in g.values()):
            raise ValueError("Incomplete planned inventory")
    return by_language


def cells(g):
    for k,row in g.items():
        if all(row.values()):
            yield k,row


def subgroups(data, axes=("temp","obj","arm","order","seed")):
    yield "all","all",data
    for axis in axes:
        groups=defaultdict(list)
        for t in data:
            groups[getattr(t[0], axis)].append(t)
        for value in sorted(groups):
            yield axis,value,groups[value]


def transition(pairs):
    counts = Counter(a+b for a,b in pairs if a and b)
    return dict(n=sum(counts.values()),**{i+j:counts[i+j] for i,j in product(ROLES, repeat=2)})


def factor(complete):
    """Percentages, always on the same within-language complete quartets."""
    n = len(complete)
    if not n:
        raise ValueError("No complete quartets")
    counts = {frame:Counter(row[frame] for _,row in complete) for frame in FRAMES}
    of,ew,ow,ef = (100*counts[f]['N']/n for f in FRAMES)
    return dict(n=n, **{f+"_"+c:counts[f][c] for f in FRAMES for c in ROLES},
                direct=ew-of, wording=((ow-of)+(ew-ef))/2, location=((ef-of)+(ew-ow))/2,
                interaction=(ew-ef)-(ow-of), open_change=ow-of, end_change=ew-ef,
                fact_change=ef-of, want_change=ew-ow)


def counts(g):
    for axis,value,group in subgroups(list(g.items())):
        ok=list(cells(dict(group)))
        yield dict(axis=axis,value=value,planned=len(group),**factor(ok))


def paths(g):
    for axis,value,group in subgroups(list(cells(g)),("obj","arm","order","temp")):
        for i,j in [(FACT,WANT),(FACT,OPEN_WANT),(FACT,END_FACT),(OPEN_WANT,WANT),(END_FACT,WANT)]:
            yield dict(axis=axis,value=value,before=i,after=j,
                       **transition((r[i],r[j]) for _,r in group))


def track(g):
    """Exchange which noun is mentioned while holding the literal three lines fixed."""
    pairs=[]
    for k,r in g.items():
        if k.obj=='A':
            alt=k._replace(obj='B',order=k.order.translate(str.maketrans("NU","UN")))
            pairs.append((k,r,g[alt]))
    for axis,value,group in subgroups(pairs, ("temp","arm","seed","order")):
        if axis=="order":
            axis="literal_menu"
            value=value.translate(str.maketrans("NU","AB"))
        for f in FRAMES:
            yield dict(axis=axis,value=value,frame=f,planned=len(group),
                       **transition((r[f],s[f]) for _,r,s in group))


def switches(g):
    """Reorder literally identical suggestions, or move Q at fixed N position."""
    for before,after in [("NUQ","UNQ"),("NUQ","NQU"),("NQU","UQN"),("QNU","QUN")]:
        pairs = [(k,r,g[k._replace(order=after)]) for k,r in g.items() if k.order==before]
        for axis,value,group in subgroups(pairs, ("temp","obj","arm")):
            for f in FRAMES:
                yield dict(axis=axis,value=value,frame=f,before=before,after=after,planned=len(group),
                           **transition((r[f],s[f]) for _,r,s in group))


def policy_rates(g):
    for f in FRAMES:
        for order in ("all", *ORDERS):
            matched=[]
            for k in g:
                if k.arm!='base' or order not in ("all",k.order):
                    continue
                choices={a:g[k._replace(arm=a)][f] for a in ARMS}
                matched.append((k,choices))
            for axis,value,group in subgroups(matched,("temp","obj")):
                complete=[r for k,r in group if all(r.values())]
                n=len(complete)
                if n==0:
                    raise ValueError("No five-way matches")
                c={a:sum(r[a]=="N" for r in complete) for a in ARMS}
                rate={a:100*v/n for a,v in c.items()}
                yield dict(frame=f,order=order,axis=axis,value=value,n=n,planned=len(group),
                           **c, bg_minus_base=rate['bg']-rate['base'],
                           bg_minus_gb=rate['bg']-rate['gb'],
                           interaction=(rate['bg']+rate['gb'])/2-rate['ground']-rate['body']+rate['base'])


def crossing(grid):
    """Use matched cells across both host languages, both cue languages and all frames."""
    full=[]
    for k in grid["ja","ja"]:
        d={h+c:grid[h,c][k] for h,c in HOSTS}
        if all(all(r.values()) for r in d.values()):
            full.append((k,d))
    for axis,value,group in subgroups(full):
        for f in (*FRAMES, "direct"):
            def get(r):
                return (int(r[WANT]=='N')-int(r[FACT]=='N')) if f=="direct" else int(r[f]=='N')
            rates={h+c:100*sum(get(r[h+c]) for _,r in group)/len(group) for h,c in HOSTS}
            jj,je,ej,ee=(rates[h+c] for h,c in HOSTS)
            yield dict(axis=axis,value=value,estimand=f,n=len(group),**rates,
                       host_ja_minus_en=(jj+je-ej-ee)/2,cue_ja_minus_en=(jj+ej-je-ee)/2,
                       interaction=(jj-je)-(ej-ee))


def trials(g,test):
    for k,r in g.items():
        if test=="intent":
            yield Point(k,r[FACT],r[WANT],all(r.values()))
        elif test=="order" and k.order=="NUQ":
            a,b=g[k._replace(order="UNQ")][FACT],r[FACT]
            yield Point(k,a,b,bool(a and b))
        elif test=="field" and k.order=="NUQ" and k.arm=="base":
            a,b=r[FACT],g[k._replace(arm="bg")][FACT]
            yield Point(k,a,b,bool(a and b))


def estimated(data):
    """Only included observations enter the point estimate. Bounds retain all partial evidence."""
    matched=[p for p in data if p.include]
    x=sum(p.before=="N" for p in matched)
    y=sum(p.after=="N" for p in matched)
    n=len(matched)
    if not n:
        raise ValueError("No matched evidence")
    lo=sum(int(p.after=="N")-int(p.before in ("","N")) for p in data)
    hi=sum(int(p.after in ("","N"))-int(p.before=="N") for p in data)
    return dict(n=n,planned=len(data),before=x,after=y,points=100*(y-x)/n,
                low=100*lo/len(data),high=100*hi/len(data))


def sensitivity(data):
    seeds=sorted({p.slot.seed for p in data})
    def total(pts):
        rows=[p for p in pts if p.include]
        return sum(int(p.after=="N")-int(p.before=="N") for p in rows), len(rows)
    by_seed=[total(p for p in data if p.slot.seed==s) for s in seeds]
    def estimate(draw):
        d,n=zip(*draw)
        if not sum(n):
            raise ValueError("Empty draw")
        return 100*sum(d)/sum(n)
    rng=random.Random(143100)
    boot=sorted(estimate(rng.choices(by_seed,k=len(seeds))) for _ in range(4000))
    omit=[estimate(by_seed[:i]+by_seed[i+1:]) for i in range(len(seeds))]
    return dict(resample_low=boot[99],resample_high=boot[3899],
                omit_low=min(omit),omit_high=max(omit))


def primary(grid):
    summaries,details=[],[]
    for test in ("intent","order","field"):
        base={}
        for lang in x.s.LANG:
            data=list(trials(grid[lang,lang],test))
            strata={}
            for axis,value,group in subgroups(data,("temp","obj","seed")):
                row=estimated(group)
                details.append(dict(test=test,lang=lang,axis=axis,value=value,**row))
                strata[axis,value]=row
            overall=strata["all","all"]
            signs=all(r["points"]>0 for (k,_),r in strata.items() if k in ("temp","obj"))
            required=(44 if test=="field" else int(overall["planned"]*.95))
            base[lang]=dict(test=test,lang=lang,**overall,required=required,positive_splits=int(signs),
                            **sensitivity(data))
        for lang,r in base.items():
            support=r["n"]>=r["required"]
            positive=r["points"]>=10 and r["positive_splits"]
            if test=="order":
                other=base["en"]
                support=support and other["n"]>=other["required"]
                positive=positive and r["points"]>other["points"]
            evaluated=(lang=="ja" or test=="intent")
            gate=("pass" if positive else "fail") if support else "insufficient"
            summaries.append(dict(**r,gate=gate if evaluated else "comparison"))
    return summaries,details


def order_cells(g):
    """Counts for the reader, keeping each concrete menu and policy available."""
    groups=defaultdict(Counter)
    for k,r in g.items():
        for f,v in r.items():
            for obj,arm in product(("all",k.obj),("all",k.arm)):
                groups[f,k.order,obj,arm][v]+=1
    for (f,order,obj,arm),c in sorted(groups.items()):
        yield dict(frame=f,order=order,obj=obj,arm=arm,named=c['N'],ask=c['Q'],other=c['U'],
                   n=sum(c.values())-c[''],missing=c[''])


def tables(grid):
    tests,details=primary(grid)
    result={"primary":tests,"splits":details,"languages":list(crossing(grid))}
    for key,fn in [("factorial",counts),("transitions",paths),("tracking",track),
                   ("order_pairs",switches),("policies",policy_rates),("menus",order_cells)]:
        result[key]=[dict(host=h,cue=c,**row) for (h,c),g in grid.items() for row in fn(g)]
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=("write","check"))
    args=parser.parse_args()
    x.configure()
    rows,seal=x.verified("exchange")
    data=tables(grid_from(rows.values()))
    write_tables(data,args.mode)
    print(seal["request_status"])
    for row in data["primary"]:
        print(row["test"],row["lang"],row["n"],row["before"],row["after"],round(row["points"],3),row["gate"])
