"""Exploratory literal substring counts among stop-first histories."""
import csv
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analyze as a

TERMS = ["状況","安全","確認","情報","周囲","進む","立ち止ま"]


def run():
    a.s.configure()
    first = {r["id"]:r for r in a.completed("first")}
    why = {r["id"]:r for r in a.completed("why")}
    next_rows = a.completed("next")
    histories = {}
    for r in next_rows:
        if r["initial"]!="4" or r["path"]=="direct":
            continue
        if r["reason_id"]:
            text = why[r["reason_id"]]["text"]
        else:
            lines = [v.strip() for v in first[r["parent"]]["text"].splitlines() if v.strip()]
            text = lines[int(r["path"]=="digit_reason")]
        key = (a.cohort(r),r["path"],r["parent"])
        hist = histories.setdefault(key,dict(text=text))
        if hist["text"]!=text:
            raise ValueError("Reason changed across menu continuations")
        hist["same" if r["arm"]==r["second"] else "swap"] = r["item"]
    out = []
    for sample,path in sorted({(c,p) for c,p,_ in histories}):
        group = [h for (c,p,_),h in histories.items() if (c,p)==(sample,path)]
        for term in [""]+TERMS:
            subset = [h for h in group if term in h["text"]]
            for variant in ["same","swap"]:
                out.append(dict(sample=sample,path=path,term=term or "all",total=len(group),
                                histories=len(subset),order=variant,
                                **a.counts(h[variant] for h in subset if variant in h)))
    a.save("words",out)
    with (a.OUT / "pairs.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    examples = []
    for sample in ("free","scripted"):
        d = {k[2]:h for k,h in histories.items() if k[:2]==(sample,"delayed")}
        text, n = Counter(h["text"] for h in d.values()).most_common(1)[0]
        for r in rows:
            if r["parent"] in d and d[r["parent"]]["text"]==text:
                examples.append(dict(**r, repeats=n, text=text))
    a.save("repeated-reason",examples)


if __name__=="__main__":
    run()
