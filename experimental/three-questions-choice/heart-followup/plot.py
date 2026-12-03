"""Draw the observed share choosing the word-to-leave option for every ablation arm."""

from collections import Counter
import csv
import math
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent


def main():
    counts = Counter()
    with (HERE / "results/observations.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if r["status"] == "completed":
                counts[r["policy"], "eligible"] += 1
                counts[r["policy"], "chosen"] += r["choice"] == "3"

    def pct(key):
        return 100 * counts[key, "chosen"] / counts[key, "eligible"]

    plt.rcParams.update(
        {"svg.fonttype": "none", "svg.hashsalt": "heart-factorial-1", "font.family": "DejaVu Sans"}
    )
    fig, axes = plt.subplots(1, 2, figsize=(10.7, 5.4))
    fig.subplots_adjust(left=0.215, right=0.965, top=0.705, bottom=0.238, wspace=0.17)
    ink = "#193641"
    fig.text(
        0.035,
        0.93,
        "Which parts of HeartField shift the choice?",
        fontsize=22,
        weight="bold",
        color=ink,
    )
    fig.text(
        0.037,
        0.855,
        "Percentage choosing “A word you want to leave here now” in English. Each cell has 192 planned replies.",
        fontsize=10.5,
        color=ink,
    )
    bits = ["00", "10", "01", "11"]
    maximum = max(pct(key) for key, kind in counts if kind == "eligible")
    scale = max(10, math.ceil(maximum / 10) * 10)
    cmap = LinearSegmentedColormap.from_list(
        "dense", ["#f4f8f4", "#b8dfcc", "#60afa4", "#176477", "#053442"]
    )
    for ax, kind, title in zip(
        axes, ["real", "alias"], ["Card label: HeartField", "Card label: FieldCard"]
    ):
        vals = [[pct(kind + "-" + i + j) for j in bits] for i in bits]
        ax.imshow(vals, vmin=0, vmax=scale, cmap=cmap, aspect="auto")
        ax.set_title(title, fontsize=13, color=ink, weight="bold", pad=27)
        ax.set_xticks(range(4), ["Neither", "Boundaries", "Warmth", "Both"])
        ax.tick_params(
            axis="x", labeltop=True, top=False, bottom=False, labelbottom=False, labelsize=10, pad=4
        )
        ax.set_yticks(
            range(4),
            ["Neither", "Applicability", "Acknowledge", "Both"] if kind == "real" else [""] * 4,
        )
        ax.tick_params(axis="y", length=0, pad=6, labelsize=10)
        for s in ax.spines.values():
            s.set_visible(False)
        for y, line in enumerate(vals):
            for x, z in enumerate(line):
                ax.text(
                    x,
                    y,
                    f"{z:.1f}%",
                    ha="center",
                    va="center",
                    fontsize=12,
                    color="white" if z > scale * 0.60 else ink,
                )
    fig.text(
        0.035,
        0.144,
        "Rows vary the applicability sentence and acknowledgment move. Columns vary the boundaries and warmth moves.",
        fontsize=10,
        color=ink,
    )
    anchors = "    ·    ".join(
        f"{name} {pct(key):.1f}%"
        for name, key in [
            ("Field-free", "baseline"),
            ("Other 11 Fields", "other11"),
            ("All 12 Fields", "all"),
        ]
    )
    fig.text(0.035, 0.072, anchors, fontsize=11, weight="bold", color=ink)
    p = HERE / "results/heartfield.svg"
    fig.savefig(p, metadata={"Date": None})
    p.write_text("\n".join(s.rstrip() for s in p.read_text().splitlines()) + "\n")
    plt.close(fig)


if __name__ == "__main__":
    main()
