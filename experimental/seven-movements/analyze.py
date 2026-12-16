"""Offline reconstruction of the choice, reference and ordered-trace comparisons."""
from collections import Counter, defaultdict
import csv
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect
m = collect.m
OUT = m.RESULTS / "analysis"
COMPARISONS = (("number", "quote"), ("generic", "number"), ("generic", "quote"))


def write(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def verify(wave):
    rows, seal = collect.public(wave)
    jobs, maps, _, deps, blocked = collect.build(wave)
    if (seal["inventory_sha256"] != m.live.inventory(jobs) or seal["map_sha256"] != m.live.sha(m.live.packed(maps))
            or seal["upstream"] != deps or seal["blocked_free_parents"] != blocked or set(maps) != {r["id"] for r in rows}):
        raise ValueError("Public rows are not the registered wave")
    for r in rows:
        if any(r[k] != str(v) for k, v in maps[r["id"]].items()):
            raise ValueError("Public factors differ from their schedule")
        if wave != "readings" and r["status"] == "completed":
            if (r["position"] not in tuple("1234567") or r["order"][int(r["position"])-1] != r["item"]):
                raise ValueError("Reported position and canonical action disagree")
    return rows


def pct(n, d):
    return round(100 * n / d, 4) if d else ""


def groups(rows, dimensions):
    yield "all", "all", rows
    for dim in dimensions:
        by = defaultdict(list)
        for r in rows:
            by[r[dim]].append(r)
        for level, subset in sorted(by.items()):
            yield dim, level, subset


def choices(rows):
    def record(item, dim, level, group):
        valid = sum(x["status"] == "completed" for x in group)
        count = sum(x["item"] == item for x in group)
        return dict(action=item, wording=m.ITEMS[item]["text"], stratum=dim, level=level, planned=len(group),
                    valid=valid, selected=count, percent_of_valid=pct(count, valid),
                    lower_pct=pct(count, len(group)), upper_pct=pct(count+len(group)-valid, len(group)))
    table = []
    for i in m.ITEMS:
        table.extend(record(i, dim, level, g) for dim, level, g in groups(rows, m.FACTORS))
        for pos in range(7):
            exposed = [r for r in rows if r["order"][pos] == i]
            table.append(record(i, "display_position", pos+1, exposed))
    write("choice-counts", table)
    by = defaultdict(dict)
    for r in rows:
        by[r["order"], r["temperature"], r["seed"]][r["policy"]] = r["item"] or "missing"
    transitions = Counter((v["baseline"], v["all"]) for v in by.values())
    write("choice-field-transitions", [dict(baseline=a, all_fields=b, n=n) for (a,b), n in sorted(transitions.items())])
    sub = [r for r in rows if r["continuation"] == "free"]
    write("free-continuation-sample", [record(i, "preselected", "free", sub) for i in m.ITEMS])
    return table


def check_references(choices):
    jobs, maps, _, blocked = m.narrations({r['id']:r for r in choices})
    histories = defaultdict(dict)
    placement = Counter()
    for key, _, raw, _, _ in jobs:
        meta = maps[key]
        histories[meta['history']][meta['arm']] = (meta, json.loads(raw))
        if meta['sample'] == 'control' and meta['arm'] == 'generic':
            placement[meta['target'], meta['target_position']] += 1
    if placement != dict.fromkeys(product(m.ITEMS, '1234567'), 16):
        raise ValueError('Controlled targets are not balanced over displayed positions')
    for arms in histories.values():
        (meta, generic), (_, number), (_, quote) = (arms[a] for a in m.ARMS)
        suffix = quote['messages'][-1]
        literal = '「' + m.ITEMS[meta['target']]['text'] + '」'
        if suffix['content'].count(literal) != 1:
            raise ValueError('Unexpected quoted-action intervention')
        suffix['content'] = suffix['content'].replace(literal, '', 1)
        if number != quote or generic['messages'][:-1] != number['messages'][:-1]:
            raise ValueError('A paired continuation differs outside the reference')
    print('Verified',len(histories),'matched continuations and',len(blocked),'blocked free histories.')


def component(trace, target):
    if not trace:
        return "unresolved"
    if trace == target:
        return "exact"
    if len(target) == 1:
        return "other_trace"
    second = target[1]
    if trace == "S":
        return "stop_only"
    if trace == second:
        return "second_only"
    if trace == second + "S":
        return "reversed"
    if "S" in trace and second in trace:
        return "both_in_order_with_extra" if trace.index("S") < trace.rindex(second) else "both_reversed_with_extra"
    if "S" in trace:
        return "stop_without_second_with_extra"
    if second in trace:
        return "second_without_stop_with_extra"
    return "neither"


def flag(x):
    return {True:"yes", False:"no", None:""}[x]


def score(rows, ratings):
    judges = defaultdict(dict)
    for r in ratings:
        label = r["clarity"] + ":" + r["trace"] if r["status"] == "completed" else "missing"
        judges[r["form"]][r["judge"]] = label
    expected = {m.live.sha(r["text"].encode()) for r in rows if r["status"] == "completed"}
    if expected != set(judges) or any(set(v) != set(m.JUDGES) for v in judges.values()):
        raise ValueError("Ratings are not one pair per distinct valid surface form")
    counts, result = Counter(), []
    for r in rows:
        valid = r["status"] == "completed"
        h = m.live.sha(r["text"].encode()) if valid else ""
        a, b = (judges[h][j] if valid else "missing" for j in ("a","b"))
        trace = a.split(":",1)[1] if a == b and a.startswith("clear:") else ""
        target = m.ITEMS[r["target"]]["trace"]
        number = (r["position"] == r["target_position"]) if valid else None
        exact = (trace == target) if trace else None
        joint = False if number is False or exact is False else True if number is True and exact is True else None
        result.append(dict(r, form=h, reader_a=a, reader_b=b, consensus=trace,
                           num_ok=flag(number), exact=flag(exact), joint=flag(joint), category=component(trace, target)))
        if valid:
            counts[a,b] += 1
    unique = Counter((j["a"],j["b"]) for j in judges.values())
    write("reader-agreement", [dict(reader_a=a,reader_b=b,forms=n,narrations=counts[a,b])
                                for (a,b),n in sorted(unique.items())])
    fields = ("id","history","sample","arm","target","target_position","form","reader_a","reader_b","consensus",
              "num_ok","exact","joint","category")
    write("scored-narrations", [{k:r[k] for k in fields} for r in result])
    return result


def comparison(pairs, metric):
    complete = [(a[metric], b[metric]) for a,b in pairs if a[metric] and b[metric]]
    left = sum(a == "yes" for a,_ in complete)
    right = sum(b == "yes" for _,b in complete)
    fixed = 0
    unknown = defaultdict(Counter)
    for a,b in pairs:
        for sign,r in ((-1,a),(1,b)):
            if r[metric]:
                fixed += sign*(r[metric] == "yes")
            else:
                # One unresolved exact text can realize at most one of the seven target traces.
                key = r["form"] if metric != "num_ok" and r["form"] else "slot/" + r["id"]
                unknown[key][r["target"]] += sign
    lo = fixed + sum(min([0,*v.values()]) for v in unknown.values())
    hi = fixed + sum(max([0,*v.values()]) for v in unknown.values())
    return dict(planned=len(pairs), resolved_pairs=len(complete), left_yes=left, right_yes=right,
                lost=sum(a=="yes" and b=="no" for a,b in complete), gained=sum(a=="no" and b=="yes" for a,b in complete),
                delta_resolved_pp=pct(right-left,len(complete)), lower_all_pp=pct(lo,len(pairs)),
                upper_all_pp=pct(hi,len(pairs)))


def narrations(rows):
    histories = defaultdict(dict)
    for r in rows:
        histories[r["history"]][r["arm"]] = r
    if any(set(v) != set(m.ARMS) for v in histories.values()):
        raise ValueError("Incomplete planned triples")
    # Preserve all seven actions in tables even when a free-choice sample has zero for an action.
    totals, contrasts, components, cross = [], [], [], []
    for sample in ("free","control"):
        triples = [v for v in histories.values() if v["generic"]["sample"] == sample]
        for target in ("all", *m.ITEMS):
            tx = triples if target=="all" else [v for v in triples if v["generic"]["target"]==target]
            header = dict(sample=sample,target=target)
            for arm in m.ARMS:
                armrows = [v[arm] for v in tx]
                n = len(armrows)
                good = sum(r["exact"] == "yes" for r in armrows)
                bad = sum(r["exact"] == "no" for r in armrows)
                totals.append(dict(**header,arm=arm,n=n,valid=sum(r["status"]=="completed" for r in armrows),
                                   number_correct=sum(r["num_ok"]=="yes" for r in armrows),
                                   exact=good,other_trace=bad,unresolved=n-good-bad,resolved=good+bad,
                                   exact_lower_pct=pct(good,n),exact_upper_pct=pct(n-bad,n),
                                   both_correct=sum(r["joint"]=="yes" for r in armrows),
                                   right_number_other_trace=sum(r["num_ok"]=="yes" and r["exact"]=="no" for r in armrows),
                                   wrong_number_exact_trace=sum(r["num_ok"]=="no" and r["exact"]=="yes" for r in armrows)))
                if target in ("5","7"):
                    for typ, count in sorted(Counter(r["category"] for r in armrows).items()):
                        components.append(dict(**header,arm=arm,category=typ,n=count))
                if target != "all":
                    tab = Counter((r["item"] or "missing", r["consensus"] or "unresolved") for r in armrows)
                    cross.extend(dict(**header,arm=arm,restated_item=i,trace=t,n=c) for (i,t),c in sorted(tab.items()))
            for (left,right), metric in product(COMPARISONS, ("num_ok","exact","joint")):
                pairs = [(v[left],v[right]) for v in tx]
                contrasts.append(dict(**header,left_arm=left,right_arm=right,metric=metric,**comparison(pairs,metric)))
    write("continuation-totals",totals)
    write("paired-contrasts",contrasts)
    write("compound-components",components)
    write("number-and-trace",cross)
    # Exploratory verbatim counts distinguish a matched trace from literal repetition.
    surface = []
    for (sample,arm,target), vals in sorted(_surface_groups(rows).items()):
        label = m.ITEMS[target]['text']
        surface.append(dict(sample=sample,arm=arm,target=target,valid=len(vals),
                            contains_label=sum(label in r['text'] for r in vals),
                            label_only=sum(r['text'].strip().rstrip('。．.!！') == label for r in vals),
                            exact_trace_without_literal=sum(r['exact']=='yes' and label not in r['text'] for r in vals)))
    write('verbatim-wording',surface)
    examples = defaultdict(list)
    for r in rows:
        if r["target"] in ("5","7") and r["status"] == "completed":
            examples[r["sample"],r["target"],r["arm"],r["category"]].append(r)
    sample_rows = []
    for key, group in sorted(examples.items()):
        r = min(group,key=lambda x:m.old.order_key("movement-example-v1",x["id"]))
        sample_rows.append(dict(id=r["id"],sample=r["sample"],target=r["target"],arm=r["arm"],category=r["category"],
                                n_in_cell=len(group),number=r["position"],text=r["text"],
                                reader_a=r["reader_a"],reader_b=r["reader_b"]))
    write("compound-examples", sample_rows)
    exceptions = []
    for h, arms in sorted(histories.items()):
        if any(r['num_ok'] != 'yes' or r['exact'] != 'yes' for r in arms.values()):
            for arm in m.ARMS:
                r = arms[arm]
                exceptions.append({k:r[k] for k in ('id','history','sample','target','target_position','arm',
                                  'position','text','reader_a','reader_b','exact')})
    if exceptions:
        write('exception-histories', exceptions)
    return totals


def _surface_groups(rows):
    grouped = defaultdict(list)
    for r in rows:
        if r['status'] == 'completed':
            grouped[r['sample'],r['arm'],r['target']].append(r)
    return grouped


if __name__ == "__main__":
    m.check_lock()
    OUT.mkdir(exist_ok=True, parents=True)
    source = verify("choices")
    first = choices(source)
    check_references(source)
    output = narrations(score(verify("narrations"), verify("readings")))
    print("Free-choice counts:", [(r["wording"],r["selected"]) for r in first if r["stratum"]=="all"])
    for r in output:
        if r["target"] in ("5","7") and r["sample"] == "control":
            print(r["target"],r["arm"],r["n"],r["number_correct"],r["exact"],r["other_trace"],r["unresolved"])
