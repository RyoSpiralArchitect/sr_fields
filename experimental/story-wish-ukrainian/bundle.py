"""Build the three story readers from an allowlist of public files."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
previous=import_module("story-wish-format.bundle")
DEST=HERE.parents[1]/".runs"/HERE.name/"share"/"sr-fields-story-ukrainian.zip"
ROOT=f"experimental/{HERE.name}/"
FILES="""
README.md report.ja.md report.uk.md plan.md exploration.md methods.md uk.json design-lock.json
bilingual-control.md control.py test_control.py
missing.md wish_missing.py test_missing.py
mirror.py exception.md
readback.py readback.md test_readback.py
wish_figure.py test_figure.py results/analysis/switch.ja.svg results/analysis/switch.en.svg results/analysis/switch.uk.svg
uk_study.py wish_grid.py wish_scores.py wish_structure.py wish_tables.py verify_uk.py
wish_reader.py reader.js template.html check_reader.cjs bundle.py
test_uk_study.py test_wish_tables.py test_uk_recount.py test_uk_reader.py
results/three/observations.csv results/three/coverage.json results/analysis/explorer.html
""".split()
TABLES="""
support raw rates transitions tracking positions order sensitivity criteria reciprocal
matrix format structure folds prediction digit_codes digit_readings control
components losses
mirror mirror_joint
order_history
review_order review_policy review_prediction
""".split()
START="""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>SR Fields · One wish, three languages</title>
<style>
html{color:#172e42;background:#f8f6ef;font:16px/1.6 system-ui,sans-serif}
body{max-width:820px;margin:4vh auto;padding:18px}
a{color:#115386;text-underline-offset:3px}
a:focus-visible{outline:2px solid #115386;outline-offset:3px}
header{display:flex;justify-content:space-between;border-bottom:1px solid;padding:8px 0}
h1,h2,header{font-family:Georgia,serif;line-height:1.16;font-weight:bold}
h1{font-size:clamp(34px,6vw,54px);letter-spacing:-.03em}
h2{font-size:22px;margin:6px 0}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(224px,100%),1fr));gap:12px}
article{background:#e2eef7;border-radius:16px;padding:18px;display:flex;flex-direction:column}
article:last-of-type{background:#ffefb5}
article p{margin:8px 0 16px}
article a:first-of-type{margin-top:auto;font-weight:650}
section{margin-top:30px}
code{overflow-wrap:anywhere}footer{margin-top:28px;border-top:1px solid #cccdc7}
</style></head>
<body><header><span>SR Fields</span><span>EN　JA　UK</span></header>
<h1>One wish, three languages</h1>
<main>
<article><h2>English</h2><p>Extract the folder first. All three readers work offline.</p>
<a href="@results/analysis/explorer.html#en/matrix">Open the grid</a>
<a href="@results/analysis/explorer.html#en/pairs">Both directions</a>
<a href="@results/analysis/explorer.html#en/order">Question position</a>
<a href="@results/analysis/explorer.html#en/focus">The exception</a>
<a href="@results/analysis/explorer.html#en/checks">Decision rules</a>
<a href="@results/analysis/switch.en.svg">All 72 changes</a>
<a href="@README.md">Research note</a></article>
<article lang="ja"><h2>日本語</h2><p>フォルダ全体を展開すると、三つの観測室をオフラインで読めます。</p>
<a href="@results/analysis/explorer.html#ja/matrix">言語の交換を見る</a>
<a href="@results/analysis/explorer.html#ja/pairs">往復と一巡</a>
<a href="@results/analysis/explorer.html#ja/order">問い返しの位置</a>
<a href="@results/analysis/explorer.html#ja/focus">一つの逆転を見る</a>
<a href="@results/analysis/explorer.html#ja/checks">判定を確かめる</a>
<a href="@results/analysis/switch.ja.svg">全72通りの差</a>
<a href="@report.ja.md">研究ノート</a></article>
<article lang="uk"><h2>Українська</h2><p>Розпакуйте всю теку. Дані трьох дослідів доступні без інтернету.</p>
<a href="@results/analysis/explorer.html#uk/matrix">Відкрити таблицю</a>
<a href="@results/analysis/explorer.html#uk/pairs">Обидва напрямки</a>
<a href="@results/analysis/explorer.html#uk/order">Місце запитання</a>
<a href="@results/analysis/explorer.html#uk/focus">Виняток із 72 порівнянь</a>
<a href="@results/analysis/explorer.html#uk/checks">Критерії</a>
<a href="@results/analysis/switch.uk.svg">Усі 72 зміни</a>
<a href="@report.uk.md">Нотатка</a></article>
</main>
<section>
<h2>Earlier experiments</h2>
<p><a href="experimental/story-wish-format/results/analysis/explorer.html#en/wish">Does the wish need its own line?</a>
 · <a lang="ja" href="experimental/story-wish-format/results/analysis/explorer.html#ja/wish">願いの書式と日英の交換</a></p>
<p><a href="experimental/story-intent-exchange/results/analysis/explorer.html#en">Opening or ending?</a>
 · <a lang="ja" href="experimental/story-intent-exchange/results/analysis/explorer.html#ja/swap">鍵は、物語の最後に戻る？</a></p>
</section>
<section>
<h2>Recount the choices</h2>
<p><a href="@plan.md">Plan</a> · <a href="@exploration.md">Exploration</a> · <a href="@methods.md">Methods</a>
 · <a href="@results/analysis/criteria.csv">Decisions</a> · <a href="@results/three/coverage.json">Coverage</a></p>
<p>Python 3.12 · No API credential required.</p>
<code>cd @<br>python3 -B -I -S verify_uk.py</code>
</section>
<footer><p><a href="SHA256SUMS.txt">File hashes</a> · <a href="LICENSE">License</a> · <a href="NOTICE">Notice</a></p></footer>
</body></html>
""".replace("href=\"@","href=\""+ROOT).replace("cd @","cd "+ROOT.rstrip("/"))


def files():
    data=previous.files()
    data.pop("SHA256SUMS.txt")
    data["index.html"]=START.encode()
    for rel in FILES+[f"results/analysis/{s}.csv" for s in TABLES]:
        path=HERE/rel
        if not path.is_file() or path.resolve()!=path or not path.is_relative_to(HERE) or ROOT+rel in data:
            raise ValueError(f"Unexpected path {rel}")
        data[ROOT+rel]=path.read_bytes()
    data["SHA256SUMS.txt"]="".join(sha256(data[name]).hexdigest()+"  "+name+"\n"
                                    for name in sorted(data)).encode()
    return data


def write(destination=DEST):
    data=files()
    destination.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        path=Path(tmp)/destination.name
        with zipfile.ZipFile(path,"x") as archive:
            for name,content in sorted(data.items()):
                entry=zipfile.ZipInfo(name)
                entry.create_system=3
                entry.external_attr=0o100644<<16
                archive.writestr(entry,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() or any(archive.read(k)!=v for k,v in data.items()):
                raise ValueError("Invalid archive")
        if destination.exists():
            if destination.read_bytes()!=path.read_bytes():
                raise FileExistsError("Keep the previous export before building a changed study")
        else:
            path.replace(destination)
    return dict(name=destination.name,entries=len(data),sha256=sha256(destination.read_bytes()).hexdigest())


if __name__=="__main__":
    print(write())
