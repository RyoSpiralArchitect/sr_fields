"""Plot free choices and the two controlled stop-then-move traces."""
import argparse
import csv
from io import StringIO
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "results" / "analysis"
LABELS = ("Turn right", "Turn left", "Go forward", "Stop", "Stop, then go forward", "Turn back", "Stop, then turn back")


def read(name):
    with (OUT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def main(preview=None):
    choices = [r for r in read("choice-counts.csv") if r["stratum"] == "all"]
    totals = {(r["target"],r["arm"]): r for r in read("continuation-totals.csv") if r["sample"] == "control"}
    mpl.rcParams.update({"svg.hashsalt": "seven-movement-summary", "svg.fonttype": "none",
                         "font.family":"DejaVu Sans","text.color":"#213539"})
    fig, (first, second) = plt.subplots(1, 2, figsize=(12, 4.9))
    fig.subplots_adjust(left=.16, right=.96, bottom=.23, top=.78, wspace=.61)
    first.set_title("Freely chosen action", loc="left", fontweight="bold", pad=12)
    for i, r in enumerate(choices):
        rate = float(r["percent_of_valid"])
        color = "#226f69" if r["action"] in ("5","7") else "#738c90"
        first.barh(i, rate, height=.57, color=color)
        first.text(rate+1.1,i,f"{r['selected']}  ({rate:.1f}%)",va="center",fontsize=9)
    first.set_yticks(range(7), LABELS,fontsize=9)
    first.invert_yaxis()
    first.set_xlim(0,117)
    first.set_xticks([0,25,50,75,100], ["0%","25%","50%","75%","100%"])
    first.set_xlabel(f"Among {int(choices[0]['valid']):,} valid free choices",fontsize=9)
    second.set_title("Actions narrated in the selected order",loc="left",fontweight="bold",pad=12)
    colors = ("#226f69","#c8885c","#d9dddc")
    arms = ("generic","number","quote")
    ys = (0,1,2,3.7,4.7,5.7)
    for i,(target,arm) in enumerate((t,a) for t in ("5","7") for a in arms):
        row=totals[target,arm]
        at=0
        for key,color in zip(("exact","other_trace","unresolved"),colors):
            n=int(row[key])
            second.barh(ys[i],n,left=at,height=.62,color=color)
            at+=n
        second.text(at+2,ys[i],f"{row['exact']}/{row['n']}",va="center",fontsize=9)
    second.set_ylim(6.4,-1.1)
    second.set_xlim(0,136)
    second.set_xticks([0,28,56,84,112])
    second.set_yticks(ys,["Generic","Number","Number + text"]*2,fontsize=9)
    second.text(0,-.67,"Stop, then go forward",fontsize=9,fontweight="bold")
    second.text(0,3.03,"Stop, then turn back",fontsize=9,fontweight="bold")
    second.set_xlabel("Controlled histories per condition",fontsize=9)
    handles=[plt.Rectangle((0,0),1,1,color=c) for c in colors]
    second.legend(handles,["Exact trace","Other trace","Unresolved"],loc="upper left",
                  bbox_to_anchor=(-.02,-.20),frameon=False,ncol=3,fontsize=8,handlelength=1,
                  columnspacing=.9)
    for ax in (first,second):
        ax.spines[["top","right","left"]].set_visible(False)
        ax.spines["bottom"].set_color("#bac6c6")
        ax.tick_params(length=0,pad=4)
    fig.suptitle("Seven movements in Japanese",x=.16,y=.96,ha="left",fontsize=17,fontweight="bold")
    svg=StringIO()
    fig.savefig(svg,format="svg",metadata={"Date":None})
    (OUT / "seven-movements.svg").write_text("\n".join(line.rstrip() for line in svg.getvalue().splitlines())+"\n")
    if preview:
        fig.savefig(preview,dpi=125)
    plt.close(fig)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--preview",type=Path)
    main(p.parse_args().preview)
