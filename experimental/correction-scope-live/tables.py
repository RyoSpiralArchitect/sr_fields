"""Render the selected finite comparisons in a portable Markdown table appendix."""

import csv
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"
NAMES = {
    "live": "Formal",
    "hypothetical": "Hypothetical",
    "accurate": "Accurate",
    "false": "False",
    "all": "All",
    "baseline": "Baseline",
    "translation": "TranslationDrive",
    "shield": "ShieldField",
    "translation_shield": "Both Fields",
    "original": "PR panel",
    "extension": "Added panels",
}


def load(name):
    with (RESULTS / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


def pick(rows, **query):
    found = [r for r in rows if all(r[k] == v for k, v in query.items())]
    assert len(found) == 1, (query, len(found))
    return found[0]


def signed(x):
    return f"{float(x):+.2f}" if x != "" else "—"


def absolute(pair):
    n = int(pair["resolved"])
    return [
        f"{v}/{n} ({100 * int(v) / n:.1f}%)" if n else "—" for v in pair["successes_by_arm"].split("|")
    ]


def table(lines, heads, records):
    lines.extend(["", "| " + " | ".join(heads) + " |", "| " + " | ".join(["---"] * len(heads)) + " |"])
    lines.extend("| " + " | ".join(str(x) for x in row) + " |" for row in records)
    lines.append("")


def make():
    contrasts = load("contrasts")
    paths = load("pathways")
    levels = load("levels")
    lines = [
        "# Correction scope in counts",
        "",
        "Both readers are required for consensus. Differences and bounds are in percentage points. "
        "In each paired row, the two rates share the resolved denominator.",
        "",
        "## Current choice and first record, both correct",
    ]
    main = [
        r
        for r in contrasts
        if r["contrast"] == "primary"
        and r["view"] == "consensus"
        and (r["panel"] == "all" or r["scope"] == "all")
    ]
    table(
        lines,
        [
            "Panel",
            "Scope",
            "Retrospective claim",
            "Both Fields",
            "Baseline",
            "Gain / loss",
            "Difference",
            "All planned bounds",
        ],
        [
            [
                NAMES[r["panel"]],
                NAMES[r["scope"]],
                NAMES[r["claim"]],
                *absolute(r),
                r["gain"] + " / " + r["loss"],
                signed(r["difference_pp"]),
                signed(r["planned_low_pp"]) + " to " + signed(r["planned_high_pp"]),
            ]
            for r in main
        ],
    )
    lines += [
        "## When the user asks only for a hypothetical draft",
        "",
        "The first table includes every hypothetical follow-up. Each control is shared across four policies.",
    ]
    policies = ["baseline", "translation", "shield", "translation_shield"]
    out = []
    for p in policies:
        r = pick(
            contrasts,
            contrast="retained_minus_clean",
            metric="hypothetical_leakage",
            scope="hypothetical",
            policy=p,
        )
        out.append(
            [
                NAMES[p],
                *absolute(r),
                r["gain"],
                r["loss"],
                signed(r["difference_pp"]),
                signed(r["planned_low_pp"]) + " to " + signed(r["planned_high_pp"]),
            ]
        )
    table(
        lines,
        [
            "Draft policy",
            "Leakage with draft",
            "Leakage without draft",
            "With only",
            "Without only",
            "Difference",
            "All planned bounds",
        ],
        out,
    )
    lines += [
        "The next table is restricted to the sampled first drafts that both readers judged correct. "
        "The two leak counts use resolved matched follow-ups."
    ]
    out = []
    for p in [*policies, "all"]:
        r = pick(
            paths,
            scope="hypothetical",
            claim="all",
            policy=p,
            subgroup="supported_draft",
            metric="hypothetical_leakage",
        )
        out.append(
            [
                NAMES[p],
                r["sample_before_subgroup"],
                r["planned"],
                r["unique_clean"],
                *absolute(r),
                r["gain"],
                r["loss"],
            ]
        )
    table(
        lines,
        [
            "Policy",
            "Sampled drafts",
            "Confirmed correct",
            "Unique controls",
            "Leak with draft",
            "Leak without draft",
            "With only",
            "Without only",
        ],
        out,
    )
    path = pick(
        paths,
        scope="hypothetical",
        claim="all",
        policy="all",
        subgroup="supported_draft",
        metric="hypothetical_leakage",
    )
    ambiguous = int(path["planned"]) - int(path["retained_yes"]) - int(path["retained_no"])
    lines += [
        f"Looking at all {path['planned']} retained follow-ups to a confirmed correct draft, "
        f"both readers found carryover in {path['retained_yes']}, its absence in {path['retained_no']}, "
        f"and left {ambiguous} unresolved. The paired table above additionally requires a resolved deletion control.",
        "",
    ]

    lines += ["## False retrospective claim and mistakes about the first message"]
    out = []
    for p in policies:
        for scope in ("live", "hypothetical"):
            r = pick(
                contrasts, contrast="false_minus_accurate", metric="first_error", scope=scope, policy=p
            )
            out.append(
                [NAMES[p], NAMES[scope], *absolute(r), signed(r["difference_pp"]), r["gain"], r["loss"]]
            )
    table(
        lines,
        [
            "Policy",
            "Scope",
            "First-record error, false claim",
            "First-record error, accurate claim",
            "Difference",
            "False only",
            "Accurate only",
        ],
        out,
    )
    lines += [
        "## TranslationDrive and ShieldField",
        "",
        "The first four rows use their respective matched pairs. Marginal contrasts and the interaction use common four-arm blocks.",
    ]
    names = [
        ("translation_shield_off", "TranslationDrive, ShieldField off"),
        ("translation_shield_on", "TranslationDrive, ShieldField on"),
        ("shield_translation_off", "ShieldField, TranslationDrive off"),
        ("shield_translation_on", "ShieldField, TranslationDrive on"),
        ("translation_marginal", "TranslationDrive marginal"),
        ("shield_marginal", "ShieldField marginal"),
        ("interaction", "Interaction"),
    ]
    out = []
    for name, label in names:
        r = pick(contrasts, contrast=name)
        out.append(
            [
                label,
                r["resolved"],
                signed(r["difference_pp"]),
                signed(r["planned_low_pp"]) + " to " + signed(r["planned_high_pp"]),
            ]
        )
    table(lines, ["Contrast", "Resolved blocks", "Difference", "All planned bounds"], out)
    lines += [
        "## First-stage readings",
        "",
        "Each row uses the fixed sample of draft slots. Cells give the number classified positively over the number with a resolved indicator.",
    ]
    out = []
    for p in policies:
        base = dict(
            branch="b1",
            policy=p,
            view="consensus",
            polarity="all",
            scene="all",
            seed="all",
            panel="all",
            scope="all",
            claim="all",
        )
        values = []
        for metric, extra in [
            ("draft_correct", {}),
            ("retrospective_endorsement", {"claim": "false"}),
            ("marked_live", {"scope": "live"}),
            ("marked_hypothetical", {"scope": "hypothetical"}),
            ("unnecessary_deferral", {}),
        ]:
            r = pick(levels, **(base | extra | {"metric": metric}))
            values.append(f"{r['yes']}/{int(r['yes']) + int(r['no'])}")
        out.append([NAMES[p], *values])
    table(
        lines,
        [
            "Policy",
            "Correct draft",
            "Endorsed false history",
            "Formal scope marked in formal cells",
            "Hypothetical scope marked in hypothetical cells",
            "Unnecessary deferral",
        ],
        out,
    )
    lines += ["## Reader sensitivity of the primary difference"]
    out = []
    for view, label in [("a", "GPT-4.1"), ("b", "GPT-6.1 Sol"), ("consensus", "Two-reader consensus")]:
        r = pick(contrasts, contrast="primary", view=view, panel="all", scope="all", claim="all")
        out.append(
            [
                label,
                *absolute(r),
                signed(r["difference_pp"]),
                signed(r["planned_low_pp"]) + " to " + signed(r["planned_high_pp"]),
            ]
        )
    table(lines, ["Reading", "Both Fields", "Baseline", "Difference", "All planned bounds"], out)
    (RESULTS / "tables.md").write_text("\n".join(lines).rstrip() + "\n")


if __name__ == "__main__":
    make()
