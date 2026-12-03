"""Draw the question-mark shares in the complete assignment coordinates."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


RESULTS = Path(__file__).resolve().parent / "results"
ARMS = [
    ("Free choice", "free_questions", "#00685e"),
    ("Same item assigned", "yoked_assigned_questions", "#486889"),
    ("Uniform assignment", "uniform_assigned_questions", "#815341"),
]


def draw(table, target):
    with table.open(encoding="utf-8", newline="") as stream:
        cells = {(r["model"], r["language"]): r for r in csv.DictReader(stream) if r["stratum"] == "overall"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none",
                         "svg.hashsalt": "assignment-questions"})
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 5.55), sharex=True, sharey=True)
    fig.subplots_adjust(left=.163, right=.973, top=.759, bottom=.176, hspace=.6, wspace=.13)
    title = "Question marks in direct replies"
    fig.text(.025, .936, title, fontsize=19, weight="semibold", color="#142e34")
    fig.text(.025, .864, "Share of answers containing a question mark, by source of the opening",
             fontsize=11, color="#36565b")
    for i, (model, model_name) in enumerate((("mini", "GPT-4.1 mini"), ("luna", "GPT-6 Luna"))):
        for j, (lang, lang_name) in enumerate((("ja", "Japanese"), ("en", "English"))):
            axis = axes[i, j]
            cell = cells[model, lang]
            n, assigned = int(cell["complete_quartets"]), int(cell["uniform_assigned_answers"])
            if n <= 0 or assigned != 3 * n:
                raise ValueError(f"Unexpected complete coordinate count for {model}/{lang}")
            axis.set_title(f"{model_name}  ·  {lang_name}", fontsize=11, loc="left", weight="semibold", pad=6)
            axis.set(xlim=(0, 100), ylim=(-.6, 2.6), xticks=[0, 25, 50, 75, 100],
                     xticklabels=["0%", "25%", "50%", "75%", "100%"],
                     yticks=[2, 1, 0], yticklabels=[r[0] for r in ARMS])
            axis.set_axisbelow(True)
            axis.grid(axis="x", color="#e1e5e7", lw=.7)
            axis.tick_params(length=0, labelsize=9, pad=5)
            for spine in axis.spines.values():
                spine.set_visible(False)
            for y, (_, key, color) in zip((2, 1, 0), ARMS):
                hits = int(cell[key])
                total = assigned if key == "uniform_assigned_questions" else n
                if not 0 <= hits <= total:
                    raise ValueError(f"Invalid question-mark count in {model}/{lang}/{key}")
                pct = 100 * hits / total
                axis.barh(y, pct, height=.72, color=color)
                inside = pct > 45
                axis.text(pct - 1.8 if inside else pct + 1.8, y, f"{pct:.1f}%  ({hits}/{total})",
                          ha="right" if inside else "left", va="center", fontsize=9,
                          color="white" if inside else "#263d43")
    fig.text(.025, .055, "Each panel uses the menus with all four answers available. Uniform assignment weights all "
             "three openings equally.", fontsize=9, color="#36565b")
    fig.savefig(target, metadata={"Date": None, "Title": title})
    plt.close(fig)
    target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    draw(RESULTS / "uniform-assignment.csv", RESULTS / "assignment-questions.svg")
