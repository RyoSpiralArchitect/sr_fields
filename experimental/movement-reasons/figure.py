"""Plot complete six-way anchor settings and paired gaps in the rotated menus."""
import argparse
import csv
from io import StringIO
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

OUT = Path(__file__).resolve().parent / "results" / "analysis"
DIGIT, REASON, COPY = "#455872","#077771","#be6d2f"


def rows(name):
    with (OUT / (name+".csv")).open(newline="") as stream:
        return list(csv.DictReader(stream))


def draw(preview):
    mpl.rcParams.update({"svg.hashsalt":"movement-reasons", "svg.fonttype":"none",
                         "font.family":"DejaVu Sans", "font.size":10, "text.color":"#193242"})
    fig, axes = plt.subplots(2,2, figsize=(12.8,7.6))
    fig.subplots_adjust(top=.785,bottom=.14,left=.078,right=.965,hspace=.62,wspace=.22)
    fig.text(.055,.921,"Does asking for a reason change the choice?",fontsize=20,weight="bold")
    fig.text(.055,.867,"Japanese GPT-6 Luna   /   A puts stop–return first. B puts return first. Only those two lines swap.",
             color="#445c6b",fontsize=11)
    anchor = {(r["item"],r["task"],r["arm"]):r for r in rows("choices") if r["panel"]=="six_way"}
    tasks = (("digit","Number only",DIGIT), ("copy","Number + copy",COPY), ("reason","Number + reason",REASON))
    for ax, (item,label) in zip(axes[0], (("1","Turn right"),("4","Stop"))):
        ax.set_title(f"Original menu   /   {label}",loc="left",weight="bold",fontsize=12,pad=12)
        for i,(task,_,color) in enumerate(tasks):
            heights = [float(anchor[item,task,arm]["percent"]) for arm in "AB"]
            bars = ax.bar([i-.18,i+.18],heights,width=.31,color=color,zorder=2)
            bars[1].set_alpha(.5)
            ax.bar_label(bars,labels=[f"{arm}  {h:.1f}%" for arm,h in zip("AB",heights)],padding=4,fontsize=8.5)
        ax.set_ylim(0,max(5,ax.get_ylim()[1]*1.14))
        ax.set_xticks(range(3),[label for _,label,_ in tasks])
        ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    data = {(r["factor"],int(r["level"])):r for r in rows("contrasts")
            if r["panel"]=="layouts" and "forward_slot" in r["factor"]}
    limits = []
    for ax,side,label in zip(axes[1],("1","2"),("Turn right","Turn left")):
        ax.set_title(f"Slot 3   /   {label} rate in A minus B",loc="left",weight="bold",fontsize=12,pad=12)
        slots = list(range(4,8))
        for column,task,color,marker in (("before_gap_pp","Number only",DIGIT,"o"),
                                          ("after_gap_pp","Number + reason",REASON,"s")):
            values = [float(data["side"+side+"_forward_slot",i][column]) for i in slots]
            limits.extend(values)
            ax.plot(slots,values,label=task,color=color,lw=2,marker=marker,ms=6,zorder=3)
        ax.set_xticks(slots)
        ax.set_xlim(3.75,7.25)
        ax.axhline(0,color="#92a2a8",lw=1)
        ax.set_xlabel("Position of ‘Go forward’",labelpad=6)
    for ax in axes[1]:
        ax.set_ylim(min(0,min(limits))-3,max(0,max(limits))+4)
    axes[1,0].set_ylabel("Percentage points")
    handles,labels = axes[1,0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=2,loc="lower center",bbox_to_anchor=(.5,.017),frameon=False)
    for ax in axes.flat:
        ax.spines[:].set_visible(False)
        ax.grid(axis="y",color="#e1eaee")
        ax.tick_params(length=0,pad=6,colors="#526978")
    svg = StringIO()
    fig.savefig(svg,format="svg",metadata={"Date":None})
    (OUT/"comparison.svg").write_text("\n".join(line.rstrip() for line in svg.getvalue().splitlines())+"\n")
    if preview:
        fig.savefig(preview,dpi=100)
    plt.close(fig)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview",type=Path)
    draw(parser.parse_args().preview)
