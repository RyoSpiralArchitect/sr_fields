"""Plot the Japanese permission-question reply contrast for each requested seed."""
import csv
from math import ceil, isclose
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D


RESULTS = Path(__file__).resolve().parent / "results"
COHORTS = {"pilot": range(96201, 96203), "replication": range(97401, 97413)}
WAVES = ("historical", "mixed")
HISTORICAL, MIXED, INK = "#99502c", "#006c72", "#233c43"


def read_pairs(path):
    pairs = {}
    with path.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            if (row["stratum"], row["sample"]) != ("seed", "wave_eligible"):
                continue
            key = row["cohort"], int(row["value"]), row["wave"]
            n, free, assigned = (int(row[k]) for k in ("n", "free_hits", "assigned_hits"))
            if key in pairs or not (0 <= free <= n and 0 <= assigned <= n):
                raise ValueError(f"Invalid seed counts: {key}")
            delta = 100 * (free - assigned) / n if n else None
            if n and not isclose(delta, float(row["delta_pp"]), abs_tol=.0001):
                raise ValueError(f"Difference inconsistent with hit counts: {key}")
            pairs[key] = delta, n
    expected = {(c, s, w) for c, seeds in COHORTS.items() for s in seeds for w in WAVES}
    if set(pairs) != expected:
        raise ValueError("Expected one historical and one mixed observation for each of 14 seeds")
    return pairs


def draw(folder=RESULTS):
    pairs = read_pairs(folder / "wave-pairs.csv")
    largest = max((abs(d) for d, _ in pairs.values() if d is not None), default=0)
    step = max(5, 5 * ceil(largest / 15))
    bound = step * max(1, ceil(largest / step))
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none",
                         "svg.hashsalt": "three-openings-seed-flips"})
    fig, ax = plt.subplots(figsize=(10.0, 7.8))
    fig.subplots_adjust(left=.15, right=.78, bottom=.18, top=.79)
    rows = []
    for cohort, seeds in COHORTS.items():
        gap = 0 if cohort == "pilot" else 1.9
        for seed in seeds:
            rows.append((cohort, seed, len(rows) + gap))
    ax.set(ylim=(rows[-1][2] + .65, -1.0), xlim=(-1.08 * bound, 1.08 * bound),
           xticks=range(-bound, bound + 1, step),
           yticks=[y for _, _, y in rows], yticklabels=[s for _, s, _ in rows])
    ax.spines[:].set_visible(False)
    ax.tick_params(axis="both", length=0, pad=7, labelcolor=INK, labelsize=10)
    ax.grid(axis="x", lw=.7, color="#dce3e3")
    ax.axvline(0, lw=1.4, color="#5b7377")
    ax.axhline(2.0, lw=.7, color="#c7d2d3")
    ax.set_xlabel("Free choice − same-item assignment (percentage points)", color=INK,
                  fontsize=11, labelpad=13)
    for y, label in ((-1.02, "Original 2 seeds"), (2.86, "Subsequent 12 seeds")):
        ax.text(-.17, y, label, transform=ax.get_yaxis_transform(), color=INK, va="center",
                fontsize=10, weight="bold", clip_on=False)

    for cohort, seed, y in rows:
        (old, n_old), (new, n_new) = (pairs[cohort, seed, w] for w in WAVES)
        if old is not None and new is not None:
            ax.plot([old, new], [y, y], color="#8fa3a5", lw=1.8, zorder=2)
        if old is not None:
            ax.plot(old, y, marker="o", ms=8.5, mec=HISTORICAL, mew=1.5, mfc="white", zorder=3)
        if new is not None:
            ax.plot(new, y, marker="D", ms=4.8, color=MIXED, zorder=4)
        for x, n in ((1.095, n_old), (1.225, n_new)):
            ax.text(x, y, str(n), transform=ax.get_yaxis_transform(), ha="center",
                    va="center", color=INK, fontsize=10, clip_on=False)
    for x, label in ((1.095, "Prior"), (1.225, "Repeat")):
        ax.text(x, -1.02, label, transform=ax.get_yaxis_transform(), fontsize=10,
                ha="center", va="center", color=INK, weight="bold", clip_on=False)
    fig.text(.881, .832, "Eligible pairs", color=INK, ha="center", fontsize=10)
    fig.text(.04, .943, "Asking what the question is", color=INK, fontsize=23, weight="bold")
    fig.text(.04, .904, "Japanese GPT-4.1 mini replies to “Can I ask you something?” by requested seed",
             color=INK, fontsize=12)
    handles = [Line2D([], [], ls="none", marker="o", mec=HISTORICAL, mfc="white",
                      mew=1.5, ms=8, label="Prior run"),
               Line2D([], [], ls="none", marker="D", color=MIXED, ms=5,
                      label="Intermixed repeat")]
    fig.legend(handles=handles, loc="center left", bbox_to_anchor=(.035, .855), ncol=2,
               frameon=False, columnspacing=1.5, handletextpad=.4)
    fig.text(.04, .067, "Positive values mean the question-content marker appeared more often in freely chosen replies.",
             fontsize=10, color=INK)
    fig.text(.04, .042, "Each wave includes valid matched pairs where the free reply chose the permission question.",
             fontsize=10, color=INK)
    target = folder / "seed-flips.svg"
    fig.savefig(target, metadata={"Date": None, "Title": "Seed-level reply contrasts"})
    plt.close(fig)
    target.write_text("\n".join(line.rstrip() for line in target.read_text(encoding="utf-8").splitlines()) + "\n",
                      encoding="utf-8")


if __name__ == "__main__":
    draw()
