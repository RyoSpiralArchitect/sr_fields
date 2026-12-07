"""Render the main paired-arm results from the public summary table."""
import csv
from io import StringIO
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

OUT = Path(__file__).resolve().parent / "results" / "analysis"


def main(preview=None):
    with (OUT / "arm-totals.csv").open(newline="") as f:
        data = {(r["cohort"], r["arm"]): r for r in csv.DictReader(f) if r["stratum"] == "all"}
    mpl.rcParams.update({"svg.hashsalt": "bread-choice-reference", "svg.fonttype": "none",
                         "font.family": "DejaVu Sans", "text.color": "#203030"})
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 3.9))
    fig.subplots_adjust(left=.095, right=.99, bottom=.16, top=.64, wspace=.27)
    arms = ("generic", "number", "quote")
    for i, (ax, metric, title, color) in enumerate(zip(
            axes, ("wrong_number", "bread_text"), ("Restated a different number", "Both readers identified a bread reply"),
            ("#ac5739", "#167567"))):
        ax.set_title(title, pad=31, fontsize=12, fontweight="bold", loc="left")
        for x, arm in enumerate(arms):
            for y, cohort in enumerate(("fresh", "archive")):
                r = data[cohort, arm]
                n, total = int(r[metric]), int(r["n"])
                v = n / total
                ax.add_patch(Rectangle((x + .025, y + .04), .95, .90, facecolor=color, alpha=.05 + .56*v,
                                       edgecolor="none"))
                ax.text(x + .5, y + .57, f"{100*v:.1f}%", ha="center", va="center", fontsize=15, fontweight="bold")
                ax.text(x + .5, y + .26, f"{n} / {total}", ha="center", va="center", fontsize=9)
        ax.set(xlim=(0, 3), ylim=(0, 2), xticks=[.5, 1.5, 2.5], yticks=[.5, 1.5])
        ax.set_xticklabels(("Generic", "Number", "Number + text"), fontsize=9)
        ax.set_yticklabels(("Fresh seeds", "Archive") if i == 0 else ("", ""), fontsize=10)
        ax.xaxis.tick_top()
        ax.tick_params(length=0, pad=5)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.suptitle("Following an earlier bread choice", x=.096, ha="left", y=.96, fontsize=18, fontweight="bold")
    fig.text(.096, .08, "Every eligible first turn received all three follow-ups. Percentages use all eligible parents in each cohort.",
             fontsize=9, color="#52605c")
    svg = StringIO()
    fig.savefig(svg, format="svg", metadata={"Date": None})
    (OUT / "bread-reference.svg").write_text("\n".join(line.rstrip() for line in svg.getvalue().splitlines()) + "\n")
    if preview:
        fig.savefig(preview, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path)
    main(parser.parse_args().preview)
