"""Draw the 72 signed changes on a fixed scale from the published sensitivity table."""
import argparse
import csv
from html import escape
from itertools import product
from pathlib import Path

OUT=Path(__file__).resolve().parent/"results"/"analysis"
DIRECTIONS=(("en","ja"),("ja","en"),("en","uk"),("uk","en"),("ja","uk"),("uk","ja"))
FORMS=("original","like","appear")
STYLES=("inline","quote","line","separate")
LABELS={
    "en":dict(title="When only the wish changes language",
              subtitle="Change in the share choosing the named object, in percentage points",
              wording=["Want to use","Would like","Want it to\nappear"],
              style=["Plain","Quotes","New line","Both"],
              guide="Each arrow fixes the host on the left. The wish changes from that language to the one on the right.",
              units="Matched settings",less="Less often",more="More often"),
    "ja":dict(title="願いの一文だけ、言語を替えると",
              subtitle="希望した品を使う案を選んだ割合の差（ポイント）",
              wording=["使いたい","使えたら","登場させたい"],
              style=["平文","引用","改行","改行＋引用"],
              guide="矢印の左が本文・指示・三択の言語。願いだけを左の言語から右の言語に替え、同じ書式で比較。",
              units="対応がそろった設定",less="減る",more="増える"),
    "uk":dict(title="Коли змінюється лише мова побажання",
              subtitle="Зміна частки відповідей зі згаданим предметом у відсоткових пунктах",
              wording=["Хочу\nвикористати","Хотілося б","Хочу, щоб\nз’явився"],
              style=["Без виділення","Лапки","Новий рядок","Обидва"],
              guide="Мова основного тексту завжди ліворуч. Лише побажання змінює мову за стрілкою. Формат той самий.",
              units="Повні набори",less="Рідше",more="Частіше")
}


def color(v):
    if v is None:
        return "#e8e7e2"
    light=(246,244,237)
    strong=(23,72,124) if v>=0 else (146,56,22)
    p=abs(v)/100
    return "#"+"".join(f"{round(l+p*(s-l)):02x}" for s,l in zip(strong,light))


def ink_color(v):
    channels=[int(color(v)[j:j+2],16)/255 for j in (1,3,5)]
    def light(x):
        return x/12.92 if x<=0.04045 else ((x+0.055)/1.055)**2.4
    luminance=sum(weight*light(channel) for weight,channel in zip((.2126,.7152,.0722),channels))
    return "#ffffff" if luminance<.2 else "#0a1926"


def signed(v):
    if v is None:
        return "–"
    if not v:
        return "0.0"
    digits=2 if abs(v)<0.05 else 1
    return f"{v:+.{digits}f}".replace("-","−")


def readings(rows):
    cells={}
    counts=set()
    for r in rows:
        if r["panel"]!="main":
            continue
        key=((r["host"],r["cue"]),r["form"],r["style"])
        n=int(r["n"])
        points=float(r["points"]) if r["points"] else None
        if key in cells or not 0<=n<=1440 or (points is None)!=(n==0):
            raise ValueError("Invalid figure row")
        if points is not None and not -100<=points<=100:
            raise ValueError("Invalid change")
        cells[key]=points
        counts.add(n)
    if set(cells)!=set(product(DIRECTIONS,FORMS,STYLES)) or len(counts)!=1:
        raise ValueError("Expected 72 changes on shared support")
    return cells,counts.pop()


def draw(lang,cells,n):
    t=LABELS[lang]
    ink="#182f43"
    gray="#455967"
    out=[f'<svg xmlns="http://www.w3.org/2000/svg" xml:lang="{lang}" viewBox="0 0 1160 924" '
         'width="1160" height="924" role="img" aria-labelledby="heading description">',
         f'<title id="heading">{t["title"]}</title>',
         f'<desc id="description">{t["subtitle"]}. {t["guide"]}</desc>',
         '<rect width="1160" height="924" rx="20" fill="#fffdf8"/>',
         '<g font-family="system-ui, -apple-system, sans-serif">']
    def text(x,y,value,size=19,weight=500,fill=ink,anchor="start"):
        out.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{fill}">{escape(value)}</text>')
    def rect(x,y,w,h,fill,r=8):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')
    text(32,40,"SR Fields    /    GPT-6 Luna",17,700,"#155686")
    text(1128,40,t["units"]+f"   {n:,} / 1,440",17,600,gray,"end")
    text(32,90,t["title"],39,700)
    text(32,126,t["subtitle"],23,500,gray)
    for i,(h,c) in enumerate(DIRECTIONS):
        x=335+130*i+9*(i//2)
        if i%2==0:
            rect(x,151,255,48,"#dcebf6" if i==0 else "#ffefba")
        text(x+62.5,184,h.upper()+" → "+c.upper(),23,700,ink,"middle")
    for j,f in enumerate(FORMS):
        y=207+202*j
        rect(26,y,147,189,"#f1efe6")
        words=t["wording"][j].splitlines()
        for line,word in enumerate(words):
            text(99.5,y+102+(2*line+1-len(words))*13,word,19,650,ink,"middle")
        for b,s in enumerate(STYLES):
            top=y+49*b
            text(185,top+28,t["style"][b],18,500,gray)
            for i,(h,c) in enumerate(DIRECTIONS):
                x=335+130*i+9*(i//2)
                v=cells[(h,c),f,s]
                label=f"{h}-{c}-{f}-{s}"
                out.append(f'<g id="{label}"><title>{label}   {signed(v)}</title>')
                rect(x,top,125,42,color(v))
                text(x+62.5,top+29,signed(v),23,650,ink_color(v),"middle")
                out.append("</g>")
    text(32,842,t["guide"],18,500,gray)
    text(33,893,t["less"],18,600,ink)
    text(1127,893,t["more"],18,600,ink,"end")
    for j,v in enumerate(range(-100,101,25)):
        x=171+j*92
        rect(x,866,86,39,color(v))
        text(x+43,892,str(v).replace("-","−"),19,650,ink_color(v),"middle")
    return "\n".join(out+["</g>","</svg>",""])


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode",choices=("write","check"))
    args=cli.parse_args()
    with (OUT/"sensitivity.csv").open(newline="") as src:
        cells,n=readings(csv.DictReader(src))
    for lang in LABELS:
        content=draw(lang,cells,n).encode()
        target=OUT/f"switch.{lang}.svg"
        if args.mode=="write":
            target.write_bytes(content)
        elif target.read_bytes()!=content:
            raise ValueError("Changed figure "+lang)


if __name__=="__main__":
    main()
