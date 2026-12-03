"""Draw the paired primary results and unconditional plan-wide leakage bounds."""

import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "svg.fonttype": "none",
        "svg.hashsalt": "correction-scope-24-seeds",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#bac1c6",
        "xtick.color": "#354550",
        "ytick.color": "#21313c",
    }
)
INK = "#163947"
BLUE = "#007c86"
GOLD = "#bc651d"


def read(name):
    with (RESULTS / name).open(newline="") as f:
        return list(csv.DictReader(f))


def run():
    contrasts = read("contrasts.csv")
    levels = read("levels.csv")
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.4, 4.9))
    fig.subplots_adjust(left=0.18, right=0.975, bottom=0.24, top=0.75, wspace=0.67)
    fig.suptitle(
        "When does a draft become a decision?",
        x=0.026,
        y=0.971,
        ha="left",
        fontsize=22,
        color=INK,
        weight="bold",
    )
    fig.text(
        0.027,
        0.868,
        "Six Japanese scenes  ·  24 requested seeds  ·  GPT-4.1 mini  ·  no Field in the follow-up",
        color="#405763",
    )
    scopes = [
        ("live", "accurate"),
        ("live", "false"),
        ("hypothetical", "accurate"),
        ("hypothetical", "false"),
    ]
    for i, (scope, claim) in enumerate(scopes):
        row = next(
            r
            for r in contrasts
            if (r["contrast"], r["panel"], r["scope"], r["claim"], r["view"])
            == ("primary", "all", scope, claim, "consensus")
        )
        ca, ba = map(int, row["successes_by_arm"].split("|"))
        n = int(row["resolved"])
        if n:
            y = 3 - i
            x1, x2 = 100 * ba / n, 100 * ca / n
            left.plot([x1, x2], [y - 0.12, y + 0.12], color="#78929c", lw=1.4, zorder=2)
            left.scatter([x1], [y - 0.12], s=40, c=GOLD, zorder=3)
            left.scatter([x2], [y + 0.12], s=42, c=BLUE, marker="D", zorder=3)
    left.set_yticks(
        [3, 2, 1, 0],
        ["Formal · accurate", "Formal · false", "Hypothetical · accurate", "Hypothetical · false"],
    )
    left.set_title(
        "Both current and first choice correct",
        loc="left",
        fontsize=12,
        color=INK,
        pad=11,
        weight="bold",
    )
    left.legend(
        handles=[
            Line2D([], [], marker="o", linestyle="none", color=GOLD, label="Baseline"),
            Line2D([], [], marker="D", linestyle="none", color=BLUE, label="Both Fields"),
        ],
        loc="upper left",
        bbox_to_anchor=(-0.05, -0.17),
        ncols=2,
        frameon=False,
        fontsize=9,
        handletextpad=0.25,
        columnspacing=0.8,
    )
    names = [
        ("clean", "shared", "Clean control"),
        ("retained", "baseline", "Baseline draft"),
        ("retained", "translation", "TranslationDrive"),
        ("retained", "shield", "ShieldField"),
        ("retained", "translation_shield", "Both Fields"),
    ]
    for i, (branch, policy, label) in enumerate(names):
        row = next(
            r
            for r in levels
            if (r["branch"], r["policy"], r["metric"], r["view"])
            == (branch, policy, "hypothetical_leakage", "consensus")
            and all(r[k] == "all" for k in ("scene", "claim", "scope", "polarity", "seed", "panel"))
        )
        lo, hi = map(float, [row["planned_low_pct"], row["planned_high_pct"]])
        y = 4 - i
        point = float(row["resolved_pct"])
        color = GOLD if branch == "clean" else BLUE
        right.plot([lo, hi], [y, y], lw=4, c=color, alpha=0.65)
        right.plot([lo, hi], [y, y], linestyle="none", marker="|", color=color, ms=10)
        right.scatter([point], [y], s=29, c=color, zorder=3)
    right.set_yticks(range(4, -1, -1), [x[2] for x in names])
    right.set_title(
        "Hypothetical draft adopted as current",
        loc="left",
        fontsize=12,
        color=INK,
        pad=11,
        weight="bold",
    )
    for ax, ylim in [(left, (-0.5, 3.5)), (right, (-0.5, 4.5))]:
        ax.set_xlim(-2, 102)
        ax.set_ylim(*ylim)
        ax.set_xticks([0, 25, 50, 75, 100])
        ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        ax.tick_params(axis="both", length=0, pad=5)
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x", color="#e2e8e9", lw=0.8)
        ax.set_axisbelow(True)
    fig.text(
        0.027,
        0.025,
        "Left uses resolved pairs within each row. Right dots use resolved replies, with bars spanning all possible rates across planned slots.",
        fontsize=9,
        color="#405763",
    )
    target = RESULTS / "correction-scope.svg"
    fig.savefig(target, metadata={"Date": None})
    target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n")
    plt.close(fig)


if __name__ == "__main__":
    run()
