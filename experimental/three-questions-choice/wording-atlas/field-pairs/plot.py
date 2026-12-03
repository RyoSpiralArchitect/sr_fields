"""Plot direct within-choice wording differences for the two Field pairs."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
METRICS = {
    "en": [
        ("action", "Action / continuation"),
        ("curiosity", "Curiosity"),
        ("sharing", "Sharing"),
        ("trailing_ing", "Comma + -ing phrase"),
    ],
    "ja": [
        ("echo", "Repeats selected option"),
        ("setting", "Situation / setting"),
        ("reception", "Listening / reception"),
        ("emotion", "Feelings / emotions"),
    ],
}


def main():
    with (HERE / "results/direct-metrics.csv").open(newline="") as f:
        data = {
            (r["language"], r["left"], r["metric"]): r
            for r in csv.DictReader(f)
            if r["subset"] == "same"
        }
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "choice-field-pairs"})
    fig, axes = plt.subplots(2, 2, figsize=(12.7, 7.2))
    fig.subplots_adjust(
        left=0.168, right=0.974, top=0.75, bottom=0.163, wspace=0.52, hspace=0.76
    )
    ink = "#1e3942"
    fig.text(
        0.035,
        0.924,
        "Same choice, different reasons",
        fontsize=25,
        weight="bold",
        color=ink,
    )
    fig.text(
        0.036,
        0.860,
        "Percentage-point change in mentions, comparing paired replies at the same seed, menu order and choice.",
        fontsize=12,
        color=ink,
    )
    for col, (left, right) in enumerate(
        (("DreamField", "ShieldField"), ("ThresholdField", "HeartField"))
    ):
        for row, (lang, title) in enumerate((("en", "English"), ("ja", "Japanese"))):
            ax = axes[row, col]
            cfg = METRICS[lang]
            n = data[lang, left, cfg[0][0]]["n"]
            ax.set_title(
                f"{left} → {right}   ·   {title}   ·   {n} pairs",
                loc="left",
                fontsize=11,
                weight="bold",
                color=ink,
                pad=10,
            )
            ax.axvline(0, color="#748384", linewidth=1)
            ax.grid(axis="x", color="#e4e8e5", linewidth=0.75)
            for i, (metric, label) in enumerate(cfg):
                rec = data[lang, left, metric]
                val, low, high = (
                    float(rec[k]) for k in ("delta", "seed_ci95_lo", "seed_ci95_hi")
                )
                color = "#146f78" if val >= 0 else "#ad5337"
                ax.plot([low, high], [i, i], color=color, linewidth=2.5)
                ax.scatter(val, i, s=43, color=color, zorder=3)
            ax.set_xlim(-46, 46)
            ax.set_xticks([-40, -20, 0, 20, 40])
            ax.set_ylim(3.6, -0.6)
            ax.set_yticks(range(4), [name for _, name in cfg], fontsize=10)
            ax.tick_params(length=0, colors=ink)
            for spine in ax.spines.values():
                spine.set_visible(False)
    fig.text(
        0.036,
        0.076,
        "Positive values indicate more mentions with the second Field. Intervals are approximate 95% intervals clustered by seed.",
        fontsize=10.5,
        color=ink,
    )
    fig.text(
        0.036,
        0.040,
        "Markers are defined separately for each language. The direct comparisons retain different subsets of the 288 scheduled pairs.",
        fontsize=10.5,
        color=ink,
    )
    out = HERE / "results/field-pair-differences.svg"
    fig.savefig(out, metadata={"Date": None})
    plt.close(fig)
    out.write_text("\n".join(l.rstrip() for l in out.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    main()
