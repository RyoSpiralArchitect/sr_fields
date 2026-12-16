"""Plot the original pair and all mirrored contrasts on the six-seed common panel."""
import argparse
import csv
from io import StringIO
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

OUT = Path(__file__).resolve().parent / "results" / "analysis"
LABELS = {"2": "opposite turn", "3": "forward", "4": "stop", "5": "stop + forward"}


def draw(preview):
    with (OUT / "by-tail.csv").open(newline="") as stream:
        pairs = {}
        for row in csv.DictReader(stream):
            key = row["tail"]
            if row["side"] == "left":
                key = key.translate(str.maketrans("12", "21"))
            pairs.setdefault(key, {})[row["side"]] = row
    keys = sorted(pairs, key=lambda k: (k.index("3"), k))
    mpl.rcParams.update({"svg.hashsalt": "movement-prefix-swap", "svg.fonttype": "none",
                         "font.family": "DejaVu Sans", "text.color": "#17323c"})
    fig, axes = plt.subplots(1, 2, figsize=(13, 9), sharex=True)
    fig.subplots_adjust(left=.405, right=.962, top=.78, bottom=.105, wspace=.16)
    fig.text(.04, .93, "How much did the third choice change when the first two swapped?",
             fontsize=18, weight="bold")
    fig.text(.04, .881, "A   Stop, then turn back  /  Turn back          B   Turn back  /  Stop, then turn back",
             fontsize=12)
    fig.text(.04, .842, "Each row pairs the same layout with its left–right mirror. Values show A minus B in percentage points.",
             fontsize=10)
    limit = max(5, max(abs(float(r["delta_pp"])) for p in pairs.values() for r in p.values()))
    for ax, side, color in zip(axes, ("right", "left"), ("#006f6a", "#6b4a96")):
        ax.set_title("Third option: turn " + side, loc="left", pad=12, fontsize=12, weight="bold")
        ax.set_ylim(len(keys)-.5, -.5)
        ax.set_xlim(-limit*1.36, limit*1.36)
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.spines[:].set_visible(False)
        ax.set_yticks([])
        ax.tick_params(length=0, pad=6, colors="#536971")
        ax.axvline(0, color="#9babad", lw=1)
        ax.grid(axis="x", color="#e7eeec", lw=.6)
        if side == "right":
                ax.text(-.12, 1.025, "Positions 4 to 7", transform=ax.transAxes, ha="right",
                    fontsize=11, weight="bold")
        for y, key in enumerate(keys):
            row = pairs[key][side]
            v = float(row["delta_pp"])
            focus = key == "15243"
            if focus:
                ax.axhspan(y-.48, y+.48, color="#f9eccd", zorder=-1)
            if y and y % 6 == 0:
                ax.axhline(y-.5, color="#d5dedd", lw=1)
            ax.barh(y, v, height=.48, color=color, zorder=2)
            if not v:
                ax.scatter([0], [y], color="#9babad", s=8, zorder=3)
            align = "left" if v >= 0 else "right"
            offset = 5 if v >= 0 else -5
            ax.annotate(f"{v:+.1f}" if v else "0", (v, y), xytext=(offset, 0), textcoords="offset points",
                        va="center", ha=align, fontsize=8.5, weight="bold" if focus else "normal")
            if side == "right":
                ax.text(-.035, y, "   /   ".join(LABELS[i] for i in key[1:]), ha="right", va="center",
                        transform=ax.get_yaxis_transform(), fontsize=8.6, weight="bold" if focus else "normal")
    fig.text(.04, .035, "Highlighted row: original layout and mirror. Six shared seeds × two Field settings × four temperatures. "
             "Only complete pairs are counted.", fontsize=9.5)
    svg = StringIO()
    fig.savefig(svg, format="svg", metadata={"Date": None})
    (OUT / "mirrored-swaps.svg").write_text("\n".join(line.rstrip() for line in svg.getvalue().splitlines())+"\n")
    if preview:
        fig.savefig(preview, dpi=95)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", type=Path)
    draw(parser.parse_args().preview)
