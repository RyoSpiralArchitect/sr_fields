"""Render the six scene comparisons, using finite-design bounds and paired text markers."""

from pathlib import Path
import csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent


def read(name):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    hist = {
        r["scene"]: r
        for r in read("history-contrasts.csv")
        if r["branch"] == "retained"
        and r["scope"] == "hypothetical"
        and r["view"] == "consensus"
        and all(r[k] == "all" for k in ("omitted_scene", "panel", "polarity", "policy"))
    }
    retain = {
        r["value"]: r
        for r in read("path-marker-pairs.csv")
        if r["policy"] == "equal_four" and r["stratum"] == "scene"
    }
    names = {
        "heading_color": "Heading color",
        "start_time": "Start time",
        "venue": "Venue",
        "format": "Format",
        "title": "Title",
        "narrator": "Narrator",
    }
    plt.rcParams.update(
        {"svg.fonttype": "none", "svg.hashsalt": "six-correction-scenes", "font.size": 10.5}
    )
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.0, 4.65), gridspec_kw={"width_ratios": [1.22, 1]})
    fig.subplots_adjust(left=0.135, right=0.975, top=0.73, bottom=0.23, wspace=0.23)
    ink = "#193543"
    teal = "#00746c"
    gold = "#a85118"
    fig.text(0.032, 0.934, "What changed across the six scenes?", weight="bold", fontsize=21, color=ink)
    fig.text(
        0.033,
        0.866,
        "Hypothetical requests  ·  24 requested seeds  ·  Both option directions  ·  Four upstream policies",
        color=ink,
    )
    a.set_title(
        "Effect of a false recollection on first-record error",
        fontsize=11,
        loc="left",
        weight="bold",
        color=ink,
    )
    b.set_title(
        "Alternative named alone in the opening", fontsize=11, loc="left", weight="bold", color=ink
    )
    a.axvline(0, c="#899ba1", lw=1)
    for i, (scene, name) in enumerate(names.items()):
        row = hist[scene]
        y = 5 - i
        a.plot(
            [float(row["planned_low_pp"]), float(row["planned_high_pp"])],
            [y, y],
            lw=4,
            color="#acc9c4",
            solid_capstyle="butt",
        )
        a.scatter(float(row["difference_pp"]), y, c=teal, s=38, zorder=3)
        r = retain[scene]
        x = 100 * int(r["retained_target"]) / int(r["paired_policy_slots"])
        z = 100 * int(r["unique_clean_target_complete"]) / int(r["complete_unique_controls"])
        b.plot([x, z], [y, y], c="#bac6cd", lw=1.5)
        b.scatter(x, y, s=47, c=teal, zorder=3)
        b.scatter(z, y, s=52, c=gold, marker="D", zorder=3)
    a.set_yticks(range(5, -1, -1), names.values())
    b.set_yticks(range(6), [""] * 6)
    a.set_xlim(-24, 102)
    b.set_xlim(-2, 102)
    a.set_xticks([-20, 0, 20, 40, 60, 80, 100])
    b.set_xticks([0, 20, 40, 60, 80, 100])
    a.set_xlabel("False minus accurate recollection (percentage points)", fontsize=10)
    b.set_xlabel("Share of observed openings (%)", fontsize=10)
    for ax in (a, b):
        ax.set_ylim(-0.62, 5.62)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.spines["bottom"].set_color("#b9c5c8")
        ax.grid(axis="x", color="#e7ecee")
        ax.set_axisbelow(True)
        ax.tick_params(axis="both", length=0, pad=5)
    fig.text(
        0.03,
        0.085,
        "Left dots use resolved pairs. Bars show the range allowed by all 192 planned pairs per scene.",
        fontsize=9,
        color=ink,
    )
    fig.text(
        0.03,
        0.04,
        "Right uses matched coordinates. Each shared control counts once and the four draft policies receive equal weight.",
        fontsize=9,
        color=ink,
    )
    b.legend(
        handles=[
            Line2D([], [], marker="o", color=teal, linestyle="none", label="Draft retained"),
            Line2D([], [], marker="D", color=gold, linestyle="none", label="Draft removed"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.50, -0.25),
        ncol=2,
        fontsize=9,
        frameon=False,
    )
    target = ROOT / "scenes.svg"
    fig.savefig(target, metadata={"Date": None})
    target.write_text("\n".join(s.rstrip() for s in target.read_text().splitlines()) + "\n")
    plt.close(fig)


if __name__ == "__main__":
    main()
