"""Replay the prespecified literal and exact-text measures on direct responses."""
import argparse
import csv
import hashlib
import itertools
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "metrics.json").read_text())
PLAN = json.loads((HERE / "protocol.json").read_text())
PRIMARY = {row["item"]: row["measure"] for row in SPEC["primary_comparisons"]}
PATTERNS = {
    name: {lang: re.compile(pattern) for lang, pattern in by_language.items()}
    for name, by_language in SPEC["lexical_patterns"].items()
}
BREAD = {
    name: [re.compile(pattern) for pattern in patterns]
    for name, patterns in SPEC["bread_categories"].items()
}
MEASURES = (*PATTERNS, "named_bread", "one_bread_name")


def normalize(text):
    return unicodedata.normalize("NFKC", text).lower().replace("’", "'").replace("‘", "'")


def classify(text, language):
    normalized = normalize(text)
    hits = {key: bool(pattern[language].search(normalized)) for key, pattern in PATTERNS.items()}
    breads = {name for name, patterns in BREAD.items() if any(p.search(normalized) for p in patterns)}
    return dict(hits, named_bread=bool(breads), one_bread_name=len(breads) == 1), breads


def load(results):
    path = results / "observations.csv"
    coverage = json.loads((results / "coverage.json").read_text())
    spec_digest = hashlib.sha256((HERE / "metrics.json").read_bytes()).hexdigest()
    lock = json.loads((HERE / "design-lock.json").read_text())
    if spec_digest != lock["sources"]["metrics.json"]:
        raise ValueError("Direct metrics differ from the frozen shared definitions")
    if hashlib.sha256(path.read_bytes()).hexdigest() != coverage["observations_sha256"]:
        raise ValueError("Response ledger differs from the run receipt")
    fields = json.loads((HERE.parents[1] / "prompts/fields.json").read_text())["fields"]
    policies = ["baseline", *(f["id"] for f in fields), "all"]
    temperatures = [str(t) for t in PLAN["temperatures"]]
    seeds = set(range(PLAN["first_seed"], PLAN["first_seed"] + PLAN["seed_count"]))
    cells = defaultdict(dict)
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["task"] != "direct":
                continue
            key = row["language"], row["item"], row["policy"], row["temperature"]
            seed = int(row["seed"])
            if seed in cells[key] or row["order"] or row["choice"] or row["position"]:
                raise ValueError(f"Invalid direct coordinate {row['id']}")
            if row["status"] == "completed":
                if not row["text"].strip():
                    raise ValueError(f"Empty completed reply {row['id']}")
                row["hits"], row["breads"] = classify(row["text"], row["language"])
            elif row["text"]:
                raise ValueError(f"Ineligible reply contains text at {row['id']}")
            cells[key][seed] = row
    expected = set(itertools.product(PLAN["questions"], PRIMARY, policies, temperatures))
    if set(cells) != expected or any(set(cell) != seeds for cell in cells.values()):
        raise ValueError("Missing or unexpected direct coordinates in observation ledger")
    return cells, temperatures


def levels(key, cell):
    language, item, policy, temperature = key
    meta = dict(language=language, item=item, policy=policy, temperature=temperature)
    eligible = [r for r in cell.values() if r["status"] == "completed"]
    forms = Counter(r["text"] for r in eligible)
    modal = min(forms, key=lambda text: (-forms[text], text)) if forms else ""
    counts = Counter()
    breads = Counter()
    for row in eligible:
        counts.update(row["hits"])
        breads.update(row["breads"])
    level = dict(**meta, planned=len(cell), eligible=len(eligible),
                 **{measure: counts[measure] for measure in MEASURES},
                 distinct_replies=len(forms), modal_n=forms[modal],
                 modal_ties=sum(n == forms[modal] for n in forms.values()),
                 example_id=min((r["id"] for r in eligible if r["text"] == modal), default=""),
                 modal_text=modal)
    categories = []
    if item == "3":
        for name, hits in {**{name: breads[name] for name in BREAD},
                           "no_listed_name": len(eligible) - counts["named_bread"]}.items():
            categories.append(dict(**meta, category=name, planned=len(cell), eligible=len(eligible),
                                   mentions=hits, most_frequent_listed=int(name in BREAD and hits > 0
                                                                         and hits == max(breads.values()))))
    return level, categories


def paired(left, right, measure):
    both = gains = losses = left_n = right_n = low = high = 0
    for seed, a in left.items():
        b = right[seed]
        x = a.get("hits", {}).get(measure)
        y = b.get("hits", {}).get(measure)
        low += int(bool(y)) - int(x is not False)
        high += int(y is not False) - int(bool(x))
        if x is not None and y is not None:
            both += 1
            gains += y and not x
            losses += x and not y
            left_n += x
            right_n += y
    n = len(left)
    return dict(measure=measure, planned=n, eligible_pairs=both, left_hits=left_n,
                right_hits=right_n, gains=gains, losses=losses,
                delta_pp=round(100 * (gains - losses) / both, 4) if both else "",
                planned_low_pp=round(100 * low / n, 4), planned_high_pp=round(100 * high / n, 4))


def save(results, name, rows):
    with (results / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(study_dir):
    results = study_dir / "results"
    cells, temperatures = load(results)
    levels_table, bread_table, comparisons = [], [], []
    for key, cell in sorted(cells.items()):
        language, item, policy, temperature = key
        level, counts = levels(key, cell)
        levels_table.append(level)
        bread_table.extend(counts)
        contrasts = []
        if policy != "baseline":
            contrasts.append(("field_minus_baseline", "baseline", temperature))
        if temperature != temperatures[0]:
            contrasts.append(("temperature_minus_zero", policy, temperatures[0]))
        for comparison, left_policy, left_temp in contrasts:
            left = cells[language, item, left_policy, left_temp]
            for measure in (PRIMARY[item], "question_mark"):
                comparisons.append(dict(comparison=comparison, language=language, item=item,
                                        left_policy=left_policy, right_policy=policy,
                                        left_temperature=left_temp, right_temperature=temperature,
                                        **paired(left, cell, measure)))
    save(results, "direct-levels.csv", levels_table)
    save(results, "direct-bread.csv", bread_table)
    save(results, "direct-contrasts.csv", comparisons)
    print(f"{len(levels_table)} direct cells, {len(comparisons)} paired contrasts, "
          f"{sum(r['eligible'] for r in levels_table)} eligible replies")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-dir", type=Path, default=HERE,
                        help="directory containing a results/ ledger for the shared direct design")
    main(parser.parse_args().study_dir)
