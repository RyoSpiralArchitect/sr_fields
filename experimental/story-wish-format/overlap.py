"""Supplementary questions about the same slots, with all missing blocks retained."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analysis as a


def signatures(rows,f):
    go=back=0
    patterns=Counter()
    for r in rows:
        def choices(c):
            return tuple(r[f,c,i]=="N" for i in a.STYLE)
        en,ja=choices("en"),choices("ja")
        go+=all(ja) and not any(en)
        back+=all(en) and not any(ja)
        if ja[0] and not en[0]:
            patterns[en[1:]]+=1
    n=sum(patterns.values())
    counts={f"en_{name}":sum(num for bits,num in patterns.items() if bits[idx])
            for idx,name in enumerate(a.STYLE[1:])}
    return dict(n=len(rows),only_ja_all_formats=go,only_en_all_formats=back,
                plain_ja_only=n,**counts,any_marked_en=n-patterns[0,0,0],
                **{"pattern_"+"".join(map(str,b)):patterns[b] for b in product((0,1),repeat=3)})


def tables(data):
    out=defaultdict(list)
    for (p,h),grid in data.items():
        for sub,group in a.subsets(list(grid.items()),("obj","temp","order","policy","seed")):
            full=[r for k,r in group if all(r.values())]
            meta=dict(panel=p,host=h,**sub,planned=len(group))
            for f in a.forms(p):
                out["overlap"].append(dict(**meta,form=f,**signatures(full,f)))
            for f,g in combinations(a.forms(p),2):
                for cue,style in product(a.s.LANG,a.STYLE):
                    path=a.transition((r[f,cue,style],r[g,cue,style]) for r in full)
                    out["rewording"].append(dict(**meta,cue=cue,style=style,from_form=f,to_form=g,**path))
    return out


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","check"))
    args=cli.parse_args()
    a.s.configure()
    a.save(tables(a.grid_from(a.s.verified()[0].values())),args.mode)
