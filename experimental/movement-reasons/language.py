"""Exploratory literal cue counts in the model's requested second line."""
from collections import Counter
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import summarize as s

# Overlapping indicators. A match reports wording, not a judged mental state.
CUES = {
    "safety": r"安全|危険|リスク",
    "check": r"確認|確かめ|見渡|見回|把握",
    "missing_context": r"分からな|わからな|わかりません|分かりません|不明|情報がな|情報はな|示されていな|指定されていな|決まっていな",
    "natural": r"自然|素直|シンプル|単純|簡潔",
    "writing": r"次のターン|一文|描写|文章|書きやす|表現しやす|説明しやす|記述しやす",
    "menu": r"選択肢|候補|[1-7１-７]番|順番|最初に目",
}


def analyze(rows, panels):
    formats = []
    for (task,), subset in sorted(s.groups(rows,["task"]).items()):
        valid = [r for r in subset if r["item"]]
        formats.append(dict(task=task, attempted=len(subset), valid=len(valid),
                            second_present=sum(bool(r["second"]) for r in valid),
                            strict=sum(r["strict"] for r in valid)))
    s.write("formats",formats)
    s.write("cue-patterns",[dict(cue=k,pattern=v) for k,v in CUES.items()])
    table, examples = [], []
    for panel, blocks in panels.items():
        valid = [b for b in blocks if s.complete(b)]
        reasons = [b["variants"]["reason",arm] for b in valid for arm in "AB"]
        for code in ("all",*s.LABELS):
            for arm in ("all","A","B"):
                group = [r for r in reasons if (arm=="all" or r["arm"]==arm)
                         and (code=="all" or r["item"]==code)]
                texts = [r["second"] for r in group if r["second"]]
                hits = {cue:sum(bool(re.search(pattern,text)) for text in texts)
                        for cue,pattern in CUES.items()}
                table.append(dict(panel=panel, item=code, arm=arm, choices=len(group),
                                  texts=len(texts), distinct=len(set(texts)), **hits))
                if arm=="all" and code!="all" and texts:
                    counts = Counter(texts)
                    for text, n in sorted(counts.items(),key=lambda pair:(-pair[1],pair[0]))[:3]:
                        example = min(r["id"] for r in group if r["second"]==text)
                        examples.append(dict(panel=panel,item=code,n=n,text=text,example=example))
    s.write("reason-cues",table)
    s.write("common-reasons",examples)


if __name__=="__main__":
    rows = s.verified()
    s.OUT.mkdir(exist_ok=True)
    analyze(rows,s.panels(s.blocks(rows)))
