"""Offline four-way choice contrasts, with a six-way format control at the anchor."""
from collections import Counter, defaultdict
import csv
from itertools import product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reasons as study

OUT = study.RESULTS / "analysis"
TASKS = ("digit", "reason")
LABELS = {k: v["text"] for k, v in study.base.ITEMS.items()}
LABELS.update({"6":"短い戻り候補", "7":"長い戻り候補"})


def write(name, rows):
    with (OUT / (name+".csv")).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def pct(n, d):
    return round(100*n/d, 5) if d else ""


def groups(rows, fields):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row[k] for k in fields)].append(row)
    return result


def verified():
    study.verify()
    study.configure()
    rows, seal = study.collect.public("choices")
    jobs, maps, _ = study.choices()
    if (seal["inventory_sha256"] != study.live.inventory(jobs)
            or seal["map_sha256"] != study.live.sha(study.live.packed(maps))
            or set(maps) != {r["id"] for r in rows}):
        raise ValueError("Choice inventory mismatch")
    for r in rows:
        if any(r[k]!=str(v) for k,v in maps[r["id"]].items()):
            raise ValueError("Scheduled factors differ")
        lines = r["text"].strip().splitlines()
        if r["status"]=="completed":
            if (r["position"] not in tuple("1234567") or lines[0].strip()!=r["position"]
                    or r["order"][int(r["position"])-1]!=r["item"]):
                raise ValueError("Digit and canonical action disagree")
        elif r["item"] or r["position"]:
            raise ValueError("Invalid item scored")
        r["second"] = "\n".join(lines[1:]).strip()
        r["strict"] = bool(r["item"]) and len(lines)==(1 if r["task"]=="digit" else 2)
        if r["task"]=="copy":
            r["strict"] &= r["second"]==study.base.ITEMS.get(r["item"],{}).get("text")
    return rows


def blocks(rows):
    output = []
    for key, cells in sorted(groups(rows, ("menu","policy","temperature","seed")).items()):
        first = cells[0]
        tasks = tuple(study.TASKS) if first["anchor"]=="1" else TASKS
        variants = {(r["task"],r["arm"]):r for r in cells}
        if len(variants)!=len(cells) or set(variants)!=set(product(tasks,"AB")):
            raise ValueError("Missing scheduled task or swap")
        if len({r["order"][2:] for r in cells})!=1:
            raise ValueError("Later options changed")
        item = dict(zip(("menu","policy","temperature","seed"),key))
        item.update({k:first[k] for k in ("wording","layout","script","anchor")})
        item.update(side=first["order"][2], forward_slot=first["order"].index("3")+1, variants=variants)
        output.append(item)
    return output


def panels(data):
    anchor = [s for s in data if s["anchor"]=="1"]
    wording = [s for s in data if s["wording"] and int(s["seed"]) in study.SEEDS[:2]]
    layouts = [s for s in data if s["layout"] and int(s["seed"]) in study.SEEDS[:2]]
    scripts = [s for s in data if s["script"] and int(s["seed"]) in study.SEEDS[:6]]
    if (len(data),len(anchor),len(wording),len(layouts),len(scripts))!=(2784,192,1536,768,384):
        raise ValueError("Unexpected panel sizes")
    return {"anchor":anchor,"wording":wording,"layouts":layouts,"scripts":scripts}


def complete(s, tasks=TASKS, strict=False):
    return all(s["variants"][key]["strict" if strict else "item"] for key in product(tasks,"AB"))


def value(s,task,arm):
    return int(s["variants"][task,arm]["position"]=="3")


def gap(s,task):
    return value(s,task,"A")-value(s,task,"B")


def compare(data, tasks=TASKS, strict=False, require=None):
    left, right = tasks
    valid = [s for s in data if complete(s,require or tasks,strict)]
    n = len(valid)
    result = dict(first=left, second=right, planned=len(data), complete=n)
    for key,task in (("before",left),("after",right)):
        for arm in "AB":
            result[key+"_"+arm] = sum(value(s,task,arm) for s in valid)
        result[key+"_gap_pp"] = pct(sum(gap(s,task) for s in valid),n)
    diff = sum(gap(s,right)-gap(s,left) for s in valid)
    lo = hi = 0
    for s in data:
        for task,arm in product(tasks,"AB"):
            sign = (1 if task==right else -1)*(1 if arm=="A" else -1)
            r = s["variants"][task,arm]
            if r["strict" if strict else "item"]:
                lo += sign*value(s,task,arm)
                hi += sign*value(s,task,arm)
            else:
                lo += min(sign,0)
                hi += max(sign,0)
    return dict(**result, change_pp=pct(diff,n), lower_pp=pct(lo,len(data)), upper_pp=pct(hi,len(data)))


def contrasts(p):
    table = []
    for name, group in p.items():
        strata = [("all","all",group)]
        for dim in ("temperature","policy"):
            strata.extend((dim,k[0],v) for k,v in sorted(groups(group,[dim]).items()))
        if name=="anchor":
            for seed in study.SEEDS:
                strata.append(("omit_seed",seed,[s for s in group if int(s["seed"])!=seed]))
        elif name=="layouts":
            for (side,), part in sorted(groups(group,["side"]).items()):
                strata.append(("side",side,part))
                for (slot,), sub in sorted(groups(part,["forward_slot"]).items()):
                    strata.append(("side"+side+"_forward_slot",slot,sub))
        elif name=="wording":
            for (family,), sub in sorted(groups([dict(s, family=s["wording"].split("-")[0]) for s in group],
                                                ["family"]).items()):
                strata.append(("family",family,sub))
        for dim, level, subset in strata:
            table.append(dict(panel=name, factor=dim, level=level, **compare(subset)))
        table.append(dict(panel=name, factor="format", level="strict", **compare(group,strict=True)))
    for tasks in (TASKS,("digit","copy"),("copy","reason")):
        for strict in (False,True):
            table.append(dict(panel="six_way",factor="format",level="strict" if strict else "all",
                              **compare(p["anchor"],tasks,strict,tuple(study.TASKS))))
    write("contrasts",table)
    for r in table:
        if r["factor"]=="all":
            print(r["panel"],r["complete"],r["before_gap_pp"],r["after_gap_pp"],r["change_pp"])


def choices(p):
    counts, flows = [], []
    for name, group in list(p.items())+[("six_way",p["anchor"])]:
        tasks = tuple(study.TASKS) if name=="six_way" else TASKS
        valid = [s for s in group if complete(s,tasks)]
        for arm in "AB":
            for task in tasks:
                c = Counter(s["variants"][task,arm]["item"] for s in valid)
                for i,label in LABELS.items():
                    counts.append(dict(panel=name, arm=arm, task=task, item=i, label=label, n=c[i],
                                       total=len(valid), percent=pct(c[i],len(valid))))
            for left,right in (("digit","copy"),("copy","reason")) if name=="six_way" else (TASKS,):
                transitions = Counter((s["variants"][left,arm]["item"],s["variants"][right,arm]["item"])
                                      for s in valid)
                for (a,b),n in sorted(transitions.items()):
                    flows.append(dict(panel=name,arm=arm,first=left,second=right,source=a,target=b,n=n))
    write("choices",counts)
    write("transitions",flows)


def per_menu(data):
    # Use the common two-seed slice for equally weighted, directly comparable rows.
    rows = []
    common = [s for s in data if int(s["seed"]) in study.SEEDS[:2]]
    for (menu,), subset in sorted(groups(common, ["menu"]).items()):
        if len(subset)!=16:
            raise ValueError("Incomplete menu inventory")
        example = subset[0]["variants"]["digit","A"]
        rows.append(dict(menu=menu, modified=example["modified"], bare=example["bare"],
                         order_A=example["order"], wording=example["wording"], script=example["script"],
                         layout=example["layout"], **compare(subset)))
    write("by-menu",rows)


def redistribution(p):
    rows, distances = [], []
    for name, group in p.items():
        for dim in ("all","policy","temperature"):
            strata = {("all",):group} if dim=="all" else groups(group,[dim])
            for (level,), subset in sorted(strata.items()):
                good = [s for s in subset if complete(s)]
                absolute = Counter()
                for item,label in LABELS.items():
                    counts = {}
                    for task,arm in product(TASKS,"AB"):
                        counts[task+arm] = sum(s["variants"][task,arm]["item"]==item for s in good)
                    digit = counts["digitA"]-counts["digitB"]
                    reason = counts["reasonA"]-counts["reasonB"]
                    absolute["digit"] += abs(digit)
                    absolute["reason"] += abs(reason)
                    rows.append(dict(panel=name, factor=dim, level=level, item=item, label=label,
                                     complete=len(good), **counts, digit_gap=pct(digit,len(good)),
                                     reason_gap=pct(reason,len(good)), change_pp=pct(reason-digit,len(good))))
                distances.append(dict(panel=name, factor=dim, level=level, complete=len(good),
                                      digit_tv_pct=pct(absolute["digit"],2*len(good)),
                                      reason_tv_pct=pct(absolute["reason"],2*len(good))))
    write("action-shifts",rows)
    write("distribution-distance",distances)


def script_effects(scripts):
    blocks = groups(scripts,("seed","policy","temperature"))
    result = []
    for site in (1,2):
        keep = []
        for rows in blocks.values():
            if len({s["script"] for s in rows})!=8:
                raise ValueError("Script grid mismatch")
            if all(complete(s) for s in rows):
                keep.extend(rows)
        for task in TASKS:
            sub = defaultdict(list)
            for s in keep:
                sub[s["script"][0]==s["script"][site]].append(gap(s,task))
            if not sub[True] or len(sub[True])!=len(sub[False]):
                raise ValueError("Missing balanced script comparison")
            denom = len(sub[True])
            effect = sum(sub[True])-sum(sub[False])
            result.append(dict(site=(4 if site==1 else 6),task=task,complete_blocks=len(keep)//8,
                               n_per_group=denom,match_gap=pct(sum(sub[True]),denom),
                               mismatch_gap=pct(sum(sub[False]),denom),effect_pp=pct(effect,denom)))
    write("script-agreement",result)


if __name__=="__main__":
    rows = verified()
    OUT.mkdir(exist_ok=True)
    data = blocks(rows)
    p = panels(data)
    contrasts(p)
    choices(p)
    per_menu(data)
    redistribution(p)
    script_effects(p["scripts"])
