"""Compare the two original seeds and the twelve new seeds without pooling cohorts."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from importlib import import_module
from itertools import combinations, product
import json
from pathlib import Path
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
PILOT = HERE.with_name("three-openings-assignment")
sys.path.insert(0, str(HERE.parent))
previous = import_module("three-openings-assignment.analyze")
NUMBER_ONLY = import_module("three-openings-assignment.semantic_check").NUMBER_ONLY

SEEDS = {"pilot": (96201, 96202), "replication": tuple(range(97401, 97413))}
DIRECTIONS = ("positive", "negative", "zero", "undefined")
GROUP = ("model", "language", "stratum", "value")
MEASURE = ("item", "marker")


def load_groups(study, path):
    raw = (path / "observations.csv").read_bytes()
    coverage = json.loads((path / "coverage.json").read_bytes())
    if sha256(raw).hexdigest() != coverage["observations_sha256"]:
        raise ValueError(f"{study} observations differ from coverage")
    with (path / "observations.csv").open(newline="", encoding="utf-8") as source:
        groups = previous.inventory(r for r in csv.DictReader(source) if r["arm"] in ("free", "assigned"))
    expected = set(product(("mini", "luna"), ("en", "ja"), ("baseline", "all"), ("0", "0.4", "0.8", "1.2"),
                           map(str, SEEDS[study]), ("123", "132", "213", "231", "312", "321")))
    if set(groups) != expected:
        raise ValueError(f"{study} answer-coordinate inventory differs")
    for arms in groups.values():
        for row in arms.values():
            text = unicodedata.normalize("NFKC", row["text"]).strip()
            row["number_only"] = bool(NUMBER_ONLY.fullmatch(text))
    return groups


def is_number_free(group):
    return all(not r["number_only"] for r in group.values())


def cells(groups, study):
    seeds = SEEDS[study]
    by = defaultdict(list)
    for (model, lang, policy, temp, seed, _), arms in groups.items():
        which = "first" if int(seed) in seeds[:len(seeds) // 2] else "last"
        for kind, value in (("overall", "all"), ("field", policy), ("temperature", temp),
                            ("half", which), ("seed", seed)):
            by[model, lang, kind, value].append(arms)
    return by


def pair_counts(group, lang):
    """All comparisons use the assigned answer to the exact item chosen in the free arm."""
    free_ok = [c for c in group if c["free"]["status"] == "completed"]
    for item in previous.ITEMS:
        chosen = [c for c in free_ok if c["free"]["choice"] == item]
        pairs = [(c["free"], c[item]) for c in chosen if c[item]["status"] == "completed"]
        markers = [(previous.MARKERS[item], "hit"), ("question_mark", "question")]
        if item == "1" and lang == "en":
            markers.extend([(name, name) for name in ("starts_sure", "starts_of_course", "asks_whats_on_mind")])
        for name, key in markers:
            counts = Counter((f[key], a[key]) for f, a in pairs)
            free_only = counts[True, False]
            assigned_only = counts[False, True]
            n = len(pairs)
            yield dict(item=item, marker=name, coordinates=len(group), free_resolved=len(free_ok),
                       free_selected=len(chosen), assigned_resolved=sum(c[item]["status"] == "completed" for c in group),
                       paired=n, free_hits=free_only + counts[True, True], assigned_hits=assigned_only + counts[True, True],
                       free_only=free_only, assigned_only=assigned_only, both=counts[True, True],
                       neither=counts[False, False], exact_matches=sum(f["text"] == a["text"] for f, a in pairs),
                       free_minus_assigned_pp=previous.percentage(free_only - assigned_only, n))


def study_tables(study, groups):
    pairs, uniform = [], []
    for key, group in sorted(cells(groups, study).items()):
        cell = dict(zip(GROUP, key), study=study)
        scopes = [("all", group)]
        if cell["stratum"] == "overall":
            # As in the pilot sensitivity check, exclude the entire four-arm coordinate.
            scopes.append(("exclude_number_only_quartets", [c for c in group if is_number_free(c)]))
        for sample, cohort in scopes:
            meta = dict(**cell, sample=sample)
            pairs.extend(dict(**meta, **r) for r in pair_counts(cohort, cell["language"]))
            uniform.append(dict(**meta, **previous.composition(cohort)))
    return pairs, uniform


def direction(row):
    if not row["paired"]:
        return "undefined"
    return ("positive" if row["free_only"] > row["assigned_only"] else
            "negative" if row["free_only"] < row["assigned_only"] else "zero")


def ask_styles(groups, study):
    """Exploratory forms in the original permission taxonomy, restricted to matched ask replies."""
    out = []
    for key, group in sorted(cells(groups, study).items()):
        model, lang, stratum, value = key
        if stratum not in ("overall", "field"):
            continue
        paired = [c for c in group if c["free"]["status"] == c["1"]["status"] == "completed"
                  and c["free"]["choice"] == "1"]
        for arm, index in (("free", "free"), ("assigned", "1")):
            forms = defaultdict(Counter)
            identifiers = defaultdict(list)
            for c in paired:
                text = c[index]["text"]
                forms["all"][text] += 1
                forms[previous.direct_kind(text, lang)][text] += 1
                identifiers[text].append(c[index]["id"])
            for style in ("all", *previous.DIRECT):
                counts = forms[style]
                highest = max(counts.values(), default=0)
                modes = sorted(t for t, n in counts.items() if n == highest)
                mode = modes[0] if modes else ""
                out.append(dict(study=study, model=model, language=lang, stratum=stratum, value=value, arm=arm,
                                style=style, paired=len(paired), hits=sum(counts.values()), distinct_forms=len(counts),
                                mode_frequency=highest, mode_ties=len(modes), mode_text=mode,
                                example_id=min(identifiers[mode]) if modes else ""))
    return out


def comparisons(rows):
    joined, seed_signs = defaultdict(dict), defaultdict(Counter)
    # Enumerate the pilot-sized subsets only for the two planned mini ask contrasts.
    mini_seeds = defaultdict(list)
    for row in rows:
        if row["sample"] != "all":
            continue
        measure = tuple(row[k] for k in MEASURE)
        if row["stratum"] == "seed":
            seed_signs[row["model"], row["language"], *measure, row["study"]][direction(row)] += 1
            if row["study"] == "replication" and row["model"] == "mini" and row["marker"] == "asks_question_content":
                mini_seeds[row["language"]].append(row)
        elif row["stratum"] != "half":
            joined[tuple(row[k] for k in GROUP) + measure][row["study"]] = row
    out = []
    for key, arms in sorted(joined.items()):
        new, old = arms["replication"], arms["pilot"]
        record = dict(zip(GROUP + MEASURE, key))
        for cohort, row in arms.items():
            for k in ("paired", "free_hits", "assigned_hits", "free_minus_assigned_pp"):
                record[f"{cohort}_{k}"] = row[k]
            record[cohort + "_direction"] = direction(row)
        record["strict_sign_repeats"] = (int(direction(new) == direction(old))
                                         if direction(old) in ("positive", "negative") and new["paired"] else "")
        if new["stratum"] == "overall":
            for cohort in SEEDS:
                cs = seed_signs[new["model"], new["language"], new["item"], new["marker"], cohort]
                if sum(cs.values()) != len(SEEDS[cohort]):
                    raise ValueError("Missing requested-seed stratum")
                for sign in DIRECTIONS:
                    record[f"{cohort}_seeds_{sign}"] = cs[sign]
            if new["model"] == "mini" and new["marker"] == "asks_question_content":
                counts = Counter()
                for a, b in combinations(mini_seeds[new["language"]], 2):
                    pooled = {k: a[k] + b[k] for k in ("paired", "free_only", "assigned_only")}
                    counts[direction(pooled)] += 1
                record["two_seed_subsets"] = sum(counts.values())
                for sign in DIRECTIONS:
                    record["two_seed_subsets_" + sign] = counts[sign]
                record["two_seed_subsets_with_pilot_sign"] = counts[direction(old)]
        out.append(record)
    return out


def verify_pilot(pairs, uniform):
    # This is also a guard against changes in the reused marker functions.
    def prior(name):
        with (PILOT / "results" / name).open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))
    index = {tuple(r[k] for k in GROUP + MEASURE): r for r in pairs if r["sample"] == "all"}
    for old in prior("matched-answers.csv") + prior("english-ask-wording.csv"):
        key = tuple(old[k] for k in GROUP) + (old.get("item", "1"), old["marker"])
        now = index[key]
        for k in ("paired", "free_hits", "assigned_hits", "free_only", "assigned_only", "both", "neither"):
            if str(now[k]) != old[k]:
                raise ValueError(f"Pilot pair count mismatch {key} {k}")
    index = {tuple(r[k] for k in GROUP): r for r in uniform if r["sample"] == "all"}
    for old in prior("uniform-assignment.csv"):
        now = index[tuple(old[k] for k in GROUP)]
        if any(str(now[k]) != v for k, v in old.items()):
            raise ValueError("Pilot uniform assignment contrast changed")


def main():
    results = HERE / "results"
    paired, uniform = [], []
    examples, numbers, styles = [], [], []
    for study, folder in (("pilot", PILOT / "results"), ("replication", results)):
        groups = load_groups(study, folder)
        pair_rows, uniform_rows = study_tables(study, groups)
        if study == "pilot":
            verify_pilot(pair_rows, uniform_rows)
        paired.extend(pair_rows)
        uniform.extend(uniform_rows)
        styles.extend(ask_styles(groups, study))
        if study == "replication":
            examples = list(previous.illustrations(groups))
        for arms in groups.values():
            for r in arms.values():
                if r["status"] == "completed" and r["number_only"]:
                    numbers.append(dict(study=study, **{k: r[k] for k in
                                   ("model", "language", "arm", "policy", "temperature", "order", "seed", "position", "choice", "id", "text")}))
    # Comparison rows have per-seed sign columns only in the overall strata.
    compare = comparisons(paired)
    columns = list(dict.fromkeys(k for row in compare for k in row))
    previous.save(results, "answer-replication.csv", compare, columns)
    previous.save(results, "answer-pairs.csv", paired)
    previous.save(results, "answer-uniform.csv", uniform)
    previous.save(results, "answer-ask-styles.csv", styles)
    previous.save(results, "answer-examples.csv", examples, fields=["model", "language", "item", "marker", "direction", "candidates",
                  "policy", "temperature", "order", "seed", "free_id", "assigned_id", "free_text", "assigned_text"])
    previous.save(results, "answer-number-only.csv", sorted(numbers, key=lambda r: (r["study"], r["id"])),
                  fields=["study", "model", "language", "arm", "policy", "temperature", "order", "seed", "position", "choice", "id", "text"])


if __name__ == "__main__":
    main()
