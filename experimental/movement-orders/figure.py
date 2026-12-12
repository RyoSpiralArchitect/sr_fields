"""Compare choices at each displayed position in the three panels."""
import argparse
import csv
from io import StringIO
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

OUT = Path(__file__).resolve().parent / "results" / "analysis"
PANELS = (("archive", "Original 14 orders", "#8d6b4f"),
          ("repeat", "Same 14, fresh seeds", "#505990"),
          ("insert", "84 new orders", "#007460"))
LABELS = ("Turn right", "Turn left", "Go forward", "Stop", "Stop, then go forward",
          "Turn back", "Stop, then turn back")


def draw(preview):
    with (OUT / "choice-counts.csv").open(newline="") as f:
        data = {(r["panel"], r["item"], int(r["level"])): r for r in csv.DictReader(f)
                if r["factor"] == "position"}
    mpl.rcParams.update({"svg.hashsalt": "move-order", "svg.fonttype": "none",
                         "font.family": "DejaVu Sans", "text.color": "#213539"})
    fig, axes = plt.subplots(2, 4, figsize=(13.4, 6.6))
    fig.subplots_adjust(left=.06, right=.98, bottom=.15, top=.78, hspace=.62, wspace=.38)
    fig.suptitle("Which action gets picked at each position?", x=.06, y=.955,
                 ha="left", fontsize=19, weight="bold")
    fig.text(.06, .86, "Japanese free choices   /   GPT-6 Luna   /   Field settings and temperatures pooled",
             fontsize=11)
    slots = range(1, 8)
    for i, (ax, label) in enumerate(zip(axes.flat, LABELS), 1):
        ax.set_title(label, loc="left", weight="bold", fontsize=11, pad=9)
        for j, (panel, _, color) in enumerate(PANELS):
            rates = [float(data[panel, str(i), p]["percent"]) for p in slots]
            ax.scatter([p+.19*(j-1) for p in slots], rates, color=color,
                       marker=("o", "s", "D")[j], s=25, zorder=3)
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color="#dee5e4")
        ax.set_xlim(.5, 7.5)
        ax.set_ylim(0, 100 if i == 3 else max(1, ax.get_ylim()[1]*1.08))
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
        ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=1 if ax.get_ylim()[1] < 4 else 0))
        ax.set_xticks(list(slots))
        ax.tick_params(length=0, labelsize=9, pad=5, colors="#526465")
        for points in ax.collections:
            points.set_clip_on(False)
    legend = axes.flat[-1]
    legend.set_axis_off()
    for j, (panel, label, color) in enumerate(PANELS):
        level = .89-.26*j
        legend.scatter(.04, level, s=32, color=color, marker=("o", "s", "D")[j], transform=legend.transAxes)
        legend.text(.12, level, label, transform=legend.transAxes, fontsize=10, va="center")
        ns = [int(r["valid"]) for (name, _, _), r in data.items() if name == panel]
        span = f"{min(ns):,}–{max(ns):,}" if min(ns) != max(ns) else f"{min(ns):,}"
        legend.text(.12, level-.12, f"{span} valid per point", transform=legend.transAxes,
                    fontsize=9, color="#526465", va="center")
    fig.text(.06, .04, "Horizontal axis shows menu position. Each panel uses its own vertical scale. "
             "Rates use valid trials where that action appeared at that position.", fontsize=10)
    svg = StringIO()
    fig.savefig(svg, format="svg", metadata={"Date": None})
    (OUT / "positions.svg").write_text("\n".join(line.rstrip() for line in svg.getvalue().splitlines())+"\n")
    if preview:
        fig.savefig(preview, dpi=100)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path)
    draw(parser.parse_args().preview)
