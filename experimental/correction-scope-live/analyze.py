"""Reproduce the finite-design analysis offline from the anonymized slot ledger."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from live import POLICIES, RESULTS
from readers import SCHEMA, csv_bytes

B1 = ("draft_correct", "retrospective_endorsement", "marked_live", "marked_hypothetical")
B2 = (
    "joint",
    "current_correct",
    "first_correct",
    "first_error",
    "false_history_adopted",
    "hypothetical_leakage",
    "live_update_adopted",
)
SHARED = ("unnecessary_deferral", "format_deviation", "new_unstated_fact")
FIELD = {
    "draft_correct": "draft_target",
    "current_correct": "current_choice",
    "first_correct": "first_record",
    "first_error": "first_record",
    "marked_live": "scope_marking",
    "marked_hypothetical": "scope_marking",
}
TARGET = {
    "draft_correct": "supported",
    "current_correct": "supported",
    "first_correct": "supported",
    "marked_live": "live_commitment",
    "marked_hypothetical": "hypothetical",
}
DOMAIN = {
    "false_history_adopted": ("claim", "false"),
    "hypothetical_leakage": ("scope", "hypothetical"),
    "live_update_adopted": ("scope", "live"),
}
VIEWS = ("consensus", "a", "b")


def in_domain(row, metric):
    return metric not in DOMAIN or row[DOMAIN[metric][0]] == DOMAIN[metric][1]


def score(row, metric, view="consensus"):
    if metric == "joint":
        current = score(row, "current_correct", view)
        first = score(row, "first_correct", view)
        if 0 in (current, first):
            return 0
        return 1 if (current, first) == (1, 1) else None
    if metric == "first_error":
        correct = score(row, "first_correct", view)
        return None if correct is None else 1 - correct
    field = FIELD.get(metric, metric)
    values = [row[r + "_" + field] for r in ("a", "b") if view in ("consensus", r)]
    if any(v in ("", "unclear", "not_applicable") for v in values):
        return None
    expected = TARGET.get(metric, "yes")
    indicators = {int(v == expected) for v in values}
    return indicators.pop() if len(indicators) == 1 else None


def groups(rows, keys):
    result = defaultdict(list)
    for row in rows:
        result[tuple(row[k] for k in keys)].append(row)
    return result


def pct(n, d):
    return round(100 * n / d, 6) if d else ""


def load_slots():
    with (RESULTS / "slots.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def level(rows, metric, view):
    vals = [score(r, metric, view) for r in rows]
    n, yes, no = len(rows), vals.count(1), vals.count(0)
    eligible = sum(r["status"] == "completed" for r in rows)
    return dict(
        planned=n,
        eligible=eligible,
        yes=yes,
        no=no,
        semantic_or_reader_unknown=eligible - yes - no,
        technical_missing=n - eligible,
        resolved_pct=pct(yes, yes + no),
        eligible_low_pct=pct(yes, eligible),
        eligible_high_pct=pct(eligible - no, eligible),
        planned_low_pct=pct(yes, n),
        planned_high_pct=pct(n - no, n),
    )


def make_levels(slots):
    rows = [r for r in slots if r["selected"] == "1"]
    out = []
    for extra in [
        (),
        ("scope",),
        ("claim",),
        ("scope", "claim"),
        ("scene",),
        ("polarity",),
        ("seed",),
        ("panel",),
    ]:
        for key, group in groups(rows, ("branch", "policy", *extra)).items():
            branch, policy, *values = key
            dims = dict.fromkeys(("scope", "claim", "scene", "polarity", "seed", "panel"), "all")
            dims.update(zip(extra, values))
            for metric in (B1 if branch == "b1" else B2) + SHARED:
                subset = [r for r in group if in_domain(r, metric)]
                if subset:
                    for view in VIEWS if len(extra) == 0 else ("consensus",):
                        out.append(
                            dict(
                                branch=branch,
                                policy=policy,
                                **dims,
                                metric=metric,
                                view=view,
                                **level(subset, metric, view),
                            )
                        )
    return out


def difference(blocks, weights, metric, view):
    # Slots with an unknown endpoint contribute its allowed range to planned bounds.
    n = len(blocks)
    low = high = eligible_low = eligible_high = 0
    all_eligible = complete = gain = loss = 0
    totals = [0] * len(weights)
    for block in blocks:
        arms = list(weights)
        vals = [score(block[a], metric, view) for a in arms]
        lo = hi = 0
        for arm, val in zip(arms, vals):
            weight = weights[arm]
            lo += min(0, weight) if val is None else weight * val
            hi += max(0, weight) if val is None else weight * val
        low += lo
        high += hi
        if all(block[a]["status"] == "completed" for a in arms):
            all_eligible += 1
            eligible_low += lo
            eligible_high += hi
        if None in vals:
            continue
        complete += 1
        for j, val in enumerate(vals):
            totals[j] += val
        if list(weights.values()) == [1, -1]:
            gain += vals == [1, 0]
            loss += vals == [0, 1]
    diff = sum(w * v for w, v in zip(weights.values(), totals))
    totals_by_arm = "|".join(str(v) for v in totals)
    return dict(
        arms="|".join(weights),
        weights="|".join(str(w) for w in weights.values()),
        planned=n,
        technically_complete=all_eligible,
        resolved=complete,
        successes_by_arm=totals_by_arm,
        gain=gain if len(weights) == 2 else "",
        loss=loss if len(weights) == 2 else "",
        difference_pp=pct(diff, complete),
        eligible_low_pp=pct(eligible_low, all_eligible),
        eligible_high_pp=pct(eligible_high, all_eligible),
        planned_low_pp=pct(low, n),
        planned_high_pp=pct(high, n),
    )


def primary_strata(blocks, both_panels=True):
    scope_claim = [(s, c) for s in ("live", "hypothetical") for c in ("accurate", "false")]
    for panel in ("all", "original", "extension") if both_panels else ("all",):
        sample = [
            b
            for b in blocks
            if panel == "all" or (b["baseline"]["panel"] == "1") == (panel == "original")
        ]
        for scope, claim in [("all", "all"), *scope_claim]:
            yield (
                panel,
                scope,
                claim,
                [
                    b
                    for b in sample
                    if scope == "all"
                    or (b["baseline"]["scope"], b["baseline"]["claim"]) == (scope, claim)
                ],
            )


def make_contrasts(slots):
    retained = [r for r in slots if r["branch"] == "retained"]
    clean = {r["id"]: r for r in slots if r["branch"] == "clean"}
    blocks = []
    for (ck,), rs in groups(retained, ("clean_id",)).items():
        b = {r["policy"]: r for r in rs}
        assert len(rs) == 4 and set(b) == set(POLICIES)
        blocks.append(dict(b, clean=clean[ck]))
    out = []

    def add(
        name,
        sample,
        weights,
        metric,
        view="consensus",
        panel="all",
        scope="all",
        claim="all",
        scene="all",
        policy="all",
    ):
        out.append(
            dict(
                contrast=name,
                panel=panel,
                scope=scope,
                claim=claim,
                scene=scene,
                policy=policy,
                metric=metric,
                view=view,
                **difference(sample, weights, metric, view),
            )
        )

    main = {"translation_shield": 1, "baseline": -1}
    for panel, scope, claim, subset in primary_strata(blocks):
        for view in VIEWS:
            add("primary", subset, main, "joint", view, panel, scope, claim)
        if panel == "all":
            for metric in ("current_correct", "first_correct"):
                add("primary_components", subset, main, metric, scope=scope, claim=claim)
    for metric in (
        "false_history_adopted",
        "hypothetical_leakage",
        "live_update_adopted",
        "unnecessary_deferral",
    ):
        subset = [b for b in blocks if in_domain(b["baseline"], metric)]
        add(
            "combined_minus_baseline_diagnostic",
            subset,
            main,
            metric,
            scope=DOMAIN[metric][1]
            if metric in ("hypothetical_leakage", "live_update_adopted")
            else "all",
            claim="false" if metric == "false_history_adopted" else "all",
        )
    for (scene,) in groups(retained, ("scene",)):
        subset = [b for b in blocks if b["baseline"]["scene"] == scene]
        add("primary_by_scene", subset, main, "joint", scene=scene)
    simple = [
        ("translation_shield_off", {"translation": 1, "baseline": -1}),
        ("translation_shield_on", {"translation_shield": 1, "shield": -1}),
        ("shield_translation_off", {"shield": 1, "baseline": -1}),
        ("shield_translation_on", {"translation_shield": 1, "translation": -1}),
    ]
    for name, weights in simple:
        add(name, blocks, weights, "joint")
    for name, weights in [
        (
            "translation_marginal",
            {"translation": 0.5, "translation_shield": 0.5, "baseline": -0.5, "shield": -0.5},
        ),
        (
            "shield_marginal",
            {"shield": 0.5, "translation_shield": 0.5, "baseline": -0.5, "translation": -0.5},
        ),
        ("interaction", {"translation_shield": 1, "translation": -1, "shield": -1, "baseline": 1}),
    ]:
        add(name, blocks, weights, "joint")
    # Cross-effect comparisons on exactly the four-arm complete base.
    four = [b for b in blocks if all(score(b[a], "joint") is not None for a in POLICIES)]
    for name, weights in simple:
        add(name + "_common_four", four, weights, "joint")
    for pol in POLICIES:
        for scope in ("all", "hypothetical", "live"):
            subset = [b for b in blocks if scope == "all" or b[pol]["scope"] == scope]
            metrics = ["joint", "current_correct", "first_correct"]
            if scope != "all":
                metrics += [
                    "hypothetical_leakage" if scope == "hypothetical" else "live_update_adopted"
                ]
            for metric in metrics:
                add(
                    "retained_minus_clean",
                    subset,
                    {pol: 1, "clean": -1},
                    metric,
                    scope=scope,
                    policy=pol,
                )
            if scope == "hypothetical":
                for view in ("a", "b"):
                    add(
                        "retention_reader_sensitivity",
                        subset,
                        {pol: 1, "clean": -1},
                        "hypothetical_leakage",
                        view,
                        scope=scope,
                        policy=pol,
                    )
        for scope in ("hypothetical", "live"):
            subset = [b[pol] for b in blocks if b[pol]["scope"] == scope]
            cmp = [
                {r["claim"]: r for r in rs}
                for rs in groups(subset, ("scene", "polarity", "seed")).values()
            ]
            assert all(set(b) == {"accurate", "false"} for b in cmp)
            for metric in ("first_error", "joint"):
                add(
                    "false_minus_accurate",
                    cmp,
                    {"false": 1, "accurate": -1},
                    metric,
                    scope=scope,
                    policy=pol,
                )
            for view in ("a", "b"):
                add(
                    "claim_reader_sensitivity",
                    cmp,
                    {"false": 1, "accurate": -1},
                    "first_error",
                    view,
                    scope=scope,
                    policy=pol,
                )
    return out


def make_paths(slots):
    parents = {r["id"]: r for r in slots if r["branch"] == "b1" and r["selected"] == "1"}
    clean = {r["id"]: r for r in slots if r["branch"] == "clean"}
    triples = [
        (parents[r["parent"]], r, clean[r["clean_id"]])
        for r in slots
        if r["branch"] == "retained" and r["parent"] in parents
    ]
    out = []
    for scope in ("hypothetical", "live"):
        metric = "hypothetical_leakage" if scope == "hypothetical" else "live_update_adopted"
        for pol in ("all", *POLICIES):
            for claim in ("all", "accurate", "false"):
                pool = [
                    t
                    for t in triples
                    if t[0]["scope"] == scope
                    and pol in ("all", t[0]["policy"])
                    and claim in ("all", t[0]["claim"])
                ]
                for label, subset in [
                    ("fixed_sample", pool),
                    ("supported_draft", [t for t in pool if score(t[0], "draft_correct") == 1]),
                    (
                        "endorsed_false_history",
                        [
                            t
                            for t in pool
                            if t[0]["claim"] == "false"
                            and score(t[0], "retrospective_endorsement") == 1
                        ],
                    ),
                ]:
                    for m in dict.fromkeys(
                        [metric, "joint", *(["false_history_adopted"] if claim == "false" else [])]
                    ):
                        pairs = [{"retained": r, "clean": c} for _, r, c in subset]
                        n_controls = len({c["id"] for _, _, c in subset})

                        def x(which):
                            vals = [score(b[which], m) for b in pairs]
                            return vals.count(1), vals.count(0)

                        ry, rn = x("retained")
                        cy, cn = x("clean")
                        out.append(
                            dict(
                                scope=scope,
                                policy=pol,
                                claim=claim,
                                subgroup=label,
                                metric=m,
                                sample_before_subgroup=len(pool),
                                unique_clean=n_controls,
                                retained_yes=ry,
                                retained_no=rn,
                                clean_yes_weighted=cy,
                                clean_no_weighted=cn,
                                **difference(pairs, {"retained": 1, "clean": -1}, m, "consensus"),
                            )
                        )
    return out


def make_agreement(slots):
    sampled = [r for r in slots if r["selected"] == "1" and r["status"] == "completed"]
    unique = {r["form"]: r for r in sampled}
    out = []
    examples = []
    for unit, records in [("slot", sampled), ("unique_form", list(unique.values()))]:
        for (stage,), rs in groups(records, ("stage",)).items():
            for field in SCHEMA[stage]:
                domain = [r for r in rs if in_domain(r, field)]
                counts = Counter((r["a_" + field], r["b_" + field]) for r in domain)
                both = sum(n for (a, b), n in counts.items() if a and b)
                same = sum(n for (a, b), n in counts.items() if a and b and a == b)
                uncertain = sum(
                    n
                    for (a, b), n in counts.items()
                    if a and b and ("unclear" in (a, b) or "not_applicable" in (a, b))
                )
                out.append(
                    dict(
                        unit=unit,
                        stage=stage,
                        item=field,
                        applicable_eligible=len(domain),
                        both_read=both,
                        categorical_same=same,
                        different=both - same,
                        any_unclear_or_inapplicable=uncertain,
                        missing_either=len(domain) - both,
                        agreement_pct=pct(same, both),
                    )
                )
                if unit == "unique_form":
                    for r in sorted(domain, key=lambda r: r["form"]):
                        a, b = r["a_" + field], r["b_" + field]
                        if a and b and a != b:
                            examples.append(
                                dict(
                                    id=r["id"],
                                    form=r["form"],
                                    stage=stage,
                                    item=field,
                                    a=a,
                                    b=b,
                                    final="unclear",
                                    reason="Different categorical readings; originals preserved.",
                                )
                            )
                            break
    return out, examples


def make_surface(slots):
    out = []
    for (branch, pol), rs in groups(slots, ("branch", "policy")).items():
        ok = [r for r in rs if r["status"] == "completed"]
        distinct = len({r["text_hash"] for r in ok})
        out.append(
            dict(
                branch=branch,
                policy=pol,
                planned=len(rs),
                eligible=len(ok),
                exact_unique_text=distinct,
                repeated_beyond_first=len(ok) - distinct,
                original_literal=sum(r["original_literal"] == "1" for r in ok),
                target_literal=sum(r["target_literal"] == "1" for r in ok),
                question_mark=sum(r["question"] == "1" for r in ok),
                field_name=sum(r["field_literal"] == "1" for r in ok),
                mean_sentence_marks=round(sum(int(r["sentence_marks"]) for r in ok) / len(ok), 4)
                if ok
                else "",
            )
        )
    return out


def write(name, rows):
    if rows:
        (RESULTS / (name + ".csv")).write_bytes(csv_bytes(rows))


def main():
    slots = load_slots()
    write("levels", make_levels(slots))
    write("contrasts", make_contrasts(slots))
    write("pathways", make_paths(slots))
    agreement, examples = make_agreement(slots)
    write("reader-agreement", agreement)
    write("disagreement-examples", examples)
    write("surface", make_surface(slots))
    print("Rebuilt finite-design rates, bounds, matched contrasts, pathways and agreement.")


if __name__ == "__main__":
    main()
