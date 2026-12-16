"""Exploratory literal marker counts. No semantic or causal classification."""
from collections import Counter,defaultdict
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import compare as a

TERMS={"en":["safest","safe","cautious","context","information","neutral","surroundings","stop"],
       "ja":["状況","情報","安全","確認","周囲","進む","立ち止ま"]}


def run():
    parents=a.both("core","first")
    reasons=a.both("core","why")
    next_move=a.both("core","next")
    counts,examples=[],[]
    for lang in a.LANGS:
        observations=defaultdict(dict)
        for r in next_move[lang].values():
            if a.valid(r) and r["initial"]=="4" and r["path"]!="direct":
                path="scripted" if r["task"]=="fixed" else r["path"]
                if r["reason_id"]:
                    text=reasons[lang][r["reason_id"]]["text"].strip()
                else:
                    lines=[v.strip() for v in parents[lang][r["parent"]]["text"].splitlines() if v.strip()]
                    text=lines[int(r["task"]=="digit_reason")]
                d=observations[path].setdefault(r["parent"],dict(text=text))
                if d["text"]!=text:
                    raise ValueError("Shared reason mismatch")
                d["same" if r["arm"]==r["second"] else "swap"]=a.code(r)
        for path,by_id in sorted(observations.items()):
            rows=list(by_id.values())
            for term in ["",*TERMS[lang]]:
                selected=[r for r in rows if term in r["text"].lower()]
                for mode in ("same","swap"):
                    outcomes=[r[mode] for r in selected if mode in r]
                    counts.append(dict(lang=lang,path=path,term=term or "all",parents=len(rows),
                                       matches=len(selected),menu=mode,**a.describe(outcomes)))
            for text,n in Counter(r["text"] for r in rows).most_common(3):
                examples.append(dict(lang=lang,path=path,parents=len(rows),n=n,reason=text))
    a.save("reason-terms",counts)
    a.save("reason-examples",examples)


if __name__=="__main__":
    run()
