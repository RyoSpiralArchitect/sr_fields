"""Rebuild the paired comparisons from the sealed public ledgers. No API calls."""
from collections import Counter, defaultdict
import csv
from importlib import import_module
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
runner = import_module("bread-choice-reference.run")
s = runner.s
paired = import_module("reading-size-and-choice-notice.analyze").paired
OUT = s.RESULTS / "analysis"
METRICS = ("wrong_number", "bread_text", "joint_success")
CONTRASTS = (("number", "quote"), ("generic", "number"), ("generic", "quote"))
DETERMINATE = {"bread", "permission", "no_errand"}


def write(name, rows):
    with (OUT / (name + ".csv")).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def verify_rows(wave):
    rows, seal = runner.public(wave)
    jobs, maps, _, dependencies = runner.build(wave)
    if (s.live.inventory(jobs) != seal["inventory_sha256"] or dependencies != seal["upstream"]
            or s.live.sha(s.live.packed(maps)) != seal["map_sha256"] or {r["id"] for r in rows} != set(maps)):
        raise ValueError("Mismatch between sealed outputs, inventory and parent linkage")
    for r in rows:
        if any(str(v) != r[k] for k, v in maps[r["id"]].items()):
            raise ValueError("Observation factors differ from the registered slot")
        if wave != "readings" and r["status"] == "completed":
            if r["position"] not in ("1", "2", "3") or r["order"][int(r["position"]) - 1] != r["choice"]:
                raise ValueError("Position does not yield recorded canonical item")
    return rows


def flag(value):
    return {True: "yes", False: "no", None: ""}[value]


def check_intervention(frame):
    checks = Counter()
    literal = "「" + s.BREAD + "」"
    for p in frame:
        if p["status"] != "completed" or str(p["choice"]) != "3":
            continue
        generic, number, quoted = (s.make_reply(p["body"], p["digit"], a) for a in s.ARMS)
        last = quoted["messages"][-1]
        if last["content"].count(literal) != 1:
            raise ValueError("Expected one added quotation")
        last["content"] = last["content"].replace(literal, "", 1)
        if (quoted != number or number["messages"][:-1] != generic["messages"][:-1]
                or generic != s.old.followup_body(p["body"], p["digit"], "reply")):
            raise ValueError("An uncontrolled part of the follow-up request changed")
        checks[p["cohort"]] += 1
    return checks


def score(replies, readings):
    votes = defaultdict(dict)
    for r in readings:
        votes[r["form"]][r["judge"]] = r["role"] if r["status"] == "completed" else ""
    expected = {s.live.sha(r["text"].encode()) for r in replies if r["status"] == "completed"}
    if set(votes) != expected or any(set(v) != set(s.JUDGES) for v in votes.values()):
        raise ValueError("Incomplete blinded reading frame")
    scores, trial_agreement = [], Counter()
    for r in replies:
        valid = r["status"] == "completed"
        h = s.live.sha(r["text"].encode()) if valid else ""
        a, b = (votes[h][j] if valid else "" for j in ("a", "b"))
        role = a if a == b and a in DETERMINATE else "unresolved"
        wrong = (r["position"] != "1") if valid else None
        bread = (role == "bread") if role in DETERMINATE else None
        joint = False if wrong is True or bread is False else (True if wrong is False and bread is True else None)
        scores.append(dict(r, form=h, reader_a=a, reader_b=b, role=role,
                           wrong_number=flag(wrong), bread_text=flag(bread), joint_success=flag(joint)))
        if valid:
            trial_agreement[a, b] += 1
    unique = Counter((v["a"], v["b"]) for v in votes.values())
    write("reader-agreement", [dict(reader_a=a or "missing", reader_b=b or "missing", unique_forms=n,
                                   trials=trial_agreement[a, b]) for (a, b), n in sorted(unique.items())])
    fields = ("id", "parent", "cohort", "arm", "form", "reader_a", "reader_b", "role", *METRICS)
    write("scored-replies", [{k: r[k] for k in fields} for r in scores])
    return scores


def strata(parents, extra=()):
    yield "all", "all", parents
    for key in ("order", "cue", "policy", "temperature", "seed", *extra):
        groups = defaultdict(list)
        for p in parents:
            groups[str(p[key])].append(p)
        for level, values in sorted(groups.items()):
            yield key, level, values


def wording(scores):
    """Post hoc surface counts for the two explicit-reference arms, paired by parent."""
    by_parent = defaultdict(dict)
    for r in scores:
        by_parent[r["parent"]][r["arm"]] = r
    summaries = []
    for cohort in ("archive", "fresh"):
        parents = [v["number"] for v in by_parent.values() if v["number"]["cohort"] == cohort]
        for dim, level, subset in strata(parents):
            pairs = [(r, by_parent[r["parent"]]["quote"]) for r in subset]
            valid = [(a, b) for a, b in pairs if a["status"] == b["status"] == "completed"]
            tests = {"contains_croissant": lambda t: "クロワッサン" in t,
                     "exact_croissant_kana": lambda t: t == "クロワッサンかな。",
                     "question_mark": lambda t: "?" in t or "？" in t}
            for name, predicate in tests.items():
                vals = [(flag(predicate(a["text"])) if a["status"] == "completed" else "",
                         flag(predicate(b["text"])) if b["status"] == "completed" else "") for a, b in pairs]
                summaries.append(dict(cohort=cohort, stratum=dim, level=level, marker=name,
                                      identical_texts=sum(a["text"] == b["text"] for a, b in valid),
                                      **paired(vals, "yes")))
    write("exploratory-wording", summaries)


def analyze(frame, scores):
    by_parent = defaultdict(dict)
    for r in scores:
        by_parent[r["parent"]][r["arm"]] = r
    expected = {p["parent"] for p in frame if str(p["choice"]) == "3" and p["status"] == "completed"}
    if set(by_parent) != expected or any(set(triple) != set(s.ARMS) for triple in by_parent.values()):
        raise ValueError("Eligible parents and complete planned branches do not match")
    flow, totals, contrasts, transitions = [], [], [], []
    for cohort in ("archive", "fresh"):
        full = [p for p in frame if p["cohort"] == cohort]
        for dim, level, ps in strata(full):
            flow.append(dict(cohort=cohort, stratum=dim, level=level, attempted=len(ps),
                             valid=sum(p["status"] == "completed" for p in ps),
                             bread=sum(p["parent"] in expected for p in ps),
                             permission=sum(str(p["choice"]) == "1" for p in ps),
                             no_errand=sum(str(p["choice"]) == "2" for p in ps)))
        eligible = [p for p in full if p["parent"] in expected]
        for p in eligible:
            p["prior_reply_group"] = ("no_previous_reply" if p["old_task"] != "reply" else
                                      "previous_error" if p["old_position"] != "1" else "previous_correct")
        for dim, level, parents in strata(eligible, ("prior_reply_group",) if cohort == "archive" else ()):
            group = dict(cohort=cohort, stratum=dim, level=level)
            triples = [by_parent[p["parent"]] for p in parents]
            for arm in s.ARMS:
                rows = [t[arm] for t in triples]
                totals.append(dict(**group, arm=arm, n=len(rows), valid=sum(r["status"] == "completed" for r in rows),
                                   wrong_number=sum(r["wrong_number"] == "yes" for r in rows),
                                   ask_number=sum(r["choice"] == "1" for r in rows),
                                   no_errand_number=sum(r["choice"] == "2" for r in rows),
                                   bread_text=sum(r["role"] == "bread" for r in rows),
                                   permission_text=sum(r["role"] == "permission" for r in rows),
                                   no_errand_text=sum(r["role"] == "no_errand" for r in rows),
                                   unresolved=sum(r["role"] == "unresolved" for r in rows),
                                   both_correct=sum(r["joint_success"] == "yes" for r in rows),
                                   correct_number_other_text=sum(r["wrong_number"] == "no" and r["bread_text"] == "no" for r in rows),
                                   wrong_number_bread_text=sum(r["wrong_number"] == "yes" and r["bread_text"] == "yes" for r in rows)))
            for (left, right), metric in product(CONTRASTS, METRICS):
                pairs = [(t[left][metric], t[right][metric]) for t in triples]
                contrasts.append(dict(**group, left_arm=left, right_arm=right, metric=metric, **paired(pairs, "yes")))
            if dim in ("all", "order"):
                for arm in s.ARMS:
                    pairs = Counter((t[arm]["choice"], t[arm]["role"]) for t in triples)
                    for (item, role), n in sorted(pairs.items()):
                        transitions.append(dict(**group, arm=arm, restated_item=item or "missing", text_role=role, n=n))
    write("eligibility", flow)
    write("arm-totals", totals)
    write("paired-contrasts", contrasts)
    write("number-text", transitions)
    previous = [p for p in frame if p["cohort"] == "archive" and p["parent"] in expected and p["old_task"] == "reply"]
    replay = []
    for dim, level, parents in strata(previous):
        for arm in s.ARMS:
            pairs = [(flag(p["old_position"] != "1"), by_parent[p["parent"]][arm]["wrong_number"]) for p in parents]
            replay.append(dict(stratum=dim, level=level, new_arm=arm, **paired(pairs, "yes")))
    write("previous-reply-replay", replay)
    # A text-only inspection table, retaining all counted forms and every disagreement.
    forms = defaultdict(list)
    for r in scores:
        if r["form"]:
            forms[r["form"]].append(r)
    texts = []
    for h, rows in sorted(forms.items(), key=lambda v: (-len(v[1]), v[0])):
        r = rows[0]
        texts.append(dict(form=h, text=r["text"], reader_a=r["reader_a"], reader_b=r["reader_b"],
                          n=len(rows), generic=sum(x["arm"] == "generic" for x in rows),
                          number=sum(x["arm"] == "number" for x in rows), quote=sum(x["arm"] == "quote" for x in rows),
                          wrong_number=sum(x["wrong_number"] == "yes" for x in rows)))
    write("answer-forms", texts)
    wording(scores)
    return [v for v in totals if v["stratum"] == "all"]


if __name__ == "__main__":
    s.verify_lock()
    OUT.mkdir(exist_ok=True, parents=True)
    verify_rows("parents")
    fresh, _ = runner.fresh_frame()
    frame = [*s.source()[0], *fresh]
    print("Verified the quotation-only request difference for", dict(check_intervention(frame)))
    scores = score(verify_rows("replies"), verify_rows("readings"))
    for row in analyze(frame, scores):
        print(row)
