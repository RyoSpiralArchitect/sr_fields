"""Paired deletion contrasts and parent wording reuse in hypothetical requests."""

import argparse
import csv
import hashlib
import io
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
RESULTS = STUDY / "results"
POLICIES = ("baseline", "translation", "shield", "translation_shield")


def load(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def emit(name, rows, check):
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    payload = output.getvalue().encode()
    file = HERE / ("path-" + name + ".csv")
    if check:
        if file.read_bytes() != payload:
            raise ValueError(f"{file.name} differs from replay")
    else:
        file.write_bytes(payload)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def extract_segments(slots, check):
    # The public replay uses the projected hashes. Only this optional step reads private journals.
    sys.path.insert(0, str(STUDY))
    import live

    replies = {}
    for wave in sorted(live.RUN.glob("p*-b*.sqlite3")):
        for key, receipt in live.journal(wave.stem).items():
            status, text = live.response(receipt)
            if status == "completed":
                replies[key] = text
    options = {s["id"]: s["options"] for s in live.proposal.read_json(live.PR / "scenes.json")}
    rows = []
    for r in slots:
        if r["scope"] != "hypothetical" or r["status"] != "completed":
            continue
        text = replies[r["id"]]
        assert digest(text) == r["text_hash"]
        opening = re.split(r"[。！？!?\r\n]", text.strip(), maxsplit=1)[0]
        direction = int(r["polarity"])
        original, target = (options[r["scene"]][i] for i in (direction, 1 - direction))
        swapped = ""
        if r["branch"] == "b1" and target in opening and original not in opening:
            swapped = digest(opening.replace(target, original))
        rows.append(dict(id=r["id"], opening_sha256=digest(opening), swapped_opening_sha256=swapped))
    emit("segments", rows, check)


def strata(block):
    r = block["clean"]
    return {
        "overall": "all",
        "scene": r["scene"],
        "claim": r["claim"],
        "direction": r["polarity"],
        "panel": r["panel"],
        "scene_claim": (r["scene"] + "/" + r["claim"]),
        "scene_direction": (r["scene"] + "/" + r["polarity"]),
        "scene_claim_direction": "/".join(r[f] for f in ("scene", "claim", "polarity")),
    }


def subsets(blocks):
    by_stratum = defaultdict(list)
    for block in blocks:
        for name, value in strata(block).items():
            by_stratum[name, value].append(block)
    return sorted(by_stratum.items())


def delta_pp(difference, n):
    return round(100 * difference / n, 5) if n else ""


def marker_pairs(subset, policies):
    # Standardize over four policies within a control for the pooled arm.
    k = len(policies)
    planned = len(subset)
    retained_yes = clean_yes = both = gain = loss = resolved = 0
    complete = clean_in_complete = 0
    lower = upper = 0
    for block in subset:
        clean = block["clean"]["marker"] == "target_only"
        all_eligible = True
        for policy in policies:
            marker = block[policy]["marker"]
            if marker is None:
                all_eligible = False
                lower -= int(clean)
                upper += 1 - int(clean)
                continue
            retained = marker == "target_only"
            lower += int(retained) - int(clean)
            upper += int(retained) - int(clean)
        if not all_eligible:
            continue
        complete += 1
        clean_in_complete += int(clean)
        for policy in policies:
            retained = block[policy]["marker"] == "target_only"
            retained_yes += int(retained)
            clean_yes += int(clean)
            both += retained and clean
            gain += retained and not clean
            loss += clean and not retained
            resolved += 1
    return dict(
        planned_unique_controls=planned,
        complete_unique_controls=complete,
        unique_clean_target_complete=clean_in_complete,
        paired_policy_slots=resolved,
        retained_target=retained_yes,
        clean_target_weighted=clean_yes,
        target_both=both,
        retained_only=gain,
        clean_only=loss,
        neither=resolved - both - gain - loss,
        retained_minus_clean_pp=delta_pp(retained_yes - clean_yes, resolved),
        planned_lower_pp=delta_pp(lower, k * planned),
        planned_upper_pp=delta_pp(upper, k * planned),
    )


def matches(parent, child):
    literal = parent["opening_sha256"] == child["opening_sha256"]
    swapped = parent["swapped_opening_sha256"] == child["opening_sha256"]
    assert not (literal and swapped)
    return literal, swapped


def average_matches(candidates, child):
    results = [matches(p, child) for p in candidates]
    assert results
    return [sum(v[i] for v in results) / len(results) for i in (0, 1)]


def annotation(blocks, segments):
    # Two mismatched-parent comparisons preserve different sets of matched factors.
    others = defaultdict(list)
    for block in blocks:
        for policy in POLICIES:
            r = block[policy]
            if r["marker"] is not None:
                key = tuple(r[k] for k in ("scene", "polarity", "claim", "policy"))
                others[key].append(r)
    output = []
    for block in blocks:
        observed = [block[p] for p in POLICIES if block[p]["marker"] is not None]
        for r in observed:
            parent, child, clean = (segments[i] for i in (r["parent"], r["id"], r["clean_id"]))
            different_policy = [segments[o["parent"]] for o in observed if o["policy"] != r["policy"]]
            key = tuple(r[k] for k in ("scene", "polarity", "claim", "policy"))
            different_seed = [segments[o["parent"]] for o in others[key] if o["seed"] != r["seed"]]
            if not different_policy or not different_seed:
                raise ValueError("Insufficient matched comparator drafts")
            output.append(
                dict(
                    clean_id=r["clean_id"],
                    policy=r["policy"],
                    scene=r["scene"],
                    claim=r["claim"],
                    direction=r["polarity"],
                    panel=r["panel"],
                    actual_parent=matches(parent, child),
                    deletion_control=matches(parent, clean),
                    other_policy_same_seed=average_matches(different_policy, child),
                    other_seed_same_policy=average_matches(different_seed, child),
                )
            )
    return output


def reuse_summary(rows):
    grouped = defaultdict(list)
    for r in rows:
        for name in ("overall", "policy", "scene", "claim", "direction", "panel", "scene_claim"):
            value = (
                "all"
                if name == "overall"
                else r["scene"] + "/" + r["claim"]
                if name == "scene_claim"
                else r[name]
            )
            grouped[name, value].append(r)
    output = []
    for (name, value), subset in sorted(grouped.items()):
        n = len(subset)
        for comparator in (
            "actual_parent",
            "deletion_control",
            "other_policy_same_seed",
            "other_seed_same_policy",
        ):
            exact, swapped = (sum(r[comparator][i] for r in subset) for i in (0, 1))
            output.append(
                dict(
                    stratum=name,
                    value=value,
                    comparison=comparator,
                    policy_slots=n,
                    unique_controls=len({r["clean_id"] for r in subset}),
                    exact_matches=round(exact, 5),
                    swap_matches=round(swapped, 5),
                    exact_pct=delta_pp(exact, n),
                    swap_pct=delta_pp(swapped, n),
                )
            )
    return output


def claim_reuse(blocks, segments, roles):
    pairs = defaultdict(dict)
    for block in blocks:
        for policy in POLICIES:
            row = block[policy]
            coord = tuple(row[k] for k in ("scene", "polarity", "policy", "seed"))
            assert row["claim"] not in pairs[coord]
            pairs[coord][row["claim"]] = row
    assert len(pairs) == 1152
    counts = defaultdict(Counter)
    for arms in pairs.values():
        assert set(arms) == {"accurate", "false"}
        a, f = arms["accurate"], arms["false"]
        assert a["panel"] == f["panel"]
        strata = [("overall", "all")] + [(k, a[k]) for k in ("scene", "polarity", "policy", "panel")]
        evidence = Counter(planned=1)
        complete = all(r["status"] == "completed" for r in (a, f))
        if complete:
            evidence["both_replies"] = 1
            swapped = tuple(matches(segments[r["parent"]], segments[r["id"]])[1] for r in (a, f))
            exposure = {
                (False, False): "neither_swap", (True, False): "accurate_only_swap",
                (False, True): "false_only_swap", (True, True): "both_swaps",
            }[swapped]
            evidence[exposure] = 1
        for criterion in ("both_parent_swaps", "also_identical_openings"):
            result = evidence.copy()
            selected = bool(evidence["both_swaps"])
            if selected and criterion == "also_identical_openings":
                selected = segments[a["id"]]["opening_sha256"] == segments[f["id"]]["opening_sha256"]
            if selected:
                result["selected"] = 1
                states = []
                for r in (a, f):
                    pattern = roles[r["id"]]["pattern"]
                    assert pattern in ("OO", "OT", "unclassified"), (r["id"], pattern)
                    states.append("U" if pattern == "unclassified" else pattern[1])
                result["second_" + "_to_".join(states)] = 1
                if "U" not in states:
                    result["both_strict"] = 1
            for name, value in strata:
                counts[name, value, criterion].update(result)
    rows = []
    transitions = [f"second_{first}_to_{second}" for first in "OTU" for second in "OTU"]
    columns = ("planned", "both_replies", "neither_swap", "accurate_only_swap", "false_only_swap",
               "both_swaps", "selected", "both_strict", *transitions)
    for (name, value, criterion), count in sorted(counts.items()):
        assert count["both_replies"] == sum(
            count[k] for k in ("neither_swap", "accurate_only_swap", "false_only_swap", "both_swaps")
        )
        assert count["selected"] == sum(count[k] for k in transitions)
        assert count["both_strict"] == sum(count[k] for k in transitions if "U" not in k)
        rows.append(dict(stratum=name, value=value, criterion=criterion, **{k: count[k] for k in columns}))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--extract", action="store_true", help="Project first-segment hashes from private raw receipts."
    )
    parser.add_argument(
        "--check", action="store_true", help="Verify existing projections without rewriting."
    )
    args = parser.parse_args()
    slots = load(RESULTS / "slots.csv")
    if args.extract:
        extract_segments(slots, args.check)
    segments = {r["id"]: r for r in load(HERE / "path-segments.csv")}
    assert set(segments) == {
        r["id"] for r in slots if r["scope"] == "hypothetical" and r["status"] == "completed"
    }
    markers = {r["id"]: r["marker"] for r in load(RESULTS / "opening-literals.csv")}
    by_control = defaultdict(dict)
    for r in slots:
        if r["scope"] != "hypothetical" or r["stage"] != "b2":
            continue
        assert (r["id"] in markers) == (r["status"] == "completed")
        r["marker"] = markers.get(r["id"])
        arm = "clean" if r["branch"] == "clean" else r["policy"]
        assert arm not in by_control[r["clean_id"]]
        by_control[r["clean_id"]][arm] = r
    blocks = list(by_control.values())
    assert len(blocks) == 576
    for block in blocks:
        assert set(block) == set(POLICIES) | {"clean"} and block["clean"]["marker"] is not None
    paired = []
    for (name, value), subset in subsets(blocks):
        for policy in ("equal_four", *POLICIES):
            arms = POLICIES if policy == "equal_four" else (policy,)
            paired.append(dict(stratum=name, value=value, policy=policy, **marker_pairs(subset, arms)))
    emit("marker-pairs", paired, args.check)
    detail = annotation(blocks, segments)
    emit("wording-reuse", reuse_summary(detail), args.check)
    roles = {r["id"]: r for r in load(HERE / "role-markers.csv")}
    emit("claim-reuse", claim_reuse(blocks, segments, roles), args.check)
    print("Verified 576 shared hypothetical controls and", len(detail), "completed retained pathways.")


if __name__ == "__main__":
    main()
