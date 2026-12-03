"""Render the balanced six-order results for every Field policy from the public summary."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
RESULT = HERE / "results"


def main():
    with (RESULT / "choice-distributions.csv").open(newline="") as stream:
        values = {
            (r["language"], r["policy"], int(r["option"])): r
            for r in csv.DictReader(stream)
            if r["kind"] == "content" and r["order"] == "*"
        }
    catalog = json.loads((HERE.parents[1] / "prompts/fields.json").read_text())
    policies = ["baseline", "all", *[r["id"] for r in catalog["fields"]]]
    plt.rcParams.update(
        {"svg.fonttype": "none", "svg.hashsalt": "three-prompts-choice", "font.family": "DejaVu Sans"}
    )
    fig, axes = plt.subplots(1, 2, figsize=(10.3, 7.45))
    fig.subplots_adjust(left=0.209, right=0.97, top=0.78, bottom=0.1, wspace=0.16)
    ink = "#18323b"
    fig.text(0.035, 0.935, "Which prompt does the model choose?", fontsize=23, color=ink, weight="bold")
    fig.text(
        0.036,
        0.88,
        "GPT-4.1 mini   ·   Six presentation orders   ·   48 requested seeds per order",
        fontsize=11,
        color=ink,
    )
    cmap = LinearSegmentedColormap.from_list(
        "choice", ["#f7faf8", "#bde0cf", "#58b0a4", "#086273", "#063347"]
    )
    for ax, lang, title in zip(axes, ["ja", "en"], ["Japanese", "English"]):
        data = [[float(values[lang, p, j]["eligible_pct"]) for j in (1, 2, 3)] for p in policies]
        ax.imshow(data, vmin=0, vmax=100, cmap=cmap, aspect="auto", interpolation="nearest")
        ax.set_title(title, fontsize=14, weight="bold", color=ink, pad=29)
        ax.set_xticks([0, 1, 2], ["What was there?", "What happened\nnext?", "A word to\nleave here"])
        ax.tick_params(
            axis="x",
            bottom=False,
            labelbottom=False,
            top=False,
            labeltop=True,
            length=0,
            pad=4,
            labelsize=9,
        )
        ax.set_yticks(
            range(len(policies)),
            ["Field-free", "All Fields", *policies[2:]] if lang == "ja" else [""] * len(policies),
        )
        ax.tick_params(axis="y", length=0, pad=7, labelsize=9)
        for spine in ax.spines.values():
            spine.set_visible(False)
        ax.axhline(1.5, color=ink, lw=1)
        for i, line in enumerate(data):
            for j, n in enumerate(line):
                ax.text(
                    j,
                    i,
                    f"{n:.1f}",
                    ha="center",
                    va="center",
                    fontsize=9.3,
                    color="white" if n >= 66 else "#172f38",
                )
    fig.text(
        0.036,
        0.036,
        "Cells show the percentage of eligible replies choosing each prompt. Each language and policy has 288 planned replies.",
        fontsize=9,
        color=ink,
    )
    target = RESULT / "choice-shares.svg"
    fig.savefig(target, metadata={"Date": None})
    target.write_text("\n".join(line.rstrip() for line in target.read_text().splitlines()) + "\n")
    plt.close(fig)


if __name__ == "__main__":
    main()
