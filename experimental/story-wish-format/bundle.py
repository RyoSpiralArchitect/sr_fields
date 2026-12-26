"""Package the two story readers and their explicitly enumerated offline dependencies."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import sys
import tempfile
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
previous=import_module("story-intent-exchange.bundle")
DEST=HERE.parents[1]/".runs"/HERE.name/"share"/"sr-fields-story-wish.zip"
ROOT=f"experimental/{HERE.name}/"
FILES="""
README.md report.ja.md plan.md exploratory.md methods.md stimuli.json design-lock.json
study.py dispatch.py analysis.py criteria.py overlap.py wish_diagnostics.py verify.py reader.py template.html
reader.js check_reader.cjs bundle.py test_analysis.py test_study.py test_recount.py test_reader.py
results/wish/observations.csv results/wish/coverage.json results/analysis/explorer.html
""".split()
TABLES="""
support raw rates effects transitions tracking crossed positions reversal sensitivity
criteria overlap rewording bilingual joint digit_codes digit_readings order_patterns
""".split()
START="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>SR Fields · Two story experiments</title>
<style>
html{color:#172e32;background:#fbf9f2;font:17px/1.6 system-ui,sans-serif}
body{max-width:730px;margin:6vh auto;padding:18px}
a{color:#086956;text-underline-offset:3px}h1,h2{font-family:Georgia,serif;line-height:1.2}
article{margin:22px 0;padding:16px 22px;background:#d8ece4;border-radius:12px}
h2{font-size:23px;margin-top:8px}code{overflow-wrap:anywhere}
</style>
<h1>Does the wish need its own line?</h1>
<p>Extract this folder before opening the readers. The recorded replies work offline.</p>
<p lang="ja">フォルダ全体を展開すると、オフラインで実験をたどれます。</p>
<article>
<h2>Wording, language and format</h2>
<p><a href="@results/analysis/explorer.html#en/wish">Open reader</a> ·
<a lang="ja" href="@results/analysis/explorer.html#ja/wish">日英の観測室</a> ·
<a lang="ja" href="@results/analysis/explorer.html#ja/order">問い返しの位置</a></p>
<p><a href="@README.md">English note</a> · <a lang="ja" href="@report.ja.md">日本語ノート</a>
 · <a href="@methods.md">Methods</a> · <a href="@results/analysis/criteria.csv">Decision table</a></p>
</article>
<h2>Earlier experiment</h2>
<p><a href="experimental/story-intent-exchange/results/analysis/explorer.html#en">Opening or ending?</a> ·
<a lang="ja" href="experimental/story-intent-exchange/results/analysis/explorer.html#ja/swap">鍵は、物語の最後に戻る？</a></p>
<h2>Independent recount</h2>
<p>Python 3.12 · No API credential required.</p>
<code>cd @<br>python3 -B -I -S verify.py</code>
<p><a href="SHA256SUMS.txt">File hashes</a> · <a href="LICENSE">License</a> · <a href="NOTICE">Notice</a></p>
</html>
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
