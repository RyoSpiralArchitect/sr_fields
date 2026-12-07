"""Plot the two prospective endpoints from the public paired comparisons."""
import argparse
import csv
from io import StringIO
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "analysis"


def load(name):
    with (OUT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def panel(ax, items, title, arms, n):
    colors = ("#99502b", "#166578")
    shifts = ((-.035, -.035), (.035, .035))
    for (label, row), color, dx in zip(items, colors, shifts):
        denom = int(row["complete"])
        if denom == 0:
            continue
        ys = [100 * int(row[k]) / denom for k in ("left", "right")]
        xs = [i + dx[i] for i in (0, 1)]
        ax.plot(xs, ys, marker="o", ms=7.5, lw=2, color=color, label=label, clip_on=False)
        for i, (x, y) in enumerate(zip(xs, ys)):
            ax.annotate(f"{y:.1f}%", (x, y), xytext=((-8, 6) if i == 0 else (8, 6)),
                        textcoords="offset points", ha="right" if i == 0 else "left",
                        fontsize=9, color=color)
    ax.set_title(title, loc="left", fontweight="bold", fontsize=14, pad=14)
    ax.set(xlim=(-.35, 1.35), ylim=(-3, 104), xticks=[0, 1])
    ax.set_xticklabels(arms, fontsize=10)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    ax.grid(axis="y", color="#dbdfdf", lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#b9c1c1")
    ax.legend(loc="upper center", bbox_to_anchor=(.5, -.19), frameon=False, ncol=2,
              columnspacing=1.2, handlelength=1.5, fontsize=9)
    ax.set_xlabel(n, labelpad=42, fontsize=9, color="#414a4a")


def main(preview=None):
    mpl.rcParams.update({"svg.hashsalt": "reading-size-choice-notice", "svg.fonttype": "none",
                         "font.family": "DejaVu Sans", "axes.labelcolor": "#233030",
                         "xtick.color": "#233030", "ytick.color": "#546060"})
    readers = {r["judge"]: r for r in load("reader-comparisons.csv")
               if (r["scope"], r["metric"], r["left_arm"], r["right_arm"]) ==
               ("hypothetical", "hypothetical_leakage", "single", "A")}
    bread = {r["mode"]: r for r in load("bread-comparisons.csv") if r["stratum"] == "all"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.35))
    fig.subplots_adjust(left=.08, right=.98, top=.84, bottom=.29, wspace=.24)
    panel(axes[0], [("GPT-4.1", readers["a"]), ("GPT-6.1 Sol", readers["b"])],
          "Eligible texts marked N/A", ["One text", "Eight texts"], "192 distinct hypothetical responses per reader")
    panel(axes[1], [("Number only", bread["preview"]), ("Number + text", bread["joint"])],
          "Japanese Luna choosing bread", ["Reply task", "Reason task"], "576 matched settings per format")
    svg = StringIO()
    fig.savefig(svg, format="svg", metadata={"Date": None})
    (OUT / "paired-results.svg").write_text("\n".join(line.rstrip() for line in svg.getvalue().splitlines()) + "\n")
    if preview:
        fig.savefig(preview, dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path)
    main(parser.parse_args().preview)
