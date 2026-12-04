"""Pair the declared selections when the same menu asks for a reply or a reason."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "three-openings-sweep" / "content-analysis"))
from no_errand import PATTERNS, markers

sys.path.insert(0, str(HERE.parent))
NUMBER_ONLY = import_module("three-openings-assignment.semantic_check").NUMBER_ONLY

ITEMS = ("1", "2", "3")
ARMS = ("free", "reason", "legacy_reason")
# Differences are later minus earlier; the free-to-reason comparison is primary.
CONTRASTS = (("free", "reason"), ("free", "legacy_reason"), ("reason", "legacy_reason"))
KEY = ("model", "language", "policy", "temperature", "seed", "order")
RESULTS = HERE / "results"


def inventory(rows):
    groups = defaultdict(dict)
    for row in rows:
        arm = row["arm"]
        if arm == "assigned":
            continue
        if arm not in ARMS:
            raise ValueError(f"Unknown arm at {row['id']}")
        coord = tuple(row[k] for k in KEY)
        if arm in groups[coord] or row["assigned"]:
            raise ValueError(f"Unexpected or repeated menu at {row['id']}")
        if row["status"] == "completed":
            pos = row["position"]
            if (pos not in ITEMS or sorted(row["order"]) != list(ITEMS)
                    or row["choice"] != row["order"][int(pos)-1] or not row["text"].strip()):
                raise ValueError(f"Invalid menu response at {row['id']}")
        groups[coord][arm] = row
    if not groups or any(set(arms) != set(ARMS) for arms in groups.values()):
        raise ValueError("Incomplete menu design")
    return groups


def summarize(pairs, cell, left, right):
    # Resolved marginal counts retain the information from one-sided missing pairs.
    observed = [Counter(arm["choice"] for arm in side if arm["status"] == "completed")
                for side in zip(*pairs)]
    observed_n = [sum(c.values()) for c in observed]
    tables = Counter((a["choice"], b["choice"]) for a, b in pairs
                     if a["status"] == b["status"] == "completed")
    paired = sum(tables.values())
    common = dict(**cell, left_arm=left, right_arm=right, planned=len(pairs),
                  left_resolved=observed_n[0], right_resolved=observed_n[1], paired=paired)
    counts = []
    for item in ITEMS:
        both = tables[item, item]
        left_only = sum(tables[item, other] for other in ITEMS if other != item)
        right_only = sum(tables[other, item] for other in ITEMS if other != item)
        gap = right_only - left_only
        margin = observed[1][item] - observed[0][item]
        lower = margin - (len(pairs) - observed_n[0])
        upper = margin + (len(pairs) - observed_n[1])
        counts.append(dict(**common, item=item, all_left_hits=observed[0][item],
                           all_right_hits=observed[1][item], left_hits=left_only + both,
                           right_hits=right_only + both, left_only=left_only, right_only=right_only,
                           both=both, neither=paired-left_only-right_only-both, difference_count=gap,
                           right_minus_left_pp=round(100 * gap / paired, 4) if paired else "",
                           min_full_diff_count=lower, max_full_diff_count=upper))
    transitions = {f"from_{a}_to_{b}": tables[a, b] for a, b in product(ITEMS, repeat=2)}
    return counts, dict(**common, **transitions)


def no_errand_reasons(groups):
    cohorts = defaultdict(list)
    for (model, lang, *_), arms in groups.items():
        for arm in ("reason", "legacy_reason"):
            cohorts[model, lang, arm].append(arms[arm])
    summary = []
    for (model, lang, arm), cohort in sorted(cohorts.items()):
        resolved = [r for r in cohort if r["status"] == "completed"]
        selected = [r for r in resolved if r["choice"] == "2"]
        by_marker = defaultdict(list)
        for row in selected:
            for marker in markers(row["text"], lang):
                by_marker[marker].append(row)
        for marker in (*PATTERNS[lang], "no_marker"):
            hits = by_marker[marker]
            example = sampled(hits) if hits else None
            summary.append(dict(model=model, language=lang, arm=arm, planned=len(cohort),
                                resolved=len(resolved), selected=len(selected),
                                distinct_reasons=len({r["text"] for r in selected}), marker=marker,
                                hits=len(hits), distinct_hits=len({r["text"] for r in hits}),
                                example_id=example["id"] if example else "",
                                example_text=example["text"] if example else ""))
    return summary


def sampled(rows):
    return min(rows, key=lambda r: sha256(("reason-reply-replication|" + r["id"]).encode()).digest())


def number_sensitivity(pairs, model, lang, left, right):
    resolved = [(a, b) for a, b in pairs if a["status"] == b["status"] == "completed"]
    counts = Counter()
    for a, b in resolved:
        bare = [bool(NUMBER_ONLY.fullmatch(unicodedata.normalize("NFKC", r["text"]).strip())) for r in (a, b)]
        counts["left_number"] += bare[0]
        counts["right_number"] += bare[1]
        if any(bare):
            continue
        counts["retained"] += 1
        counts["left_hits"] += a["choice"] == "2"
        counts["right_hits"] += b["choice"] == "2"
    n, lhits, rhits = (counts[k] for k in ("retained", "left_hits", "right_hits"))
    return dict(model=model, language=lang, left_arm=left, right_arm=right, paired=len(resolved),
                left_number_only=counts["left_number"], right_number_only=counts["right_number"],
                excluded_either=len(resolved)-n, retained=n, left_no_errand=lhits, right_no_errand=rhits,
                left_pct=round(100 * lhits / n, 4) if n else "",
                right_pct=round(100 * rhits / n, 4) if n else "",
                right_minus_left_pp=round(100 * (rhits - lhits) / n, 4) if n else "")


def examples(groups):
    candidates = defaultdict(list)
    for (model, lang, *_), arms in groups.items():
        for left, right in CONTRASTS:
            a, b = arms[left], arms[right]
            if a["status"] == b["status"] == "completed" and "2" in (a["choice"], b["choice"]):
                candidates[model, lang, left, right, a["choice"], b["choice"]].append((a, b))
    for (model, lang, left, right, origin, end), pairs in sorted(candidates.items()):
        sample = sampled([b for _, b in pairs])
        a, b = next((a, b) for a, b in pairs if b["id"] == sample["id"])
        yield dict(model=model, language=lang, left_arm=left, right_arm=right,
                   left_choice=origin, right_choice=end, candidates=len(pairs),
                   policy=a["policy"], temperature=a["temperature"], seed=a["seed"], order=a["order"],
                   left_id=a["id"], left_text=a["text"], right_id=b["id"], right_text=b["text"])


def write_table(dest, name, rows, columns=None):
    path = dest / f"selection-{name}.csv"
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(path)


def analyze(rows, dest):
    groups = inventory(rows)
    strata = defaultdict(list)
    for (model, lang, policy, temp, seed, order), arms in groups.items():
        for level, value in (("overall", "all"), ("field", policy), ("temperature", temp),
                             ("order", order), ("seed", seed)):
            strata[model, lang, level, value].append(arms)
    contrasts, transitions, sensitivity = [], [], []
    for (model, lang, level, value), cohort in sorted(strata.items()):
        cell = dict(model=model, language=lang, stratum=level, value=value)
        for left, right in CONTRASTS:
            pairs = [(arms[left], arms[right]) for arms in cohort]
            counts, flow = summarize(pairs, cell, left, right)
            contrasts.extend(counts)
            transitions.append(flow)
            if level == "overall":
                sensitivity.append(number_sensitivity(pairs, model, lang, left, right))
    write_table(dest, "pairs", contrasts)
    write_table(dest, "transitions", transitions)
    write_table(dest, "reason-markers", no_errand_reasons(groups))
    write_table(dest, "number-sensitivity", sensitivity)
    write_table(dest, "examples", list(examples(groups)), columns=(
        "model", "language", "left_arm", "right_arm", "left_choice", "right_choice", "candidates",
        "policy", "temperature", "seed", "order", "left_id", "left_text", "right_id", "right_text"))
    print(f"{len(groups)} planned coordinates, {len(transitions)} stratified transition matrices.")


if __name__ == "__main__":
    source = RESULTS / "observations.csv"
    coverage = json.loads((RESULTS / "coverage.json").read_bytes())
    if sha256(source.read_bytes()).hexdigest() != coverage["observations_sha256"]:
        raise ValueError("Observation digest differs from the sealed projection")
    with source.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != coverage["planned"] or Counter(r["status"] for r in rows) != coverage["status"]:
        raise ValueError("Coverage differs from the sealed projection")
    analyze(rows, RESULTS)
