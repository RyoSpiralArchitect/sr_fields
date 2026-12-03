"""Compare a freely chosen answer with the answer to the same assigned opening."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "three-openings-sweep"
sys.path.insert(0, str(PREVIOUS / "content-analysis"))
sys.path.insert(0, str(PREVIOUS))
from bread import features
from direct import PATTERNS, normalize
from permission import DIRECT, direct_kind

ITEMS = ("1", "2", "3")
MARKERS = {"1": "asks_question_content", "2": "chat_phrase", "3": "reciprocal_phrase_at_end"}
COORDINATE = ("model", "language", "policy", "temperature", "seed", "order")


def annotate(row):
    item, language, text = (row[k] for k in ("choice", "language", "text"))
    normalized = normalize(text)
    if item == "1":
        style = direct_kind(text, language)
        hit = style == DIRECT[0]
        if language == "en":
            opening = normalized.lstrip()
            row["starts_sure"] = bool(re.match(r"^sure\b", opening))
            row["starts_of_course"] = bool(re.match(r"^of course\b", opening))
            row["asks_whats_on_mind"] = style == "asks_whats_on_mind"
    elif item == "2":
        hit = bool(PATTERNS["chat_phrase"][language].search(normalized))
    else:
        hit = features(dict(task="direct", language=language, text=text))["reciprocal_phrase_at_end"]
    row["hit"] = hit
    row["question"] = bool(PATTERNS["question_mark"][language].search(normalized))


def inventory(rows):
    seen = set()
    groups = defaultdict(dict)
    for row in rows:
        if row["arm"] == "free" and row["assigned"] == "":
            arm = "free"
        elif row["arm"] == "assigned" and row["assigned"] in ITEMS:
            arm = row["assigned"]
        else:
            raise ValueError(f"Invalid arm at {row['id']}")
        coord = tuple(row[k] for k in COORDINATE)
        if row["id"] in seen or arm in groups[coord]:
            raise ValueError(f"Duplicate slot at {row['id']}")
        seen.add(row["id"])
        if row["status"] == "completed":
            if row["choice"] not in ITEMS or not row["text"].strip():
                raise ValueError(f"Unusable completed observation at {row['id']}")
            if arm != "free" and arm != row["choice"]:
                raise ValueError(f"Unfulfilled assignment marked completed at {row['id']}")
            annotate(row)
        groups[coord][arm] = row
    for coordinate, arms in groups.items():
        if set(arms) != {"free", *ITEMS}:
            raise ValueError(f"Missing planned arm at {coordinate}")
    return groups


def percentage(numerator, denominator):
    return round(100 * numerator / denominator, 4) if denominator else ""


def contrasts(cohort):
    free_ok = [c for c in cohort if c["free"]["status"] == "completed"]
    for item in ITEMS:
        chosen = [c for c in free_ok if c["free"]["choice"] == item]
        pairs = [(c["free"], c[item]) for c in chosen if c[item]["status"] == "completed"]
        counts = Counter((f["hit"], a["hit"]) for f, a in pairs)
        n = len(pairs)
        free_only, assigned_only = counts[True, False], counts[False, True]
        fq = sum(f["question"] for f, _ in pairs)
        aq = sum(a["question"] for _, a in pairs)
        yield dict(item=item, marker=MARKERS[item], coordinates=len(cohort), free_resolved=len(free_ok),
                   free_selected=len(chosen), assigned_resolved=sum(c[item]["status"] == "completed" for c in cohort),
                   paired=n, free_hits=free_only + counts[True, True], assigned_hits=assigned_only + counts[True, True],
                   free_only=free_only, assigned_only=assigned_only, both=counts[True, True], neither=counts[False, False],
                   free_minus_assigned_pp=percentage(free_only - assigned_only, n),
                   exact_answer_matches=sum(f["text"] == a["text"] for f, a in pairs),
                   free_question_marks=fq, assigned_question_marks=aq, question_difference_pp=percentage(fq - aq, n))


def composition(cohort):
    # On complete coordinates, the three assigned observations give the exact
    # mean for uniform assignment, with no simulated random draws.
    complete = [c for c in cohort if all(r["status"] == "completed" for r in c.values())]
    n = len(complete)
    free = sum(c["free"]["question"] for c in complete)
    yoked = sum(c[c["free"]["choice"]]["question"] for c in complete)
    assigned = sum(c[item]["question"] for c in complete for item in ITEMS)
    return dict(coordinates=len(cohort), complete_quartets=n, free_questions=free, yoked_assigned_questions=yoked,
                uniform_assigned_questions=assigned, uniform_assigned_answers=3 * n,
                free_rate_pct=percentage(free, n), yoked_rate_pct=percentage(yoked, n),
                uniform_rate_pct=percentage(assigned, 3 * n),
                free_minus_yoked_pp=percentage(free - yoked, n),
                yoked_minus_uniform_pp=percentage(3 * yoked - assigned, 3 * n),
                free_minus_uniform_pp=percentage(3 * free - assigned, 3 * n))


def english_wording(cohort):
    # Exploratory follow-up after reading the English ask answers.
    pairs = [(c["free"], c["1"]) for c in cohort if c["free"]["status"] == "completed"
             and c["free"]["choice"] == "1" and c["1"]["status"] == "completed"]
    for marker in ("starts_sure", "starts_of_course", "asks_whats_on_mind"):
        counts = Counter((f[marker], a[marker]) for f, a in pairs)
        free_only, assigned_only = counts[True, False], counts[False, True]
        yield dict(marker=marker, paired=len(pairs), free_hits=free_only + counts[True, True],
                   assigned_hits=assigned_only + counts[True, True], free_only=free_only,
                   assigned_only=assigned_only, both=counts[True, True], neither=counts[False, False],
                   free_minus_assigned_pp=percentage(free_only - assigned_only, len(pairs)))


def illustrations(groups):
    candidates = defaultdict(list)
    directions = {(True, True): "both", (True, False): "free_only",
                  (False, True): "assigned_only", (False, False): "neither"}
    for arms in groups.values():
        free = arms["free"]
        if free["status"] != "completed":
            continue
        item = free["choice"]
        assigned = arms[item]
        if assigned["status"] != "completed":
            continue
        direction = directions[free["hit"], assigned["hit"]]
        key = free["model"], free["language"], item, direction
        candidates[key].append((free, assigned))
    for (model, language, item, direction), pairs in sorted(candidates.items()):
        free, assigned = min(pairs, key=lambda p: sha256(("assignment-example|" + p[0]["id"]).encode()).digest())
        yield dict(model=model, language=language, item=item, marker=MARKERS[item], direction=direction,
                   candidates=len(pairs), policy=free["policy"], temperature=free["temperature"],
                   order=free["order"], seed=free["seed"], free_id=free["id"], assigned_id=assigned["id"],
                   free_text=free["text"], assigned_text=assigned["text"])


def save(directory, name, rows, fields=None):
    target = directory / name
    temporary = target.with_suffix(".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(target)


def analyze(rows, directory):
    groups = inventory(rows)
    if not groups:
        raise ValueError("Empty observation ledger")
    strata = defaultdict(list)
    for (model, lang, policy, temp, _, _), arms in groups.items():
        for kind, value in (("overall", "all"), ("temperature", temp), ("field", policy)):
            strata[model, lang, kind, value].append(arms)
    paired, mixed, wording = [], [], []
    for (model, lang, kind, value), cohort in sorted(strata.items()):
        cell = dict(model=model, language=lang, stratum=kind, value=value)
        paired.extend(dict(**cell, **row) for row in contrasts(cohort))
        mixed.append(dict(**cell, **composition(cohort)))
        if lang == "en":
            wording.extend(dict(**cell, **row) for row in english_wording(cohort))
    save(directory, "matched-answers.csv", paired)
    save(directory, "uniform-assignment.csv", mixed)
    if wording:
        save(directory, "english-ask-wording.csv", wording)
    examples = list(illustrations(groups))
    save(directory, "matched-examples.csv", examples, fields=[
        "model", "language", "item", "marker", "direction", "candidates", "policy", "temperature",
        "order", "seed", "free_id", "assigned_id", "free_text", "assigned_text"])
    print(f"{len(groups)} coordinates; {sum(r['paired'] for r in paired if r['stratum'] == 'overall')} yoked pairs; "
          f"{sum(r['complete_quartets'] for r in mixed if r['stratum'] == 'overall')} complete quartets")


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    from live import schedule, verify

    rows, jobs, _ = schedule()
    verify(rows, jobs)
    results = HERE / "results"
    with (results / "observations.csv").open(newline="", encoding="utf-8") as f:
        analyze(csv.DictReader(f), results)
