"""Independent recount from public digits. No collector, scorer or analysis imports."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import random
from statistics import mean
import unicodedata

HERE=Path(__file__).resolve().parent
RESULTS=HERE/"results"
LANG=("en","ja","uk")
PANELS=("main","fresh")
F=("original","like","appear")
S=("inline","quote","line","separate")
G,B="GroundField","BodyField"
ARMS=("none",G,B,G+"+"+B,B+"+"+G)
ORDERS={"".join(q) for q in permutations("ABQ")}
SEEDS=tuple(range(145001,145013))
DIRECTIONS=tuple(permutations(LANG,2))


def need(ok,*context):
    if not ok:
        raise ValueError(context)


def equal(row,**expected):
    for k,v in expected.items():
        if isinstance(v,float):
            need(abs(float(row[k])-v)<2e-8,k,v,row[k])
        else:
            need(row[k]==("" if v is None else str(v)),k,v,row[k])


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open(newline="") as src:
        return list(csv.DictReader(src))


def table(name,overall=True):
    return [r for r in read(RESULTS/"analysis"/(name+".csv"))
            if not overall or r.get("axis","all")=="all"]


def scale(n,d):
    return n/d*100 if d else None


def columns(p):
    return set(product(LANG if p=="main" else ("en",),LANG,F if p=="main" else F[:1],S))


def decode(r):
    p,h,c,f,s=(r[k] for k in ("panel","host","cue","form","style"))
    n,t=int(r["seed"]),float(r["temp"])
    obj,m,arm=r["object"],r["menu"],r["policy"]
    need(m in ORDERS and obj in ("A","B") and arm in ARMS,m,obj,arm)
    need(p in PANELS and n in SEEDS and t in (0.4,1.0),p,n,t)
    layout=m.replace("A","R").replace("B","S")
    equal(r,id=f"tri-{n}-{t:g}-{layout}-{obj}-{p}-{h}-{c}-{f}-{s}-{arm}",layout=layout)
    status=r["status"]
    if status=="completed":
        num=r["text"].strip()
        need(num in ("1","2","3"),"position",num)
        choice=m[int(num)-1]
        equal(r,position=num,item=choice)
        y="N" if choice==obj else "Q" if choice=="Q" else "U"
    else:
        need(status and not any(r[k] for k in ("text","position","item")),"failed")
        y=""
    return p,(n,t,obj,m,arm),(h,c,f,s),y


def ledger():
    lock=HERE/"design-lock.json"
    design=json.loads(lock.read_bytes())
    for name,value in design["inputs"].items():
        need(digest(HERE.parents[1]/name)==value,name)
    inventory=design["inventory"]
    folder=RESULTS/"three"
    seal=json.loads((folder/"coverage.json").read_bytes())
    need(seal["wave"]=="three" and not seal["upstream"] and not seal["blocked_free_parents"],"wave")
    need(seal["design_sha256"]==digest(lock),"design")
    need(seal["observations_sha256"]==digest(folder/"observations.csv"),"ledger digest")
    need(all(seal[k]==inventory[k] for k in ("inventory_sha256","map_sha256")),"mapping")
    rows=read(folder/"observations.csv")
    need(len(rows)==len({r["id"] for r in rows})==seal["attempted"]==inventory["requests"]==172800,"size")
    need([r["id"] for r in rows[:36]]==inventory["first_check"],"format checks")
    need(Counter(r["status"] for r in rows)==seal["request_status"],"statuses")
    need(Counter(r["panel"] for r in rows)=={"main":155520,"fresh":17280},"panel sizes")
    usage,rates=seal["token_usage"],design["rates"]
    fresh=usage["input"]-usage["cached"]-usage["cache_write"]
    price=(fresh*rates["input"]+usage["output"]*rates["output"]+
           sum(usage[k]*rates[k] for k in ("cached","cache_write")))/1e6
    need(min(usage.values())>=0 and fresh>=0 and abs(seal["estimated_usd"]-price)<1e-7,"meter")
    need(0<=seal["unmetered_cap_usd"] and price+seal["unmetered_cap_usd"]<=
         inventory["maximum_rate_card_usd"]+1e-6<=design["budget_usd"]+1e-6,"budget")
    panels={p:defaultdict(dict) for p in PANELS}
    fails={}
    for r in rows:
        p,k,a,y=decode(r)
        need(a not in panels[p][k],"duplicate")
        panels[p][k][a]=y
        if r["status"]=="invalid_output":
            fails[r["id"]]=p,k,a
    for p,d in panels.items():
        labels=columns(p)
        need(len(d)==1440 and all(set(data)==labels for data in d.values()),p,"cross")
    print("172,800 unique requests, strict roles, missing rows, frozen inputs and aggregate meter verified.")
    return panels,fails


def complete(grid):
    return {k:u for k,u in grid.items() if "" not in u.values()}


def movement(row,pairs):
    hist=Counter(pairs)
    n=sum(hist.values())
    before=sum(num for (x,y),num in hist.items() if x=="N")
    after=sum(num for (x,y),num in hist.items() if y=="N")
    equal(row,n=n,before=before,after=after,points=scale(after-before,n),
          **{x+y:hist[x,y] for x,y in product("NUQ",repeat=2)})
    return after-before


def check_tables(panels):
    matched={p:complete(d) for p,d in panels.items()}
    for name,grids in (("rates",matched),("raw",panels)):
        remaining={(p,*a) for p in PANELS for a in columns(p)}
        for r in table(name):
            p=r["panel"]
            cond=tuple(r[k] for k in ("host","cue","form","style"))
            remaining.remove((p,*cond))
            cnt=Counter(u[cond] for u in grids[p].values())
            n=len(grids[p])-cnt[""]
            equal(r,n=n,N=cnt["N"],U=cnt["U"],Q=cnt["Q"],missing=cnt[""],pct=scale(cnt["N"],n))
        need(not remaining,name)
    remaining={(p,h,a,b,f,s) for p in PANELS for h,a,f,s in columns(p) for b in LANG
               if h==a and h!=b or (a<b and a!=h and b!=h)}
    for r in table("transitions"):
        p,h,a,b,f,s=(r[k] for k in ("panel","host","source","target","form","style"))
        remaining.remove((p,h,a,b,f,s))
        movement(r,((u[h,a,f,s],u[h,b,f,s]) for u in matched[p].values()))
    need(not remaining,"missing transition")
    for r in table("tracking"):
        p,h,c,f,s=(r[k] for k in ("panel","host","cue","form","style"))
        d=panels[p]
        outcomes=Counter()
        for (n,t,i,m,arm),a in d.items():
            if i!="A":
                continue
            b=d[n,t,"B",m,arm]
            if any(not u[h,x,f,y] for x,y,u in product(LANG,S,(a,b))):
                continue
            outcomes[tuple(a[h,x,f,s]==b[h,x,f,s]=="N" for x in (h,c))]+=1
        total=sum(outcomes.values())
        both=outcomes[True,True]
        gain,loss=outcomes[False,True],outcomes[True,False]
        equal(r,n=total,before=loss+both,after=gain+both,both=both,neither=outcomes[False,False],
              gain=gain,loss=loss,points=scale(gain-loss,total))
    print("Raw and complete counts, transitions and same-menu switches match.")
    return matched


def question_checks(panels):
    blocks=defaultdict(lambda:defaultdict(dict))
    for p,d in panels.items():
        for (n,t,i,m,arm),u in d.items():
            if arm not in ARMS[3:]:
                continue
            for (h,c,f,s),y in u.items():
                slot=n,t,i,m.replace("Q","")
                blocks[p,h,f][slot][c,s,m.index("Q")+1,arm]=y
    for b in blocks.values():
        need(len(b)==96 and all(len(row)==72 for row in b.values()),"order size")
    good={k:complete(b) for k,b in blocks.items()}
    shifts={}
    for r in table("positions"):
        k=r["panel"],r["host"],r["form"]
        c,s,pos=r["cue"],r["style"],int(r["position"])
        pairs=[(u[c,s,pos,ARMS[3]],u[c,s,pos,ARMS[4]]) for u in good[k].values()]
        movement(r,pairs)
        shifts[k+(c,s,pos)]=[(b=="N")-(a=="N") for a,b in pairs]
    need(len(shifts)==360,"positions")
    for r in table("order"):
        k=tuple(r[c] for c in ("panel","host","form","cue","style"))
        first,middle,last=[shifts[k+(j,)] for j in (1,2,3)]
        n=len(first)
        hist=Counter(zip(first,last))
        labels=("loss","flat","gain")
        equal(r,n=n,first=scale(sum(first),n),middle=scale(sum(middle),n),last=scale(sum(last),n),
              spread=scale(sum(first)-sum(last),n),
              **{labels[i+1]+"_"+labels[j+1]:hist[i,j] for i,j in product((-1,0,1),repeat=2)})
    print("Question positions verified with the actual menu and joint first/last changes.")


def gates(data,rows):
    reports={(r["panel"],r["test"],r["host"],r["cue"]):r for r in rows}
    need(len(rows)==len(reports)==10,"decisions")
    for p in PANELS:
        d=complete(data[p])
        n=len(d)
        def delta(h,c,f,s,keys=d):
            return sum(d[k][h,c,f,s]=="N" for k in keys)-sum(d[k][h,h,f,s]=="N" for k in keys)
        def decide(test,h,c,estimate,positive,terms,passed):
            row=reports.pop((p,test,h,c))
            decision="insufficient" if n<1368 else "met" if passed else "missed"
            equal(row,n=n,planned=1440,required=1368,positive=positive,terms=terms,
                  estimate=estimate,decision=decision)
            if "valid_panel" in row:
                equal(row,valid_panel=sum(y!="" for u in data[p].values() for y in u.values()))
        if p=="main":
            vals=[delta(h,c,f,s) for (h,c),f,s in product((("en","ja"),("ja","en")),F,S)]
            decide("bilingual","en+ja","ja+en",scale(min(vals),n),sum(x>0 for x in vals),24,min(vals)>0)
        pairs=(("en","uk"),("ja","uk"),("uk","en"),("uk","ja")) if p=="main" else (("en","uk"),)
        for h,c in pairs:
            subsets=[[k for k in d if k[pos]==x] for pos,x in ((2,"A"),(2,"B"),(1,0.4),(1,1.0))]
            sub=[delta(h,c,"original","inline",group) for group in subsets]
            z=delta(h,c,"original","inline")
            decide("plain",h,c,scale(z,n),sum(x>0 for x in sub),4,min(sub)>0 and 100*z>=10*n)
            if p=="main":
                values=[[delta(h,c,f,s) for f in F] for s in S]
                smallest=min(map(sum,values))
                pos=sum(x>0 for v in values for x in v)
                decide("formats",h,c,scale(smallest,n*3),pos,12,pos==12 and 100*smallest>=30*n)
    need(not reports,"unexpected decision")


def digit_checks(panels,failures):
    gates(panels,table("criteria"))
    projected=table("digit_codes")
    need([r["id"] for r in projected]==list(failures),"digit ids")
    readings=table("digit_readings")
    for mode in ("strict","nfkc","decimal"):
        overrides={}
        for r in projected:
            if not r["codepoint"]:
                continue
            code=r["codepoint"]
            char=chr(int(code.removeprefix("U+"),16))
            need(code==f"U+{ord(char):04X}" and char.isdecimal() and not char.isascii(),"digit")
            if mode=="strict":
                continue
            x=unicodedata.normalize("NFKC",char) if mode=="nfkc" else str(unicodedata.decimal(char))
            if x in ("1","2","3"):
                p,k,a=failures[r["id"]]
                picked=k[3][int(x)-1]
                overrides[p,k,a]="N" if picked==k[2] else "Q" if picked=="Q" else "U"
        for (p,k,a),y in overrides.items():
            need(panels[p][k][a]=="","overwrite")
            panels[p][k][a]=y
        gates(panels,[r for r in readings if r["mode"]==mode])
        for p,k,a in overrides:
            panels[p][k][a]=""
    print("Ten planned decisions reproduced under all three digit readings.")


def check_missing(panels,failures):
    invalid=Counter((p,k) for p,k,_ in failures.values())
    counts=Counter()
    for p,d in panels.items():
        for k,r in d.items():
            n=sum(not y for y in r.values())
            counts[p,n,invalid[p,k],n-invalid[p,k]]+=1
    for r in table("losses"):
        p=r["panel"]
        n,a,b=(int(r[k]) for k in ("missing_each","invalid_each","other_each"))
        count=counts.pop((p,n,a,b))
        equal(r,settings=count,missing_replies=n*count,valid_replies=(len(columns(p))-n)*count)
    need(not counts,"unaccounted settings")
    rows=table("components",False)
    need(Counter(r["test"] for r in rows)=={"plain":25,"formats":64,"bilingual":24},"component count")
    ids=set()
    for r in rows:
        p,h,c,f,s=(r[k] for k in ("panel","host","cue","form","style"))
        test,axis,value=r["test"],r["axis"],r["value"]
        ids.add((p,h,c,f,s,test,axis,value))
        need(h!=c and (test=="bilingual")==("uk" not in (h,c)),"switch direction")
        limit=10 if f=="mean" or test=="plain" and axis=="all" else 0
        if test=="plain":
            need(f=="original" and s=="inline" and axis in ("all","temp","item"),"plain")
        else:
            need(p=="main" and axis==value=="all" and (f in F or f=="mean" and test=="formats"),"global")
        pairs=[(u[h,h,i,s],u[h,c,i,s]) for k,u in panels[p].items()
               if axis=="all" or axis=="item" and k[2]==value or axis=="temp" and str(k[1])==value
               for i in (F if f=="mean" else (f,))]
        n=len(pairs)
        need(n==(4320 if f=="mean" else 1440 if axis=="all" else 720),"planned")
        lower=sum((y=="N")-(x in ("","N")) for x,y in pairs)
        upper=sum((y in ("","N"))-(x=="N") for x,y in pairs)
        equal(r,planned=n,operator=">=" if limit else ">",cutoff=limit,
              observed_pairs=sum(bool(x and y) for x,y in pairs),neither=pairs.count(("","")),
              before_only=sum(bool(x) and not y for x,y in pairs),
              after_only=sum(bool(y) and not x for x,y in pairs),
              observed_before_N=sum(x=="N" for x,y in pairs),observed_after_N=sum(y=="N" for x,y in pairs),
              lower_points=scale(lower,n),upper_points=scale(upper,n))
    need(len(ids)==113,"duplicate components")
    print("Setting losses and 113 scheduled bounds verified without imputing a primary outcome.")


def check_sensitivity(panels,matched):
    # Draw independently with inverse-CDF sampling on the uniform label set.
    gen=random.Random(145100)
    draws=[[int(gen.random()*12) for _ in range(12)] for _ in range(4000)]
    rows=table("sensitivity")
    need(len(rows)==80,"sensitivity rows")
    for r in rows:
        p,h,c,f,s=(r[k] for k in ("panel","host","cue","form","style"))
        x,y=(h,h,f,s),(h,c,f,s)
        a,b=Counter(),Counter()
        for k,u in matched[p].items():
            a[k[0]]+=(u[y]=="N")-(u[x]=="N")
            b[k[0]]+=1
        ns=[b[i] for i in SEEDS]
        vals=[a[i] for i in SEEDS]
        lower=upper=pair_gain=n=0
        for u in panels[p].values():
            lower+=(u[y]=="N")-(u[x] in ("N",""))
            upper+=(u[y] in ("N",""))-(u[x]=="N")
            if u[x] and u[y]:
                n+=1
                pair_gain+=(u[y]=="N")-(u[x]=="N")
        def ratio(indices):
            return scale(sum(vals[i] for i in indices),sum(ns[i] for i in indices))
        samples=sorted(v for v in map(ratio,draws) if v is not None)
        drop=[scale(sum(vals)-v,sum(ns)-m) for v,m in zip(vals,ns)]
        equal(r,planned=1440,n=sum(ns),points=scale(sum(vals),sum(ns)),
              pair_n=n,pair_points=scale(pair_gain,n),
              missing_min=scale(lower,1440),missing_max=scale(upper,1440),
              valid_draws=len(samples),resample_low=samples[99] if len(samples)==4000 else None,
              resample_high=samples[3899] if len(samples)==4000 else None,
              omit_min=min(drop) if None not in drop else None,
              omit_max=max(drop) if None not in drop else None)
    print("Endpoint bounds, pair-only estimates, seed draws and omission checks verified.")


def check_mixing(rows):
    for r in table("reciprocal"):
        h,c,f,s=(r[k] for k in ("first","second","form","style"))
        a,b=Counter(),Counter()
        for k,u in rows.items():
            a[k]=(u[h,c,f,s]=="N")-(u[h,h,f,s]=="N")
            b[k]=(u[c,h,f,s]=="N")-(u[c,c,f,s]=="N")
        x,y=sum(a.values()),sum(b.values())
        n=len(rows)
        equal(r,n=n,first_switch=scale(x,n),second_switch=scale(y,n),mixed_minus_same=scale(x+y,2*n),
              second_minus_first=scale(x-y,2*n),
              gain_gain=sum(a[k]==b[k]==1 for k in rows),loss_loss=sum(a[k]==b[k]==-1 for k in rows))
    for r in table("matrix"):
        f,s=r["form"],r["style"]
        hist=Counter()
        for u in rows.values():
            marks=[(h,c) for h,c in product(LANG,repeat=2) if u[h,c,f,s]=="N"]
            d=sum(i==j for i,j in marks)
            hist[d,len(marks)-d]+=1
        base=sum(a*v for (a,b),v in hist.items())
        off=sum(b*v for (a,b),v in hist.items())
        equal(r,n=len(rows),same_n=base,mixed_n=off,mixed_minus_same=scale(off-2*base,len(rows)*6),
              all_mixed_only=hist[0,6],all_same_only=hist[3,0],
              **{f"same_{i}_mixed_{j}":hist[i,j] for i,j in product(range(4),range(7))})
    for r in table("format"):
        h,c=r["host"],r["cue"]
        def rate(cue,style):
            return 100*mean(u[h,cue,f,style]=="N" for u in rows.values() for f in F)
        if rows:
            expected={}
            for tag,lang in (("same",h),("switched",c)):
                i,q,l,b=(rate(lang,s) for s in S)
                expected.update({tag+"_quote":mean([q-i,b-l]),tag+"_line":mean([l-i,b-q]),
                                 tag+"_both":b-i,tag+"_interaction":(b-l)-(q-i)})
            equal(r,**expected,plain_switched_minus_both_same=rate(c,"inline")-rate(h,"separate"),
                  **{"switch_"+s:rate(c,s)-rate(h,s) for s in S})
    print("Language pairs, joint nine-cell patterns and formatting effects verified.")


def check_structure(rows):
    by_key={(r["policy"],r["form"],r["style"]):r for r in table("structure")}
    labels=("all","base","ground","body","gb","bg")
    need(len(by_key)==len(table("structure"))==len(labels)*13,"structure count")
    for policy,arm in zip(labels,(None,*ARMS),strict=True):
        group=[u for k,u in rows.items() if not arm or k[4]==arm]
        n=len(group)
        parts=defaultdict(list)
        for f,s in product(F,S):
            # One tally per cell. Each column and row occurs once on either cycle.
            p={(h,c):sum(u[h,c,f,s]=="N" for u in group) for h,c in product(LANG,repeat=2)}
            diag=sum(p[x,x] for x in LANG)
            left=p["en","ja"]+p["ja","uk"]+p["uk","en"]
            right=p["en","uk"]+p["uk","ja"]+p["ja","en"]
            diff={h+"_"+c:p[h,c]+p[c,h]-p[c,c]-p[h,h] for h,c in DIRECTIONS if h<c}
            vals={k:scale(x,2*n) for k,x in diff.items()}
            vals.update(span=scale(max(diff.values())-min(diff.values()),2*n),
                        mixed=scale(left+right-2*diag,6*n),cycle=scale(left-right,3*n))
            equal(by_key[policy,f,s],n=n,**vals)
            for k,v in vals.items():
                parts[k].append(v)
        equal(by_key[policy,"mean","mean"],n=n,**{k:mean(x) if n else None for k,x in parts.items()})
    print("All pair, spread and cycle contrasts verified by policy, wording and format.")


def projection(which):
    """Derive OLS weights from design columns, without the scorer's contrast formulas."""
    from fractions import Fraction
    x=[]
    for h,c in product(LANG,repeat=2):
        v=[1,h=="ja",h=="uk",c=="ja",c=="uk"]
        if which=="one_switch":
            v+=[h!=c]
        if which in ("pairs","nine_rates"):
            v+=[{h,c}==set(a) for a in (("en","ja"),("en","uk"),("ja","uk"))]
        if which=="nine_rates":
            v+=[(h,c)==("en","uk")]
        x.append(v)
    def dot(u,v):
        return sum(a*b for a,b in zip(u,v))
    xt=list(zip(*x))
    m=len(xt)
    aug=[list(map(Fraction,[dot(u,v) for v in xt]+list(u))) for u in xt]
    for i in range(m):
        pivot=aug[i][i]
        need(pivot,"singular design")
        aug[i]=[v/pivot for v in aug[i]]
        for k in range(m):
            if k!=i:
                aug[k]=[u-aug[k][i]*v for u,v in zip(aug[k],aug[i])]
    return [[float(dot(row,col)) for col in list(zip(*aug))[m:]] for row in x]


def check_prediction(rows):
    cells=list(product(LANG,repeat=2))
    names=("additive","one_switch","pairs","nine_rates")
    proj={m:projection(m) for m in names}
    folds=table("folds")
    need(len(folds)==12*12*4,"prediction rows")
    remaining=set(product(SEEDS,F,S,names))
    pooled=defaultdict(list)
    previous={}
    for r in folds:
        label=int(r["seed"])
        model=r["model"]
        f,s=r["form"],r["style"]
        remaining.remove((label,f,s,model))
        train=[u for k,u in rows.items() if k[0]!=label]
        test=[u for k,u in rows.items() if k[0]==label]
        equal(r,test_settings=len(test),train_settings=len(train),n=9*len(test))
        if not train or not test:
            equal(r,brier=None,sum_squared=None,improvement=None,clipped=None)
            continue
        rates=[mean(u[h,c,f,s]=="N" for u in train) for h,c in cells]
        fitted=[sum(x*y for x,y in zip(row,rates)) for row in proj[model]]
        predictions=[max(0.,min(1.,v)) for v in fitted]
        clipped=sum(v < -1e-12 or v > 1+1e-12 for v in fitted)
        total=sum(((u[h,c,f,s]=="N")-value)**2 for (h,c),value in zip(cells,predictions) for u in test)
        n=len(test)*9
        i=names.index(model)
        difference=previous[label,f,s,names[i-1]]-total/n if i else None
        equal(r,sum_squared=total,brier=total/n,clipped=clipped,improvement=difference)
        previous[label,f,s,model]=total/n
        pooled[label,model].append((total,n,clipped))
    need(not remaining,"missing fold")
    wins=Counter()
    predictions=table("prediction")
    summaries={(r["seed"],r["model"]):r for r in predictions}
    need(len(summaries)==len(predictions)==13*4,"prediction totals")
    for seed in (*SEEDS,"all"):
        keys=SEEDS if seed=="all" else (seed,)
        last=None
        for model in names:
            parts=[v for label in keys for v in pooled[label,model]]
            valid=len(parts)==12*len(keys)
            n=sum(v[1] for v in parts)
            score=sum(v[0] for v in parts)/n if valid else None
            gain=last-score if last is not None and valid else None
            if seed!="all" and gain is not None and gain>1e-12:
                wins[model]+=1
            equal(summaries[str(seed),model],n=n,brier=score,improvement=gain,
                  clipped=sum(v[2] for v in parts) if valid else None,
                  folds_improved=wins[model] if seed=="all" and gain is not None else None)
            last=score
    print("Four held-out Brier scores reproduced with independent least-squares projections.")


def check_mirror(grid):
    # Use literal menus to construct each block, independently of the relative-order code.
    groups=defaultdict(list)
    for (seed,t,i,menu,arm),u in grid.items():
        groups[seed,t,menu.index("Q")+1].append((i,menu,arm,u))
    need(len(groups)==72 and all(len(g)==20 for g in groups.values()),"mirror design")
    scopes={"all_words":F,"appear_only":("appear",)}
    matched={scope:{k:rows for k,rows in groups.items()
                    if all(u["uk",c,f,s] for _,_,_,u in rows for c,f,s in product(LANG,forms,S))}
             for scope,forms in scopes.items()}
    policy=dict(zip(("base","ground","body","gb","bg"),ARMS))
    seen=set()
    for r in table("mirror",False):
        scope,form,style,cue,item,axis,value,arm=(r[k] for k in
            ("scope","form","style","cue","item","axis","value","policy"))
        seen.add((scope,form,style,cue,item,axis,value,arm))
        selected=[group for k,group in matched[scope].items()
                  if axis=="all" or axis=="temp" and str(k[1])==value or
                  axis=="position" and str(k[2])==value]
        pairs=[(u["uk","uk",form,style],u["uk",cue,form,style])
               for group in selected for i,_,a,u in group if i==item and (arm=="all" or policy[arm]==a)]
        gains=sum(x!="N" and y=="N" for x,y in pairs)
        losses=sum(x=="N" and y!="N" for x,y in pairs)
        equal(r,blocks=len(selected),n=len(pairs),before=sum(x=="N" for x,y in pairs),
              after=sum(y=="N" for x,y in pairs),gain=gains,loss=losses,
              points=scale(gains-losses,len(pairs)))
    need(len(seen)==624,"mirrored rows")
    joint=table("mirror_joint")
    need(len(joint)==64,"mirror overlaps")
    for r in joint:
        scope,form,style,cue,item=(r[k] for k in ("scope","form","style","cue","item"))
        hist=Counter()
        for block in matched[scope].values():
            by_menu=defaultdict(dict)
            for i,menu,a,u in block:
                if i!=item:
                    continue
                x,y=u["uk","uk",form,style],u["uk",cue,form,style]
                by_menu[menu][a]="flat" if (x=="N")==(y=="N") else "loss" if x=="N" else "gain"
            for d in by_menu.values():
                hist["_".join(d[k] for k in (B,G+"+"+B,B+"+"+G))]+=1
        counts={"_".join(v):hist["_".join(v)] for v in product(("gain","flat","loss"),repeat=3)}
        equal(r,n=sum(hist.values()),any_loss=sum(v for k,v in hist.items() if "loss" in k),
              any_gain=sum(v for k,v in hist.items() if "gain" in k),**counts)
    print("Post hoc mirror counts and three-policy overlaps verified by literal menu.")


def main():
    data,failed=ledger()
    matched=check_tables(data)
    digit_checks(data,failed)
    check_missing(data,failed)
    question_checks(data)
    check_sensitivity(data,matched)
    check_mixing(matched["main"])
    check_structure(matched["main"])
    check_prediction(matched["main"])
    check_mirror(data["main"])


if __name__=="__main__":
    main()
