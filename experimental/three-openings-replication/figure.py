"""Plot paired percentage-point differences from the archived seed-stratified tables."""
import csv
from itertools import product
from math import ceil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D


RESULTS = Path(__file__).resolve().parent / "results"
CELLS = (("mini", "ja"), ("mini", "en"), ("luna", "ja"), ("luna", "en"))
COLORS = {"pilot": "#a55c29", "replication": "#007068"}
HEADINGS = (
    ("Asking what the question is", "Free reply − same-item assigned reply"),
    ("Choosing the no-errand line", "Controlled reason − free reply"),
    ("Choosing the no-errand line", "Legacy reason − free reply"),
)


def read_counts(folder):
    series = {}
    for filename in ("answer-pairs.csv", "selection-pairs.csv"):
        with (folder / filename).open(encoding="utf-8", newline="") as source:
            for row in csv.DictReader(source):
                if row["stratum"] not in ("overall", "seed"):
                    continue
                if filename == "answer-pairs.csv":
                    if (row["sample"], row["item"], row["marker"]) != ("all", "1", "asks_question_content"):
                        continue
                    panel, cohort = 0, row["study"]
                    plus, minus, published = "free_hits", "assigned_hits", "free_minus_assigned_pp"
                else:
                    if row["left_arm"] != "free" or row["item"] != "2":
                        continue
                    panel = {"reason": 1, "legacy_reason": 2}[row["right_arm"]]
                    cohort = "replication"
                    plus, minus, published = "right_hits", "left_hits", "right_minus_left_pp"
                n, a, b = (int(row[k]) for k in ("paired", plus, minus))
                gap = (100 * (a - b) / n) if n else None
                if not (0 <= a <= n and 0 <= b <= n) or (gap is None) != (row[published] == ""):
                    raise ValueError(f"Invalid counts in {filename}")
                if n and round(gap, 4) != float(row[published]):
                    raise ValueError(f"Published difference does not match counts in {filename}")
                key = panel, (row["model"], row["language"]), cohort
                cell = series.setdefault(key, {})
                label = row["value"]
                if label in cell:
                    raise ValueError(f"Duplicated plotted coordinate {key} {label}")
                cell[label] = gap, n
    expected = {(p, c, s) for p, c, s in product(range(3), CELLS, COLORS) if p == 0 or s == "replication"}
    if set(series) != expected:
        raise ValueError("Incomplete plot inventory")
    for (_, _, cohort), cell in series.items():
        seeds = range(96201, 96203) if cohort == "pilot" else range(97401, 97413)
        if set(cell) != {"all", *map(str, seeds)} or cell["all"][1] != sum(cell[str(s)][1] for s in seeds):
            raise ValueError("Pooled and per-seed denominators disagree")
    return series


def draw(folder=RESULTS):
    series = read_counts(folder)
    largest = max(abs(gap) for cell in series.values() for gap, _ in cell.values() if gap is not None)
    bound = max(10, 10 * ceil(largest / 10))
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none", "svg.hashsalt": "seed-contrasts-v1"})
    fig, axes = plt.subplots(1, 3, figsize=(12.9, 5.7), sharex=True, sharey=True)
    fig.subplots_adjust(left=.116, right=.975, top=.72, bottom=.21, wspace=.17)
    title = "Paired contrasts across requested seeds"
    fig.text(.021, .942, title, fontsize=19, weight="semibold", color="#173238")
    handles = [Line2D([], [], color=c, lw=3, label=name) for c, name in
               ((COLORS["pilot"], "Pilot (2 seeds)"), (COLORS["replication"], "Replication (12 seeds)"))]
    handles.extend([Line2D([], [], marker="o", color="#c1c8c9", mec="#5a7276", lw=0, ms=4.7, label="One seed"),
                    Line2D([], [], marker="D", color="#24464c", lw=0, ms=6, label="Pooled")])
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(.014,.922), frameon=False,
               ncol=4, fontsize=10, columnspacing=1.9, handletextpad=.6)
    for p, axis in enumerate(axes):
        axis.set(xlim=(-1.08*bound, 1.08*bound), ylim=(-.48, 3.54),
                 xticks=[-bound, -bound/2, 0, bound/2, bound], yticks=[3, 2, 1, 0])
        axis.set_yticklabels(["GPT-4.1 mini\nJapanese", "GPT-4.1 mini\nEnglish",
                              "GPT-6 Luna\nJapanese", "GPT-6 Luna\nEnglish"])
        axis.grid(axis="x", color="#e1e7e7", lw=.7)
        axis.axvline(0, color="#879697", linewidth=1.0)
        axis.set_axisbelow(True)
        axis.tick_params(labelsize=9, length=0, pad=5)
        for spine in axis.spines.values():
            spine.set_visible(False)
        axis.set_title(HEADINGS[p][0], fontsize=12.3, loc="left", weight="semibold", pad=28, color="#173238")
        axis.text(0, 1.045, HEADINGS[p][1], transform=axis.transAxes, fontsize=9.3, color="#41595d")
        for idx, cell in enumerate(CELLS):
            y = 3 - idx
            for cohort in (("pilot", "replication") if p == 0 else ("replication",)):
                values = series[p, cell, cohort]
                color = COLORS[cohort]
                center = y + (.045 if cohort == "pilot" else -.21) if p == 0 else y-.06
                seeds = [gap for s, (gap, _) in sorted(values.items()) if s != "all" and gap is not None]
                # Distinct vertical offsets expose overlapping seeds without changing their pp values.
                offsets = [(i - (len(seeds)-1)/2) * .021 for i in range(len(seeds))]
                axis.scatter(seeds, [center + o for o in offsets], s=15, facecolor="white", edgecolor=color,
                             lw=.9, zorder=3)
                gap, n = values["all"]
                if gap is not None:
                    axis.scatter(gap, center, marker="D", s=33, color=color, edgecolors="white", lw=.6, zorder=4)
                label = f"{gap:+.1f}  (n={n})" if n else "No eligible pairs"
                x = .52 if p == 0 and cohort == "replication" else .012
                axis.text(x, y+.27, label, transform=axis.get_yaxis_transform(), color=color, fontsize=8.6)
            if idx < 3:
                axis.axhline(y-.45, color="#eaf0f0", lw=.55, zorder=0)
    fig.text(.548, .128, "Paired difference (percentage points)", ha="center", fontsize=11)
    fig.text(.022, .062, "Left: paired answers to the ask opening chosen under free reply. Center and right: "
             "paired menus with a recorded choice in both tasks.", fontsize=9, color="#41595d")
    fig.text(.022, .027, "Labels show pooled percentage-point differences and eligible pair counts. Each seed "
             "spans both Field settings, four temperatures and six menu orders.", fontsize=9, color="#41595d")
    target = folder / "seed-contrasts.svg"
    fig.savefig(target, metadata={"Date": None, "Title": title})
    plt.close(fig)
    target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    draw()
