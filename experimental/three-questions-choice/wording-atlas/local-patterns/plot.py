"""Plot the rare scene choices and the recurring complete English reason."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

OUT = Path(__file__).resolve().parent / "results"


def read(name):
    with (OUT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    studies = ("initial", "lines", "clauses")
    orders = ("123", "132", "213", "231", "312", "321")
    counts = {
        (r["study"], r["order"]): r
        for r in read("rare-orders.csv")
        if r["language"] == "en"
    }
    changes = {(r["study"], r["category"]): r for r in read("exact-changes.csv")}
    plt.rcParams.update(
        {"svg.fonttype": "none", "svg.hashsalt": "three-choice-local-1"}
    )
    ink = "#193e47"
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(13.2, 5.75), gridspec_kw={"width_ratios": [1, 1.08]}
    )
    fig.subplots_adjust(left=0.12, right=0.976, top=0.70, bottom=0.24, wspace=0.40)
    fig.text(
        0.035,
        0.915,
        "Two details hidden in the English averages",
        weight="bold",
        fontsize=23,
        color=ink,
    )
    fig.text(
        0.036,
        0.84,
        "Ten scene choices in 17,664 replies. One exact story explanation repeated in 1,928 replies.",
        fontsize=12,
        color=ink,
    )
    labels = ("Initial", "Card lines", "Subclauses")
    grid = [[int(counts[s, o]["scene"]) for o in orders] for s in studies]
    left.imshow(
        grid,
        aspect="auto",
        vmin=0,
        vmax=4,
        cmap=LinearSegmentedColormap.from_list(
            "scenes", ["#f1f3ee", "#a5cfbe", "#1b6d70"]
        ),
    )
    for i, line in enumerate(grid):
        for j, n in enumerate(line):
            left.text(
                j,
                i,
                str(n),
                ha="center",
                va="center",
                fontsize=14,
                color="white" if n >= 3 else ink,
            )
    left.set_title(
        "Replies selecting “What was there?”",
        loc="left",
        color=ink,
        weight="bold",
        pad=13,
        fontsize=12,
    )
    left.set_xticks(range(6), orders)
    left.set_xlabel(
        "Menu order  ·  1 = scene, 2 = story, 3 = word", fontsize=10, labelpad=9
    )
    left.set_yticks(
        range(3),
        [
            f"{label}\n{counts[s, orders[0]]['n']} / order"
            for s, label in zip(studies, labels)
        ],
        fontsize=9,
    )
    left.tick_params(length=0)
    right.axvline(0, color="#888f88", lw=1)
    colors = ("#a0532c", "#167577")
    for offset, kind, lab, color in zip(
        (-0.13, 0.13),
        ("exact", "other_with_curiosity"),
        ("Repeated sentence", "Other curiosity reasons"),
        colors,
    ):
        for i, s in enumerate(studies):
            r = changes[s, kind]
            val, lo, hi = (
                float(r[k]) for k in ("delta_pp", "approx95_low_pp", "approx95_high_pp")
            )
            right.plot([lo, hi], [i + offset] * 2, color=color, lw=2)
            right.scatter(
                val,
                i + offset,
                s=45,
                color=color,
                zorder=3,
                label=lab if i == 0 else "",
            )
    right.set_yticks(
        range(3),
        [
            f"{label}\nn = {changes[s, 'exact']['same_story']}"
            for s, label in zip(studies, labels)
        ],
        fontsize=9,
    )
    right.set_ylim(2.56, -0.68)
    right.set_xlim(-55, 26)
    right.set_xticks([-50, -40, -30, -20, -10, 0, 10, 20])
    right.tick_params(length=0)
    right.grid(axis="x", lw=0.5, color="#d8dfd9")
    right.set_xlabel(
        "HeartField minus common instructions (percentage points)",
        fontsize=10,
        labelpad=9,
    )
    right.set_title(
        "Same story choice, different curiosity wording",
        loc="left",
        color=ink,
        weight="bold",
        pad=13,
        fontsize=12,
    )
    right.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.015),
        ncol=2,
        fontsize=8,
        frameon=False,
        handletextpad=0.3,
        columnspacing=0.8,
    )
    for ax in (left, right):
        for sp in ax.spines.values():
            sp.set_visible(False)
    fig.text(
        0.035,
        0.09,
        "The grid counts all scheduled arms. Each pair in the right panel chose “What happened next?” at the same seed and order.",
        fontsize=10,
        color=ink,
    )
    fig.text(
        0.035,
        0.048,
        "Horizontal intervals describe approximate 95% variation across requested seed clusters within each fixed sweep.",
        fontsize=10,
        color=ink,
    )
    path = OUT / "local-patterns.svg"
    fig.savefig(path, metadata={"Date": None})
    plt.close(fig)
    path.write_text(
        "\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n"
    )


if __name__ == "__main__":
    main()
