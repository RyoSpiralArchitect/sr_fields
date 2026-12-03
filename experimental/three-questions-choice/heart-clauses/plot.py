"""Show choice rates for the two subclause grids with one common color scale."""

from collections import Counter
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent


def main():
    total, selected = Counter(), Counter()
    with (HERE / "results/observations.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            if row["status"] == "completed":
                arm = row["policy"]
                total[arm] += 1
                selected[arm] += row["choice"] == "3"

    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "heart-clauses-1"})
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 5.7))
    fig.subplots_adjust(top=0.7, bottom=0.22, left=0.16, right=0.975, wspace=0.12)
    ink = "#1c3943"
    fig.text(0.04, 0.91, "When does the model choose a word to leave?", color=ink,
             fontsize=23, weight="bold")
    fig.text(0.04, 0.84, "Share selecting “A word you want to leave here now” in the same English three-option menu.",
             color=ink, fontsize=11)
    groups = []
    for version in ("src", "alt"):
        group = []
        for scene in ("none", "heard", "bounds", "both"):
            line = []
            for move in ("none", "ack", "wait", "both"):
                key = f"{version}-{scene}-{move}" if scene != "none" or move != "none" else "src-none-none"
                line.append(selected[key] / total[key] if total[key] else float("nan"))
            group.append(line)
        groups.append(group)

    peak = max(value for group in groups for line in group for value in line if value == value)
    scale = max(0.10, peak)
    cmap = LinearSegmentedColormap.from_list("clause", ["#f0f5ee", "#b9d9ca", "#61a99d", "#246576", "#083d54"])
    for idx, (ax, group, title) in enumerate(zip(axes, groups, ("Source wording", "Paraphrase"))):
        ax.imshow(group, vmin=0, vmax=scale, cmap=cmap, aspect="auto")
        ax.set_title(title, color=ink, pad=25, fontsize=14, weight="bold")
        ax.set_xticks(range(4), ["No move", "Acknowledge", "Defer advice", "Both moves"])
        ax.tick_params(axis="x", labeltop=True, top=False, bottom=False, labelbottom=False, labelsize=9)
        ax.set_yticks(range(4), ["No scene", "Wants to be heard", "Wants boundaries", "Both alternatives"] if idx == 0 else [""] * 4)
        ax.tick_params(axis="y", length=0, pad=8, labelsize=10)
        for spine in ax.spines.values():
            spine.set_visible(False)
        for y, line in enumerate(group):
            for x, v in enumerate(line):
                ax.text(x, y, f"{v:.1%}" if v == v else "n/a", ha="center", va="center", fontsize=13,
                        color="white" if v > scale * 0.62 else ink)
    fig.text(0.04, 0.12, "Rows specify the situation. Columns specify how to respond. The empty card is shared across panels.",
             fontsize=10, color=ink)
    sizes = set(total.values())
    n_note = "192 completed replies per cell." if sizes == {192} else "192 replies scheduled per cell; percentages use eligible replies."
    fig.text(0.04, 0.06, "Six menu orders × 32 requested seeds. " + n_note, fontsize=10, color=ink)
    path = HERE / "results/clause-grid.svg"
    fig.savefig(path, metadata={"Date": None})
    plt.close(fig)
    path.write_text("\n".join(line.rstrip() for line in path.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    main()
