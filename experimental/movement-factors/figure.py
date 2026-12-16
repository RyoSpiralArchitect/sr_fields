"""Show matched order effects and held-out predictive gains."""
import argparse
import csv
from io import StringIO
from pathlib import Path
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.font_manager import fontManager

OUT = Path(__file__).resolve().parent / "results" / "analysis"
FAMILIES = ("stand","feet","halt","brief")
NAMES = ("立ち止まって", "足を止めて", "一時停止して", "一旦停止して")
MODELS = ("settings","order","meaning","length","overlap","three","full")


def read(name):
    with (OUT / (name+".csv")).open(encoding="utf8",newline="") as stream:
        return list(csv.DictReader(stream))


def draw(preview):
    mpl.rcParams.update({"svg.hashsalt":"movement-factors","svg.fonttype":"none",
                         "font.family":"DejaVu Sans","font.size":10,"text.color":"#183742"})
    fonts = {f.name for f in fontManager.ttflist}
    japanese = next((x for x in ("Hiragino Sans","Noto Sans CJK JP","Yu Gothic") if x in fonts), None)
    labels = NAMES if japanese else ("Stand","Feet","Halt","Brief")
    teal, violet, grey = "#057469","#684793","#536a74"
    fig = plt.figure(figsize=(13,7.5))
    fig.text(.05,.92,"When the two return options swap places",fontsize=20,weight="bold")
    fig.text(.05,.87,"Japanese GPT-6 Luna    /    Right turn in slot 3    /    Common instructions and all Fields pooled",color=grey)
    left = fig.add_axes([.165,.21,.315,.54])
    right = fig.add_axes([.68,.21,.27,.54])
    fig.text(.05,.79,"Right-turn rate gap by wording",weight="bold",fontsize=14)
    fig.text(.55,.79,"Prediction on unseen wording families",weight="bold",fontsize=14)
    for ax in (left,right):
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0,pad=8,colors=grey)
        ax.set_axisbelow(True)
        ax.grid(axis="x",color="#e1e7e8")
        ax.axvline(0,lw=1,color="#84989b")
    cells = {r["levels"]:float(r["D_pp"]) for r in read("combinations") if r["factors"]=="family/style"}
    for idx,(style,label,color) in enumerate((("compact","Compact",teal),("kana","Kana",violet),
                                              ("there","With そこで" if japanese else "With locative","#b56a21"))):
        values = [cells[family+"/"+style] for family in FAMILIES]
        left.scatter(values,[i+(idx-1)*.18 for i in range(4)],s=53,marker=("o","s","D")[idx],
                     label=label,color=color,zorder=3)
    left.set_yticks(range(4), labels, fontfamily=japanese or "DejaVu Sans",fontsize=11)
    left.set_ylim(3.54,-.54)
    left.margins(x=.12)
    left.set_xlabel("Modified first minus bare first (percentage points)",labelpad=12)
    left.legend(frameon=False,ncol=3,loc="lower left",bbox_to_anchor=(-.39,-.32),
                prop={"family":japanese or "DejaVu Sans","size":9},handletextpad=.3,columnspacing=1.4)
    scores = {(r["model"],r["test_family"]):float(r["log_loss"]) for r in read("held-out-scores")}
    for i, model in enumerate(MODELS):
        gains = [1000*(scores["order",f]-scores[model,f]) for f in FAMILIES]
        avg = 1000*(scores["order","pooled"]-scores[model,"pooled"])
        right.plot([min(gains),max(gains)],[i,i],color="#bfd0d3",lw=2)
        right.scatter(gains,[i]*4,color="#84999f",s=19,zorder=2)
        right.scatter([avg],[i],color=teal if avg>=0 else violet,s=52,zorder=3,marker="D")
    right.set_yticks(range(7),["Settings only","Add order","Order + stop","Order + length",
                                "Order + overlap","All three","All + script & verbs"])
    right.set_ylim(6.55,-.55)
    right.margins(x=.10)
    right.set_xlabel("Log loss reduction vs order model (×1,000)",labelpad=12)
    fig.text(.55,.062,"Diamond = pooled gain. Dots = four held-out families. Higher is better.",fontsize=9,color=grey)
    svg=StringIO()
    fig.savefig(svg,format="svg",metadata={"Date":None})
    (OUT/"factor-summary.svg").write_text("\n".join(line.rstrip() for line in svg.getvalue().splitlines())+"\n")
    if preview:
        fig.savefig(preview,dpi=100)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview",type=Path)
    draw(parser.parse_args().preview)
