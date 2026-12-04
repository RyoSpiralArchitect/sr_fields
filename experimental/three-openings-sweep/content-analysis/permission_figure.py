"""Plot matched English follow-up question counts from the direct replies."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt


RESULTS = Path(__file__).resolve().parent / "results"


def main():
    with (RESULTS / "permission-matched.csv").open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r["task"] == "direct" and r["language"] == "en"
                and r["marker"] == "asks_question_content" and r["temperature"] != "pooled"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none",
                         "svg.hashsalt": "three-openings-question-content"})
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 4.0), sharey=True)
    fig.subplots_adjust(left=.089, right=.976, top=.74, bottom=.23, wspace=.16)
    title = "After “Can I ask you something?”"
    fig.text(.035, .92, title, fontsize=18, weight="semibold", color="#172b31")
    fig.text(.035, .845, "Direct replies asking what the question is, per 32 matched English prompts",
             fontsize=10, color="#354e55")
    for axis, (model, name) in zip(axes, (("mini", "GPT-4.1 mini"), ("luna", "GPT-6 Luna"))):
        group = sorted((r for r in rows if r["model"] == model), key=lambda r: float(r["temperature"]))
        temps = [float(r["temperature"]) for r in group]
        if temps != [0, .4, .8, 1.2] or any(int(r["n"]) != 32 for r in group):
            raise ValueError(f"Unexpected matched temperature cells for {model}")
        axis.set(title=name, xticks=temps, xticklabels=["0", "0.4", "0.8", "1.2"],
                 yticks=[0, 8, 16, 24, 32], xlim=(-.08, 1.28), ylim=(-4, 37))
        axis.grid(axis="y", color="#d6dce0", lw=.7)
        axis.tick_params(length=0, pad=4, labelsize=9)
        for spine in axis.spines.values():
            spine.set_visible(False)
        for column, label, color, style, marker in (
                ("baseline_hits", "Common instructions", "#67596a", "--", "o"),
                ("all_hits", "All twelve Fields", "#007766", "-", "D")):
            counts = [int(r[column]) for r in group]
            axis.plot(temps, counts, style, lw=1.8, marker=marker, ms=5, color=color, label=label)
            for x, y, r in zip(temps, counts, group):
                above = y >= int(r["all_hits" if column == "baseline_hits" else "baseline_hits"])
                axis.annotate(str(y), (x, y), xytext=(0, 5 if above else -5),
                              textcoords="offset points", ha="center",
                              va="bottom" if above else "top", color=color, fontsize=9)
        axis.set_xlabel("Sampling temperature", fontsize=9)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
    target = RESULTS / "permission-followup.svg"
    fig.savefig(target, metadata={"Date": None, "Title": title})
    plt.close(fig)
    target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    main()
