"""Compare mini and Luna by identical task, language, Field, temperature, item/order and seed.

Direct labels are frozen lexical indicators; menu labels are canonical choices. The text
column is a free reply for direct and its reason for choice. Model agreement counts compare
separate draws at matched design settings. All reported bounds vary unobserved binary
endpoints over the fixed inventory; they are not sampling intervals.
"""

import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from direct import PRIMARY, classify


def load(path, design):
    receipt = json.loads((path / "coverage.json").read_bytes())
    source = path / "observations.csv"
    if sha256(source.read_bytes()).hexdigest() != receipt["observations_sha256"]:
        raise ValueError("Ledger differs from its coverage receipt")
    groups = defaultdict(dict)
    ids = set()
    with source.open(newline="", encoding="utf-8") as fp:
        for row in csv.DictReader(fp):
            if row["id"] in ids:
                raise ValueError(f"Duplicate ID {row['id']}")
            ids.add(row["id"])
            task = row["task"]
            group = task, row["language"], row["policy"], row["temperature"], row["item"]
            block = int(row["seed"]), row["order"]
            if block in groups[group]:
                raise ValueError(f"Duplicate coordinate {group} {block}")
            if row["status"] == "completed":
                if not row["text"].strip():
                    raise ValueError("Missing eligible reply")
                if task == "direct":
                    flags, _ = classify(row["text"], row["language"])
                    value = flags[PRIMARY[row["item"]]]
                else:
                    pos = row["position"]
                    if pos not in ("1", "2", "3") or row["order"][int(pos) - 1] != row["choice"]:
                        raise ValueError("Inconsistent menu selection and position")
                    value = row["choice"]
            else:
                value = None
            groups[group][block] = row["id"], value, row["text"]
    policies = ["baseline", *[f["id"] for f in json.loads(
        (HERE.parents[1] / "prompts/fields.json").read_text())["fields"]], "all"]
    conditions = list(product(design["questions"], policies, map(str, design["temperatures"])))
    seeds = range(design["first_seed"], design["first_seed"] + design["seed_count"])
    orders = tuple("".join(o) for o in permutations("123"))
    expected = {}
    for lang, policy, temp in conditions:
        for item in PRIMARY:
            expected["direct", lang, policy, temp, item] = set(product(seeds, [""]))
        expected["choice", lang, policy, temp, ""] = set(product(seeds, orders))
    if groups.keys() != expected.keys() or any(groups[k].keys() != v for k, v in expected.items()):
        raise ValueError("Mismatched or missing planned coordinates in model ledger")
    return groups


def outcome(observation, option):
    value = observation[1]
    if value is None or option is None:
        return value
    return value == option


def pp(n, d):
    return round(100 * n / d, 6) if d else ""


def summarize(values, signs):
    """Linear contrast means on complete blocks, plus sharp bounds over all planned blocks."""
    complete = [v for v in values if None not in v]
    totals = [sum(v[j] for v in complete) for j in range(len(signs))]
    change = sum(s * n for s, n in zip(signs, totals))
    low = high = 0
    for block in values:
        for sign, val in zip(signs, block):
            low += min(0, sign) if val is None else sign * val
            high += max(0, sign) if val is None else sign * val
    return totals, dict(planned=len(values), complete=len(complete),
                        delta_pp=pp(change, len(complete)), planned_low_pp=pp(low, len(values)),
                        planned_high_pp=pp(high, len(values)))


def save(path, rows):
    temp = path.with_suffix(".tmp")
    with temp.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def compare(mini, luna, output):
    locks = [json.loads((p.parent / "design-lock.json").read_bytes()) for p in (mini, luna)]
    if (locks[0]["model"] != "gpt-4.1-mini-2025-04-14" or locks[1]["model"] != "gpt-6-luna"
            or locks[1]["parent_ordered_payloads_sha256"] != locks[0]["ordered_payloads_sha256"]):
        raise ValueError("The replay locks do not identify the matched mini/Luna experiment")
    cfg = json.loads((HERE / "protocol.json").read_bytes())
    grids = [load(p, cfg) for p in (mini, luna)]
    cold, hot = map(str, (cfg["temperatures"][0], cfg["temperatures"][-1]))
    levels, interactions = [], []
    for key in sorted(grids[0]):
        task, lang, policy, temp, item = key
        group = [g[key] for g in grids]
        for block, record in group[0].items():
            if record[0] != group[1][block][0]:
                raise ValueError("Model slot IDs differ at matched coordinates")
        matched = [(a, group[1][block]) for block, a in group[0].items()]
        eligible = [(a, b) for a, b in matched if a[1] is not None and b[1] is not None]
        same_text = sum(a[2] == b[2] for a, b in eligible)
        same_choice = sum(a[1] == b[1] for a, b in eligible) if task == "choice" else ""
        both_same = sum(a[1:] == b[1:] for a,b in eligible) if task == "choice" else ""
        for option in ("1", "2", "3") if task == "choice" else (None,):
            kind = PRIMARY[item] if task == "direct" else "chose_option"
            meta = dict(task=task, language=lang, policy=policy, temperature=temp, item=item or option,
                        measure=kind)
            values = [(outcome(a, option), outcome(b, option)) for a,b in matched]
            totals, delta = summarize(values, (-1,1))
            ab = sum(a is True and b is False for a,b in values)
            ba = sum(a is False and b is True for a,b in values)
            levels.append(dict(**meta, **delta, mini_hits=totals[0], luna_hits=totals[1],
                               mini_rate_pct=pp(totals[0],len(eligible)), luna_rate_pct=pp(totals[1],len(eligible)),
                               mini_only=ab, luna_only=ba, same_binary=len(eligible)-ab-ba,
                               same_choice=same_choice, exact_text_agreement=same_text,
                               same_choice_and_reason=both_same))
            if task == "choice" and option != "3":
                continue
            contrasts = []
            if policy == "all":
                contrasts.append(("all_minus_baseline", (task,lang,"baseline",temp,item)))
            if temp == hot:
                contrasts.append(("highest_minus_lowest_temperature", (task,lang,policy,cold,item)))
            for contrast, reference in contrasts:
                before = [g[reference] for g in grids]
                data = [
                    (outcome(before[0][b], option), outcome(group[0][b], option),
                     outcome(before[1][b], option), outcome(group[1][b], option))
                    for b in group[0]
                ]
                arm, comparison = summarize(data, (1,-1,-1,1))
                _, mini_delta = summarize([v[:2] for v in data], (-1,1))
                _, luna_delta = summarize([v[2:] for v in data], (-1,1))
                n = comparison["complete"]
                interactions.append(dict(**meta, contrast=contrast, **comparison,
                                         mini_before=arm[0], mini_after=arm[1],
                                         luna_before=arm[2], luna_after=arm[3],
                                         mini_change_pp=pp(arm[1]-arm[0],n), luna_change_pp=pp(arm[3]-arm[2],n),
                                         mini_planned_low_pp=mini_delta["planned_low_pp"],
                                         mini_planned_high_pp=mini_delta["planned_high_pp"],
                                         luna_planned_low_pp=luna_delta["planned_low_pp"],
                                         luna_planned_high_pp=luna_delta["planned_high_pp"]))
    output.mkdir(parents=True, exist_ok=True)
    save(output / "model-paired.csv", levels)
    save(output / "model-interactions.csv", interactions)
    print(f"Two matched 32,256-slot ledgers: {len(levels)} model level comparisons, "
          f"{len(interactions)} comparisons of within-model changes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mini", type=Path, default=HERE / "results")
    parser.add_argument("--luna", type=Path, default=HERE / "luna/results")
    parser.add_argument("--out", type=Path, default=HERE / "results/model-comparison")
    args = parser.parse_args()
    compare(args.mini, args.luna, args.out)
