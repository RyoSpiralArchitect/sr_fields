"""Recount choice evidence independently using just the CSVs and frozen inventories."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
from pathlib import Path
import csv
import json
import sys

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
OLD = HERE.parent / "ground-body-six"
DESIGN = json.loads((HERE/"design-lock.json").read_bytes())
BEFORE = json.loads((OLD/"design-lock.json").read_bytes())
G, B = "GroundField", "BodyField"
FOCUS = ("none", G, B, G+"+"+B, B+"+"+G)
NAMES = dict(zip(FOCUS,("base","ground","body","gb","bg")))
FRAMES = ("open_fact","end_want","open_want","end_fact")
LANG = ("ja","en")


def check(ok, *where):
    if not ok:
        raise ValueError(where)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def table(name):
    return read(RESULTS / "analysis" / (name+".csv"))


def close(x,y):
    check(abs(float(x)-y)<1e-5, x, y)


def choices(wave):
    path=RESULTS / wave
    seal=json.loads((path/"coverage.json").read_bytes())
    spec=DESIGN["panels"][wave]
    rows=read(path/"observations.csv")
    check(digest(path/"observations.csv")==seal["observations_sha256"],wave,"CSV digest")
    check(seal["design_sha256"]==digest(HERE/"design-lock.json"),wave,"design digest")
    check(all(seal[k]==spec[k] for k in ("inventory_sha256","map_sha256")),wave,"schedule")
    check(len(rows)==len({r["id"] for r in rows})==seal["attempted"]==spec["requests"],wave,"size")
    check(Counter(r["status"] for r in rows)==seal["request_status"],wave,"statuses")
    for r in rows:
        k=r['id']
        layout=r['layout']
        menu=layout if r.get("variant")=="single" else layout.replace('R','A').replace('S','B')
        check(menu==r["menu"] and layout in BEFORE["menus"],k,"menu")
        digit=r["text"].strip()
        if r["status"]=="completed":
            check(digit==r["position"] and digit in {"1","2","3"} and r["item"]==menu[int(digit)-1],k)
        else:
            check(not (r["position"] or r["item"] or digit),k,"unusable answer")
        yield r


def verify_positions(replies):
    """Reconstruct complete blocks by grouping literal answer records."""
    blocks=defaultdict(dict)
    for (host,cue,seed,temp,obj,p,menu),values in replies.items():
        if p not in FOCUS[-2:]:
            continue
        for frame,y in values.items():
            groups=blocks[frame,seed,temp,obj,menu.replace("Q","")]
            groups[host,cue,menu.index("Q")+1,p]=y
    expected=defaultdict(Counter)
    for (frame,seed,temp,obj,pair),block in blocks.items():
        check(len(block)==24,"incomplete block")
        for h,c,j in product(LANG,LANG,(1,2,3)):
            path=block[h,c,j,FOCUS[-2]]+block[h,c,j,FOCUS[-1]]
            for axis,v in (("all","all"),("seed",seed),("temp",temp),("obj",obj),("suggestions",pair)):
                tally=expected[h,c,frame,j,axis,str(v)]
                tally["planned"]+=1
                if all(block.values()):
                    tally[path]+=1
                    tally["n"]+=1
    for r in table("question_position"):
        counts=expected.pop((r["host"],r["cue"],r["frame"],int(r["position"]),r["axis"],r["value"]))
        for k in ("planned","n",*(a+b for a,b in product("NUQ",repeat=2))):
            check(counts[k]==int(r[k]),"position",k,r)
        before=sum(counts['N'+k] for k in "NUQ")
        after=sum(counts[k+'N'] for k in "NUQ")
        check((before,after)==(int(r["before"]),int(r["after"])),r)
        if counts["n"]:
            close(r["points"],100*(after-before)/counts["n"])
    check(not expected,"position rows missing")


def exchange():
    # Build paired sets directly from the selected position in each supplied menu.
    replies={}
    raw=defaultdict(Counter)
    for r in choices("exchange"):
        h,c,l,n,t,i,f,p=[r[k] for k in ("lang","cue","layout","seed","temp","item_cued","frame","policy")]
        check(r['id']==f"x-{n}-{float(t):g}-{l}-{i}-{h}-{c}-{f}-{p}",r["id"])
        order=r["menu"].replace(i,"N").replace("B" if i=="A" else "A","U")
        y=order[int(r['position'])-1] if r["position"] else ""
        key=(h,c,int(n),float(t),i,p,order)
        replies.setdefault(key,{})[f]=y
        for obj,arm in product((i,"all"),(NAMES[p],"all")):
            raw[h,c,order,f,obj,arm][y]+=1
    expected=set(product(LANG,LANG,range(143001,143013),(.4,1.),"AB",FOCUS,("NUQ","UNQ","NQU","UQN","QNU","QUN")))
    check(set(replies)==expected and all(set(r)==set(FRAMES) for r in replies.values()),"exchange grid")
    verify_positions(replies)
    tracking=table("tracking_changes")
    overview=[r for r in tracking if r["axis"]=="all"]
    check(len(overview)==8,"tracking reports")
    for r in overview:
        h=r["host"]
        counts=Counter()
        for host,c,n,t,i,p,o in replies:
            if (host,c,i)!=(h,"en","A"):
                continue
            reverse=o.replace("N","X").replace("U","N").replace("X","U")
            roles=[replies[h,lang,n,t,obj,p,menu][r["frame"]] for lang in ("en","ja")
                   for obj,menu in (("A",o),("B",reverse))]
            if all(roles):
                counts[tuple(roles[:2])==("N","N"),tuple(roles[2:])==("N","N")]+=1
        both,en,ja,neither=(counts[k] for k in ((1,1),(1,0),(0,1),(0,0)))
        check([both,en,ja,neither,both+en,both+ja,sum(counts.values())]==
              [int(r[k]) for k in ("both","en_only","ja_only","neither","en","ja","n")],r)
    for r in table("menus"):
        nums=raw.pop(tuple(r[k] for k in ("host","cue","order","frame","obj","arm")))
        check((nums["N"],nums["U"],nums["Q"],nums[""])==tuple(int(r[k]) for k in ("named","other","ask","missing")),r)
    check(not raw,"menu rows missing")
    tests=defaultdict(list)
    factors=defaultdict(list)
    for key,v in replies.items():
        h,c,n,t,i,p,o=key
        if all(v.values()):
            factors[h,c].append(v)
        if h!=c:
            continue
        if all(v.values()):
            tests[h,'intent'].append((t,i,v['open_fact'],v['end_want']))
        if o=='UNQ':
            tests[h,'order'].append((t,i,v['open_fact'],replies[h,c,n,t,i,p,'NUQ']['open_fact']))
        if o=='NUQ' and p=='none':
            tests[h,'field'].append((t,i,v['open_fact'],replies[h,c,n,t,i,FOCUS[-1],o]['open_fact']))
    criteria={}
    for r in table("primary"):
        test,l=r["test"],r["lang"]
        good=[v for v in tests[l,test] if all(v)]
        a=sum(v[2]=="N" for v in good)
        b=sum(v[3]=="N" for v in good)
        check((len(good),a,b)==tuple(int(r[k]) for k in ('n','before','after')),r)
        close(r['points'],100*(b-a)/len(good))
        positive=all(sum((v[3]=='N')-(v[2]=='N') for v in good if v[index]==z)>0
                     for index,values in enumerate(((.4,1.),"AB")) for z in values)
        minimum={'intent':1368,'order':228,'field':44}[test]
        check(minimum==int(r["required"]) and int(positive)==int(r["positive_splits"]),r)
        criteria[l,test]=(len(good)>=minimum,b-a>=.1*len(good) and positive,(b-a)/len(good),r['gate'])
    for (l,test),(support,ok,score,gate) in criteria.items():
        if test=='order':
            support=support and criteria['en',test][0]
            ok=ok and score>criteria['en',test][2]
        status=('pass' if ok else 'fail') if support else 'insufficient'
        check(gate==('comparison' if test!='intent' and l=='en' else status),l,test,gate)
    for r in table('factorial'):
        if r['axis']!='all':
            continue
        g=factors[r["host"],r["cue"]]
        check(len(g)==int(r["n"]),r)
        for f in FRAMES:
            for role in 'NUQ':
                check(sum(v[f]==role for v in g)==int(r[f+'_'+role]),r)
        of,ew,ow,ef=(100*sum(v[f]=='N' for v in g)/len(g) for f in FRAMES)
        close(r["direct"],ew-of)
        close(r["wording"],(ew+ow-of-ef)*.5)
        close(r["location"],(ew+ef-ow-of)*.5)
        close(r["interaction"],ew+of-ow-ef)
    common=[k[2:] for k in expected if k[:2]==('ja','ja') and
            all(all(replies[(h,c)+k[2:]].values()) for h,c in product(LANG,repeat=2))]
    for r in table("languages"):
        if r['axis']=='all' and r['estimand'] in FRAMES:
            check(len(common)==int(r['n']),r)
            for h,c in product(LANG,repeat=2):
                close(r[h+c],100*sum(replies[(h,c)+k][r['estimand']]=='N' for k in common)/len(common))
    for r in table("cue_changes"):
        if r["axis"]!="all":
            continue
        def read_role(pair,k):
            return replies[(pair[:2],pair[2:])+k][r["frame"]]
        counts=Counter(read_role(r["before_lang"],k)+read_role(r["after_lang"],k) for k in common)
        check(all(int(r[x+y])==counts[x+y] for x,y in product("NUQ",repeat=2)),r)
    odd=Counter()
    for (h,c,seed,temp,obj,p,order),records in replies.items():
        literal=order.replace("N",obj).replace("U","B" if obj=="A" else "A")
        for f,role in records.items():
            if role=="U":
                odd[h,c,obj,literal,f]+=1
    reported=Counter({(r['host'],r['cue'],r['object'],r['menu'],r['frame']):int(r['U']) for r in table("alternatives")})
    check(odd==reported and sum(odd.values())==19,"other-object count")
    print("Story choices, 4-language matches, menu ledger, paired switches and prospective criteria verified.")


def check_eight():
    old={r["id"]:r for panel in "abcd" for r in read(OLD/"interim"/(panel+".csv"))}
    new={r["id"][2:]:r for r in choices("focal")}
    eight=table("original_eight")
    selected={k for k,r in old.items() if r["scene"]=="story" and r["lang"]=="ja"
              and r["policy"]==FOCUS[-1] and r["status"]=="completed"
              and r["variant"] in ("cueA","cueB") and r["variant"][-1]==r["menu"][0] and r["menu"][2]=="Q"}
    check(len(selected)==len(eight)==8 and selected=={r["original_id"] for r in eight},"eight")
    for row in eight:
        k=row["original_id"]
        before=old[k]
        role=dict(zip("123","NUQ"))
        check(row["previous"]==role[before["position"]],k)
        check(all(row[f]==before[f] for f in ("seed","temp","menu")),k)
        check(row["item"]==before["variant"][-1],k)
        for policy in FOCUS:
            digit=new[k.rsplit("-",1)[0]+"-"+policy]["position"]
            check(row[NAMES[policy]]==role.get(digit,""),k,policy)
    return old


def retake():
    seen={}
    groups=defaultdict(dict)
    for wave in ("focal","partners"):
        for r in choices(wave):
            c,l,m,n,t,v,p=[r[f] for f in ("scene","lang","layout","seed","temp","variant","policy")]
            k=f"{c}-{l}-{m}-{n}-{float(t):g}-{v}-{p}"
            check(r["id"]=="r-"+k and k not in seen,k)
            check((p in FOCUS)==(wave=="focal"),k,"arm group")
            seen[k]=r['item']
            groups[c,l,m,int(n),float(t)][v,p]=r["item"]
    scenes=json.loads((OLD/"prompts.json").read_text())
    check(set(groups)==set(product(scenes,LANG,BEFORE["menus"],BEFORE["seeds"],BEFORE["temperatures"])),"six cases")
    cells=defaultdict(list)
    for (c,l,m,n,t),g in groups.items():
        check(len(g)==(160 if n<=142002 else 20),c,l,m,n,t)
        cells[c,l].append((n,g))
    for r in table("six"):
        if r["scene"]=="all" or r["lang"]=="all" or r["arm"]!="all":
            continue
        pairs=[g["cueA",p]+g["cueB",p] for _,g in cells[r['scene'],r['lang']] for p in FOCUS]
        check((sum(len(w)==2 for w in pairs),pairs.count("AB"),pairs.count("QQ"))==
              tuple(int(r[k]) for k in ("n","follow_both","ask_both")),r)
    by_test={"suggestion":{},"mention":{}}
    minimum=24
    ten_min=72
    for cell,items in cells.items():
        orientations=[0.,0.]
        for x,y in combinations(BEFORE["fields"],2):
            pairs=[(g["single",x+'+'+y],g["single",y+'+'+x]) for n,g in items if n<=142002]
            ok=[(i,j) for i,j in pairs if i and j]
            minimum=min(minimum,len(ok))
            weight=(1/45,-1/10,1)[len({G,B}&{x,y})]
            for idx in (0,1):
                orientations[idx]+=100*weight*sum(choices[idx]=="S" for choices in ok)/len(ok)
        by_test['suggestion'][cell]=orientations
        scores=[]
        for _,g in items:
            if all(g[v,p] for v,p in product(("cueA","cueB"),FOCUS)):
                def effect(policy):
                    m={"A":1,"B":-1,"Q":0}
                    return 50*(m[g["cueA",policy]]-m[g["cueB",policy]])
                scores.append([effect(p)-effect("none") for p in FOCUS[-2:]])
        by_test['mention'][cell]=[sum(v)/len(v) for v in zip(*scores)]
        ten_min=min(ten_min,len(scores))
    checks=table("tests")
    check(len(checks)==2 and {r["test"] for r in checks}==set(by_test),"missing test")
    for r in checks:
        cells2=by_test[r["test"]]
        values={k:sum(v)/2 for k,v in cells2.items()}
        mean=sum(values.values())/12
        close(r["contrast"],mean)
        signs={l:sum(v for k,v in values.items() if k[1]==l)/6 for l in LANG}
        for d,tag in enumerate(("forward","reverse")):
            signs[tag]=sum(v[d] for v in cells2.values())/12
        for key,val in signs.items():
            close(r[key],val)
        positive=sum((values[s,"ja"]+values[s,"en"])/2>1e-8 for s in scenes)
        check(positive==int(r["positive_scenes"]),"positive scenes")
        enough=minimum>=20 if r["test"]=="suggestion" else ten_min>=60
        passed=mean>=5-1e-8 and min(signs.values())>1e-8 and positive>=4
        check(r["gate"]==("insufficient" if not enough else "pass" if passed else "fail"),"retake gate")
    old=check_eight()
    history={k:v["item"] for k,v in old.items()}
    for r in table("overlap"):
        if r["scene"]=="all" and r["variant"]=="all" and r["lang"]!="all":
            keys=[k for k in seen if k.split("-")[1]==r["lang"]]
            both=[k for k in keys if history.get(k) and seen[k]]
            check(len(keys)==28800 and len(both)==int(r["common"]),r)
            check(sum(history[k]==seen[k] for k in both)==int(r["identical"]),r)
            check(sum(bool(seen[k]) for k in keys if k not in history)==int(r["new_from_untouched"]),r)
    for r in table("repeatability"):
        if r["axis"]!="all":
            continue
        old_count=n=a=b=0
        for k,entry in old.items():
            if entry['variant']!="single" or not entry['item'] or entry["lang"] not in (r["lang"],) and r["lang"]!="all":
                continue
            if int(entry["seed"])>142002:
                continue
            is_pair="+" in entry["policy"]
            if not is_pair and r["policies"]=="pairs":
                continue
            old_count+=1
            companion=k.replace("-142001-","-142002-") if entry["seed"]=="142001" else k.replace("-142002-","-142001-")
            flip=k.rsplit("-",1)[0]+"-"+"+".join(reversed(entry["policy"].split("+")))
            if seen[k] and seen[companion] and seen[flip]:
                n+=1
                a+=entry["item"]==seen[k]
                b+=entry["item"]==seen[companion if r["comparison"]=="seed" else flip]
        check((old_count,n,a,b)==tuple(int(r[c]) for c in ("observed_before","n","exact","alternative")),r)
    print("Two 28,800-slot retakes, 66-pair contrast, ten-answer comparisons and historical overlap verified.")


if __name__=="__main__":
    for name,value in DESIGN['inputs'].items():
        check(digest(HERE.parent/name)==value,name)
    exchange()
    if sys.argv[1:]!=["--story-only"]:
        retake()
