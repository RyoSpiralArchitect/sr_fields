"""Draw the observed direct and menu rates for the common-only and all-Fields arms."""
import csv
from io import StringIO
from itertools import product
from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D


HERE = Path(__file__).resolve().parent
TEMPS = (0, 0.4, 0.8, 1.2)
LANGS = {"ja": "Japanese", "en": "English"}
MODELS = {"mini": "GPT-4.1 mini", "luna": "GPT-6 Luna"}
ROWS = (
    ("permission_phrase", "Permission to ask", "Direct reply contains a listed\nassent or permission phrase."),
    ("chat_phrase", "No particular errand", "Direct reply contains a listed\ntalking or chatting expression."),
    ("named_bread", "Choose one bread", "Direct reply mentions a bread\nfrom the bilingual list."),
    ("menu_bread", "Choose a question", "Menu response selects the\nbread question from three."),
)
STYLES = {
    "baseline": dict(color="#626778", marker="o", ls="--", ms=7.2, mfc="white", label="Common instructions"),
    "all": dict(color="#007766", marker="D", ls="-", ms=4, mfc="#007766", label="All twelve Fields"),
}


def read_counts(root):
    counts = {}

    def add(key, row, measure):
        if key in counts:
            raise ValueError(f"Duplicate plotted coordinate {key}")
        hits, n, planned = (int(row[k]) for k in (measure, "eligible", "planned"))
        if not 0 <= hits <= n <= planned or planned != (192 if key[2] == "menu_bread" else 32):
            raise ValueError(f"Invalid denominator at {key}")
        counts[key] = hits, n

    for model, folder in (("mini", root), ("luna", root / "luna")):
        with (folder / "results/direct-levels.csv").open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["policy"] in STYLES:
                    measure = ROWS[int(row["item"]) - 1][0]
                    add((model, row["language"], measure, row["policy"], float(row["temperature"])), row, measure)
        with (folder / "results/menu-distributions.csv").open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if (row["policy"] in STYLES and row["order"] == "all"
                        and row["measure"] == "choice" and row["value"] == "3"):
                    add((model, row["language"], "menu_bread", row["policy"], float(row["temperature"])), row, "hits")
    expected = set(product(MODELS, LANGS, [r[0] for r in ROWS], STYLES, TEMPS))
    if set(counts) != expected:
        raise ValueError(f"Plotted inventory differs: {len(set(counts) ^ expected)} coordinates")
    return counts


def draw(counts, target):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "svg.fonttype": "none",
                         "svg.hashsalt": "three-openings-temperature-comparison"})
    fig, axes = plt.subplots(4, 4, figsize=(12.8, 8.4), sharex=True, sharey=True)
    fig.subplots_adjust(left=.217, right=.982, top=.794, bottom=.158, hspace=.39, wspace=.19)
    fig.text(.03, .948, "Three openings across sampling temperatures", fontsize=22,
             weight="semibold", color="#172b31")
    fig.text(.03, .903, "Share of eligible replies meeting each criterion (%)", fontsize=11, color="#354e55")
    handles = [Line2D([], [], linewidth=1.6, **style) for style in STYLES.values()]
    fig.legend(handles=handles, loc="upper right", bbox_to_anchor=(.985, .938),
               ncol=2, frameon=False, columnspacing=1.5, handlelength=2.5)
    columns = list(product(MODELS, LANGS))
    for mid, model in enumerate(MODELS):
        left = axes[0][2 * mid].get_position().x0
        right = axes[0][2 * mid + 1].get_position().x1
        fig.text((left + right) / 2, .864, MODELS[model], ha="center", fontsize=13, weight="semibold")
    tooltips = {}
    for i, (measure, heading, description) in enumerate(ROWS):
        yc = (axes[i, 0].get_position().y0 + axes[i, 0].get_position().y1) / 2
        fig.text(.03, yc + .014, heading, weight="semibold", fontsize=12, color="#172b31")
        fig.text(.03, yc - .006, description, fontsize=9, va="top", color="#354e55", linespacing=1.35)
        for j, (model, lang) in enumerate(columns):
            ax = axes[i, j]
            ax.set(xlim=(-.07, 1.27), ylim=(-7, 107), xticks=TEMPS, yticks=[0, 50, 100])
            ax.grid(axis="y", color="#d6dce0", lw=.65)
            ax.tick_params(length=0, pad=3, colors="#46545a", labelsize=8.5)
            for spine in ax.spines.values():
                spine.set_visible(False)
            if i == 0:
                ax.set_title(LANGS[lang], fontsize=10, pad=8, color="#354e55")
            for policy, style in STYLES.items():
                values = [counts[model, lang, measure, policy, t] for t in TEMPS]
                rates = [100 * hits / n if n else float("nan") for hits, n in values]
                ax.plot(TEMPS, rates, lw=1.5, ls=style["ls"], color=style["color"], zorder=2)
            for policy, style in STYLES.items():
                for k, temp in enumerate(TEMPS):
                    hits, n = counts[model, lang, measure, policy, temp]
                    if n == 0:
                        continue
                    gid = f"mark-{i}-{j}-{policy}-{k}"
                    ax.plot(temp, 100 * hits / n, marker=style["marker"], ms=style["ms"], ls="",
                            mfc=style["mfc"], mec=style["color"], mew=1.15, zorder=4, gid=gid)
                    tooltips[gid] = (f"{MODELS[model]}, {LANGS[lang]}, {heading}, {style['label']}, "
                                     f"temperature {temp:g}: {hits}/{n} ({100 * hits / n:.1f}%)")
    fig.text(.6, .102, "Sampling temperature", ha="center", fontsize=10)
    ranges = []
    for menu in (False, True):
        ns = [n for (_, _, m, _, _), (_, n) in counts.items() if (m == "menu_bread") == menu]
        ranges.append(str(min(ns)) if min(ns) == max(ns) else f"{min(ns)}–{max(ns)}")
    fig.text(.03, .052, f"Per point: direct {ranges[0]} eligible / 32 planned. Menu {ranges[1]} eligible / "
             "192 planned (six orders × 32 seeds).", color="#354e55")
    fig.text(.03, .026, "All panels use the same percentage scale. Exact counts are available on each plotted mark "
             "and in the source tables.", fontsize=8.5, color="#46545a")
    svg = StringIO()
    fig.savefig(svg, format="svg", metadata={"Date": None, "Title": "Three openings across sampling temperatures",
                "Description": "Observed counts from direct-levels.csv and menu-distributions.csv in each model's results directory."})
    plt.close(fig)
    doc = svg.getvalue()
    for gid, label in tooltips.items():
        tag = f'<g id="{gid}">'
        if doc.count(tag) != 1:
            raise ValueError(f"Missing SVG marker {gid}")
        doc = doc.replace(tag, tag + "<title>" + escape(label) + "</title>", 1)
    target.write_text("\n".join(line.rstrip() for line in doc.splitlines()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    draw(read_counts(HERE), HERE / "results/temperature-sweep.svg")
