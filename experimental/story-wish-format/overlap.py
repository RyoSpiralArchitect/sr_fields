"""Supplementary questions about the same slots, with all missing blocks retained."""
import argparse
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import analysis as a
import criteria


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


def bilingual(data):
    """Two summaries of the directional switches on the 48-response support."""
    hosts={lang:data["main",lang] for lang in a.s.LANG}
    grid={k:{(h,*cond):v for h,g in hosts.items() for cond,v in g[k].items()}
          for k in hosts["en"]}
    styles={i:((i,1),) for i in a.STYLE}
    styles["separate_minus_inline"]=(("separate",1),("inline",-1))
    for form in (*a.s.FORMS,"mean"):
        forms=(form,) if form!="mean" else a.s.FORMS
        for style,edges in styles.items():
            for name in ("mixed_minus_same","ja_minus_en"):
                terms=[]
                for h,c,f,(i,weight) in product(a.s.LANG,a.s.LANG,forms,edges):
                    positive=(h!=c) if name=="mixed_minus_same" else (c=="ja")
                    terms.append(((h,f,c,i),weight if positive else -weight))
                yield dict(form=form,style=style,contrast=name,
                           **criteria.measure(grid,terms,2*len(forms)))


def joint(data):
    """Post hoc. In which settings did each direction gain or lose N?"""
    en,ja=(data["main",lang] for lang in ("en","ja"))
    pairs=[(u,ja[k]) for k,u in en.items() if all(u.values()) and all(ja[k].values())]
    for form,style in product(a.s.FORMS,a.STYLE):
        codes=Counter()
        for u,v in pairs:
            bits=[row[form,lang,style]=="N" for row,lang in
                  ((u,"en"),(u,"ja"),(v,"ja"),(v,"en"))]
            codes["".join(str(int(b)) for b in bits)]+=1
        yield dict(form=form,style=style,n=len(pairs),
                   en_gain=sum(m for code,m in codes.items() if code.startswith("01")),
                   ja_gain=sum(m for code,m in codes.items() if code.endswith("01")),
                   both_gain=codes["0101"],both_loss=codes["1010"],
                   **{"p"+code:codes[code] for code in (f"{i:04b}" for i in range(16))})


def tables(data):
    out=defaultdict(list)
    out["bilingual"]=list(bilingual(data))
    out["joint"]=list(joint(data))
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
