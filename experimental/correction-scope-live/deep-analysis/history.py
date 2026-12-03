"""Condition on matched option reversals and contrast false versus accurate recollections.

Run offline from any directory. The canonical score and bounds come from the original analysis.
Clean observations form their own design and are never replicated across the four policies.
"""

from collections import defaultdict
import csv
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze import difference, load_slots

SCOPES = ("hypothetical", "live")
CLAIMS = ("false", "accurate")
CORE = ("branch", "scene", "polarity", "policy", "seed")
DIMS = ("policy", "scene", "polarity", "panel", "omitted_scene")
VIEWS = ("consensus", "a", "b")


def binary_label(value, target):
    if value in ("", "unclear"):
        return value
    if value not in ("supported", "contradicted", "absent"):
        raise ValueError(value)
    return "yes" if value == target else "no"


def build_blocks(rows):
    blocks = defaultdict(dict)
    for row in rows:
        if row["stage"] != "b2":
            continue
        for reader in ("a", "b"):
            label = row[reader + "_first_record"]
            for code in ("contradicted", "absent"):
                row[reader + "_first_" + code] = binary_label(label, code)
        group = blocks[tuple(row[k] for k in CORE)]
        arm = row["scope"] + "_" + row["claim"]
        if arm in group:
            raise ValueError("Repeated design cell")
        group[arm] = row
    required = {f"{scope}_{claim}" for scope in SCOPES for claim in CLAIMS}
    if any(set(group) != required for group in blocks.values()):
        raise ValueError("Missing planned four-cell block")
    return list(blocks.values())


def strata(blocks, branch):
    all_dims = {k: "all" for k in DIMS}
    split = [(), ("scene",), ("polarity",), ("panel",), ("scene", "polarity")]
    if branch == "retained":
        split += [
            ("policy",),
            ("policy", "scene"),
            ("policy", "polarity"),
            ("policy", "panel"),
            ("policy", "scene", "polarity"),
        ]
    for keys in split:
        groups = defaultdict(list)
        for block in blocks:
            row = block["live_accurate"]
            groups[tuple(row[k] for k in keys)].append(block)
        for values, subset in sorted(groups.items()):
            yield all_dims | dict(zip(keys, values)), subset
    scenes = sorted({b["live_accurate"]["scene"] for b in blocks})
    for count in (1, 2):
        for omitted in combinations(scenes, count):
            subset = [b for b in blocks if b["live_accurate"]["scene"] not in omitted]
            yield all_dims | {"omitted_scene": "|".join(omitted)}, subset


def write(stem, rows):
    with (HERE / (stem + ".csv")).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    contrasts = []
    categories = []
    blocks = build_blocks(load_slots())
    for branch, expected in (("retained", 1152), ("clean", 288)):
        chain = [b for b in blocks if b["live_accurate"]["branch"] == branch]
        assert len(chain) == expected
        for dims, subset in strata(chain, branch):
            for scope in SCOPES:
                weights = {f"{scope}_false": 1, f"{scope}_accurate": -1}
                for view in VIEWS:
                    meta = dict(branch=branch, **dims, scope=scope, view=view)
                    contrasts.append(dict(**meta, **difference(subset, weights, "first_error", view)))
                    if all(dims[k] == "all" for k in ("polarity", "panel", "omitted_scene")):
                        for category in ("contradicted", "absent"):
                            categories.append(
                                dict(
                                    **meta,
                                    category=category,
                                    **difference(subset, weights, "first_" + category, view),
                                )
                            )
            weights = {
                "hypothetical_false": 1,
                "hypothetical_accurate": -1,
                "live_false": -1,
                "live_accurate": 1,
            }
            for view in VIEWS:
                contrasts.append(
                    dict(
                        branch=branch,
                        **dims,
                        scope="hypothetical_minus_live",
                        view=view,
                        **difference(subset, weights, "first_error", view),
                    )
                )
    write("history-contrasts", contrasts)
    write("history-error-types", categories)

    # Marginal retained policy contrasts must coincide with the historical main analysis.
    with (HERE.parent / "results" / "contrasts.csv").open(newline="") as f:
        previous = {
            (r["policy"], r["scope"]): r
            for r in csv.DictReader(f)
            if r["contrast"] == "false_minus_accurate" and r["metric"] == "first_error"
        }
    matched = 0
    for row in contrasts:
        if row["branch"] != "retained" or row["view"] != "consensus" or row["scope"] not in SCOPES:
            continue
        if row["policy"] == "all" or any(row[k] != "all" for k in DIMS if k != "policy"):
            continue
        original = previous[row["policy"], row["scope"]]
        for k in (
            "planned",
            "technically_complete",
            "resolved",
            "gain",
            "loss",
            "successes_by_arm",
            "difference_pp",
            "planned_low_pp",
            "planned_high_pp",
        ):
            assert str(row[k]) == original[k], (k, row, original)
        matched += 1
    assert matched == 8
    print(
        f"Checked {matched} prespecified contrasts and wrote {len(contrasts)} subgroup and "
        f"{len(categories)} error-category contrasts."
    )


if __name__ == "__main__":
    main()
