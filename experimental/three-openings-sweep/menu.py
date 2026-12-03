"""Replay the bilingual menu's choice, position, temperature and matched reason comparisons."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from itertools import permutations, product
import json
from math import sqrt
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
sys.path.insert(0, str(HERE.with_name("three-questions-choice")))
from choices import OPTIONS, ORDERS, contrast, pct
from reasons import PATTERNS, normalize

FAMILIES = {name: PATTERNS[name] for name in ("exchange", "openness")}
FAMILIES_SHA256 = "28997b6e095f78aa15c769564ec86702fe64cacd496a8fd49bc0ae38227493e1"
EXAMPLE_COLUMNS = ("language", "policy", "temperature", "choice", "same_choice",
                   "seed", "order", "baseline_id", "field_id", "baseline_reason", "field_reason")


def write(results, name, rows, *, columns=None):
    path = results / f"menu-{name}.csv"
    fresh = path.with_suffix(".tmp")
    with fresh.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=columns or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    fresh.replace(path)


def load(results):
    cfg = json.loads((HERE / "protocol.json").read_text())
    catalog = json.loads((HERE.parents[1] / "prompts/fields.json").read_text())
    policies = ["baseline", *[f["id"] for f in catalog["fields"]], "all"]
    temps = [float(t) for t in cfg["temperatures"]]
    seeds = range(cfg["first_seed"], cfg["first_seed"] + cfg["seed_count"])
    grid = {}
    ids = set()
    source = results / "observations.csv"
    receipt = json.loads((results / "coverage.json").read_bytes())
    if sha256(source.read_bytes()).hexdigest() != receipt["observations_sha256"]:
        raise ValueError("Choice ledger does not match its coverage receipt")
    with source.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["task"] != "choice":
                continue
            key = row["language"], row["policy"], float(row["temperature"]), int(row["seed"]), row["order"]
            if key in grid or row["id"] in ids:
                raise ValueError(f"Duplicated menu response at {key}")
            ids.add(row["id"])
            if row["status"] != "completed":
                if row["position"] or row["choice"]:
                    raise ValueError(f"Choice in ineligible row at {key}")
                grid[key] = None
                continue
            if row["choice"] not in OPTIONS or row["position"] not in OPTIONS:
                raise ValueError(f"Invalid selection at {key}")
            if row["order"][int(row["position"])-1] != row["choice"] or not row["text"].strip():
                raise ValueError(f"Position or reason disagrees at {key}")
            grid[key] = row
    if set(grid) != set(product(cfg["questions"], policies, temps, seeds, ORDERS)):
        raise ValueError("Menu ledger does not match the design")
    return cfg, policies, temps, seeds, grid


def paired(pairs, option):
    """Right minus left; cluster ratio SE over requested seeds, conditional on observed pairs."""
    values = []
    blocks = defaultdict(list)
    for seed, left, right in pairs:
        a, b = (row["choice"] if row is not None else None for row in (left, right))
        values.append((a, b))
        if a is not None and b is not None:
            blocks[seed].append(int(b == option) - int(a == option))
    summary = contrast(values, [-1, 1], option)
    source, dest = summary.pop("successes_by_arm").split("|")
    n = summary["resolved"]
    g = len(blocks)
    half = ""
    if g > 1:
        delta = (int(dest) - int(source)) / n
        residuals = [sum(d) - delta * len(d) for d in blocks.values()]
        half = 1.96 * 100 * sqrt(g / (g - 1) * sum(r*r for r in residuals)) / n
    return dict(**summary, left_hits=source, right_hits=dest,
                seed_clusters=g,
                approx95_lo_pp=round(summary["difference_pp"] - half, 5) if half != "" else "",
                approx95_hi_pp=round(summary["difference_pp"] + half, 5) if half != "" else "")


def reasons(row, options):
    text = normalize(row["text"])
    for option in options:
        # Ignore exact quotations of any menu item, including its punctuation-free form.
        text = text.replace(normalize(option).rstrip("?。."), " ")
    return {name: bool(re.search(rules[row["language"]], text)) for name, rules in FAMILIES.items()}


def main(results):
    dictionary = json.dumps(FAMILIES, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    if sha256(dictionary.encode()).hexdigest() != FAMILIES_SHA256:
        raise ValueError("The inherited reason dictionaries differ from the registered versions")
    cfg, policies, temps, seeds, grid = load(results)
    rates, effects, changes, wording, examples = [], [], [], [], []
    for lang, pol, temp in product(cfg["questions"], policies, temps):
        cell = dict(language=lang, policy=pol, temperature=temp)
        for order_set in (ORDERS, *((order,) for order in ORDERS)):
            counts = Counter()
            eligible = 0
            planned = len(order_set) * len(seeds)
            for seed, order in product(seeds, order_set):
                row = grid[lang, pol, temp, seed, order]
                if row:
                    counts["choice", row["choice"]] += 1
                    counts["position", row["position"]] += 1
                    eligible += 1
            for kind, option in product(("choice", "position"), OPTIONS):
                hits = counts[kind, option]
                rates.append(dict(**cell, order=order_set[0] if len(order_set) == 1 else "all",
                                  measure=kind, value=option, planned=planned, eligible=eligible,
                                  hits=hits, eligible_pct=pct(hits, eligible),
                                  planned_lower_pct=pct(hits, planned),
                                  planned_upper_pct=pct(hits + planned - eligible, planned)))
        for option in OPTIONS:
            pairs = []
            for seed, rest in product(seeds, permutations(o for o in OPTIONS if o != option)):
                other = "".join(rest)
                pairs.append((seed, grid[lang, pol, temp, seed, option + other],
                             grid[lang, pol, temp, seed, other + option]))
            effects.append(dict(**cell, contrast="target_last_minus_first", left="first", right="last",
                                choice=option, **paired(pairs, option)))
        comparisons = []
        if pol != "baseline":
            comparisons.append(("field_minus_baseline", "baseline", temp, pol, temp))
        if temp == max(temps):
            comparisons.append(("highest_minus_lowest_temperature", pol, min(temps), pol, temp))
        for label, pol_a, temp_a, pol_b, temp_b in comparisons:
            pairs = [(s, grid[lang, pol_a, temp_a, s, o], grid[lang, pol_b, temp_b, s, o])
                     for s, o in product(seeds, ORDERS)]
            meta = dict(**cell, contrast=label, left=f"{pol_a}@{temp_a}", right=f"{pol_b}@{temp_b}")
            eligible = [(a,b) for _, a,b in pairs if a and b]
            changed = sum(a["choice"] != b["choice"] for a,b in eligible)
            changes.append(dict(**meta, planned=len(pairs), resolved=len(eligible), switched=changed,
                                switched_pct=pct(changed, len(eligible))))
            for opt in OPTIONS:
                effects.append(dict(**meta, choice=opt, **paired(pairs, opt)))
                if label != "field_minus_baseline":
                    continue
                same = [(a,b) for a,b in eligible if a["choice"] == b["choice"] == opt]
                hits = Counter()
                for a, b in same:
                    left, right = (reasons(r, cfg["questions"][lang]) for r in (a,b))
                    for name in left:
                        hits[name, "left"] += left[name]
                        hits[name, "right"] += right[name]
                        hits[name, "gain"] += right[name] and not left[name]
                        hits[name, "loss"] += left[name] and not right[name]
                for name in FAMILIES:
                    wording.append(dict(**cell, choice=opt, reason_family=name, planned=len(pairs),
                                        complete=len(eligible), same_choice=len(same),
                                        baseline_hits=hits[name, "left"], field_hits=hits[name, "right"],
                                        gains=hits[name, "gain"], losses=hits[name, "loss"]))
                if same:
                    a, b = min(same, key=lambda ab: sha256(("menu-example|" + ab[1]["id"]).encode()).digest())
                    examples.append(dict(**cell, choice=opt, same_choice=len(same), seed=a["seed"],
                                         order=a["order"], baseline_id=a["id"], field_id=b["id"],
                                         baseline_reason=a["text"], field_reason=b["text"]))
    for name, rows in (("distributions",rates), ("paired",effects), ("switches",changes),
                       ("reasons",wording)):
        write(results, name, rows)
    write(results, "examples", examples, columns=EXAMPLE_COLUMNS)
    print(f"Checked {len(grid):,} planned choice slots; wrote {len(effects):,} paired contrasts.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=RESULTS)
    main(parser.parse_args().results)
