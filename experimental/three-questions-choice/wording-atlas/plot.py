"""Draw same-choice changes in wording from the paired lexical counts."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
COLORS = LinearSegmentedColormap.from_list(
    "delta", ["#126875", "#a0c9c6", "#f6f4ea", "#edc09b", "#a04430"]
)
INK = "#24383c"


def annotate(ax, matrix, labels, magnitude, font=10):
    ax.imshow(matrix, cmap=COLORS, vmin=-magnitude, vmax=magnitude, aspect="auto")
    for i, line in enumerate(matrix):
        for j, val in enumerate(line):
            ax.text(
                j,
                i,
                labels[i][j],
                ha="center",
                va="center",
                fontsize=font,
                color="white" if abs(val) > 0.76 * magnitude else INK,
            )
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0)
    ax.tick_params(axis="x", labeltop=True, labelbottom=False, pad=7)


def save(fig, filename):
    path = RESULTS / filename
    fig.savefig(path, metadata={"Date": None})
    plt.close(fig)
    path.write_text(
        "\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n"
    )


def main():
    with (RESULTS / "families-paired.csv").open(newline="") as f:
        data = list(csv.DictReader(f))
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "reason-atlas-1"})
    initial = {
        (r["language"], r["arm"], r["family"]): r
        for r in data
        if r["study"] == "initial"
    }
    arms = sorted({arm for lang, arm, family in initial})
    metrics = ("curiosity", "action", "exchange", "openness", "emotion", "expression")
    fig, axes = plt.subplots(1, 2, figsize=(13.6, 7.8))
    fig.subplots_adjust(left=0.148, right=0.980, wspace=0.12, top=0.765, bottom=0.13)
    fig.text(
        0.03,
        0.93,
        "How does the reason change when the choice stays the same?",
        fontsize=23,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.031,
        0.875,
        "Percentage-point change in replies containing the indicated word family, relative to common instructions.",
        fontsize=12,
        color=INK,
    )
    for ix, (ax, lang) in enumerate(zip(axes, ("en", "ja"))):
        matrix = [
            [float(initial[lang, arm, m]["same_conditional_pp"]) for m in metrics]
            for arm in arms
        ]
        annotate(
            ax,
            matrix,
            [[f"{v:+.1f}" if v else "0.0" for v in row] for row in matrix],
            40,
        )
        ax.set_title(
            "English" if lang == "en" else "Japanese", pad=28, weight="bold", color=INK
        )
        ax.set_xticks(
            range(len(metrics)),
            ["Curiosity", "Action", "Exchange", "Openness", "Emotion", "Expression"],
            fontsize=9,
        )
        ax.set_yticks(
            range(len(arms)),
            [("All 12 Fields" if a == "all" else a) for a in arms]
            if ix == 0
            else [""] * len(arms),
            fontsize=10,
        )
    fig.text(
        0.031,
        0.066,
        "Each row pairs the Field and its control at identical seed, menu order and choice. Only the initial study includes Japanese.",
        fontsize=10.5,
        color=INK,
    )
    fig.text(
        0.031,
        0.033,
        "Blue = fewer mentions. Rust = more. Dictionaries differ by language; paired sample sizes vary by row.",
        fontsize=10.5,
        color=INK,
    )
    save(fig, "all-fields.svg")

    direct = {
        r["arm"]: r
        for r in data
        if r["contrast"] == "wording" and r["family"] == "curiosity"
    }
    matrix, labels = [], []
    for scene in ("none", "heard", "bounds", "both"):
        vals, texts = [], []
        for act in ("none", "ack", "wait", "both"):
            if act == scene == "none":
                vals.append(0)
                texts.append("Shared\nempty card")
            else:
                r = direct[f"alt-{scene}-{act}"]
                val = float(r["same_conditional_pp"])
                vals.append(val)
                texts.append(f"{val:+.1f} pp\nn = {r['same_n']}")
        matrix.append(vals)
        labels.append(texts)
    fig, ax = plt.subplots(figsize=(9.7, 5.95))
    fig.subplots_adjust(left=0.225, right=0.968, top=0.71, bottom=0.155)
    fig.text(
        0.04,
        0.907,
        "Do both English renderings invite curiosity?",
        fontsize=22,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.041,
        0.835,
        "Change in curiosity-word use from source wording to paraphrase, for pairs choosing the same option.",
        fontsize=10.5,
        color=INK,
    )
    annotate(ax, matrix, labels, 30, 12)
    ax.set_xticks(
        range(4), ["No move", "Acknowledge", "Defer advice", "Both moves"], fontsize=10
    )
    ax.set_yticks(
        range(4),
        ["No scene", "Wants to be heard", "Wants boundaries", "Both alternatives"],
        fontsize=10,
    )
    fig.text(
        0.041,
        0.073,
        "Each cell starts with 192 seed/order pairs. The count shown retained the same choice under both renderings.",
        fontsize=10,
        color=INK,
    )
    save(fig, "clause-wording.svg")


if __name__ == "__main__":
    main()
