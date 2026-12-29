"""Export the reader, choice ledgers and offline checks from an explicit file list."""
from hashlib import sha256
from pathlib import Path
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PARENT = "experimental/story-intent-exchange/"
DEST = ROOT / ".runs/story-intent-exchange/share/sr-fields-story-exchange.zip"

# Only public research files from the repository. No journals, keys or provider responses.
DEPENDENCIES = """
LICENSE NOTICE
prompts/base.en.md prompts/base.ja.md prompts/fields.json prompts/presets.json
runtime/field_observatory/__init__.py runtime/field_observatory/prompts.py
""".split()
SIBLINGS = """
correction-scope-echo/prepare.py correction-scope-echo/scoring.md
correction-scope-live/live.py correction-scope-live/protocol.json
correction-scope-live/reader-instructions.md correction-scope-live/readers.py
correction-scope-live/transport.py
first-response-pairs/prompts.json first-response-pairs/study.py
ground-body-six/analyze.py ground-body-six/design-lock.json ground-body-six/plan.md
ground-body-six/prompts.json ground-body-six/study.py ground-body-six/README.md
ground-body-six/report.ja.md
movement-cross/cross.py movement-english/core.py movement-fields/fields.py
movement-history/history.py movement-menu/menu.py movement-next/study.py
movement-pairs/pairs.py movement-stop-lines/sweep.py
reading-size-and-choice-notice/collection.py reading-size-and-choice-notice/design.py
reading-size-and-choice-notice/run.py
seven-movements/collect.py seven-movements/movements.py
seven-movements/protocol.json seven-movements/reader.md
three-openings-assignment/design.py three-openings-replication/design.py
three-openings-sweep/luna/design-lock.json three-openings-sweep/run.py
three-questions-choice/protocol.json three-questions-choice/run.py
""".split()
INTERIM = """
a.csv b.csv c.csv d.csv coverage.json checks.csv comparisons.csv counts.csv
explorer.html matched_arms.csv matched_orders.csv screen.csv story_orders.csv
story_rows.csv support.csv
""".split()
STUDY = """
README.md report.ja.md plan.md exploration.md methods.md cues.json design-lock.json
exchange.py story.py retake.py diagnostics.py repeatability.py verify.py reader.py
template.html test_exchange.py test_retake.py test_diagnostics.py bundle.py
""".split()
TABLES = """
primary splits languages factorial transitions tracking order_pairs policies menus
tests suggestion mention paths rates bootstrap coverage overlap six opening single
cue_changes mixed_gap question_position tracking_changes alternatives retake_alternatives sequence repeated_slots
repeated_pairs original_eight repeatability
""".split()
START = """<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SR Fields · Story exchange</title>
<style>body{background:#fbf9f2;color:#172e32;font:17px/1.7 system-ui,sans-serif;max-width:680px;margin:6vh auto;padding:18px}a{color:#086956}code{overflow-wrap:anywhere}h1{font-family:Georgia,serif}</style>
<h1>鍵は、物語の最後に戻る？</h1>
<p><a href="@results/analysis/explorer.html#ja">日本語の観測室</a>　·　
<a href="@results/analysis/explorer.html#en">English reader</a></p>
<p><a href="@results/analysis/explorer.html#ja/swap">英語に日本語を一文</a>　·　
<a href="@results/analysis/explorer.html#ja/eight">同じ8件を撮り直す</a></p>
<p>フォルダごと展開すると、オフラインで閲覧できます。研究ノートは
<a href="@report.ja.md">日本語</a>と<a href="@README.md">英語</a>で収録しました。</p>
<p lang="en">Extract the full folder before opening the reader. The collection includes the study,
its public dependencies and the earlier checkpoint. The private API journals and unrelated
studies are outside this archive. See <a href="@methods.md">methods</a> for further offline checks.</p>
<p>独立再集計 / Independent recount (Python 3.12)</p><code>cd @<br>python3 -B -I -S verify.py</code>
<p><a href="SHA256SUMS.txt">SHA-256</a> · <a href="LICENSE">License</a> · <a href="NOTICE">Notice</a></p>
</html>
""".replace("href=\"@", "href=\""+PARENT).replace("cd @","cd "+PARENT.rstrip("/"))


def files():
    names=DEPENDENCIES+["experimental/"+s for s in SIBLINGS]
    names+=["experimental/ground-body-six/interim/"+f for f in INTERIM]
    names+=[PARENT+s for s in STUDY]
    names+=[PARENT+"results/"+wave+"/"+f for wave in ("exchange","focal","partners")
            for f in ("observations.csv","coverage.json")]
    names+=[PARENT+"results/analysis/"+t+".csv" for t in TABLES]
    names+=[PARENT+"results/analysis/explorer.html"]
    out={"index.html":START.encode()}
    for name in names:
        src=ROOT/name
        if name in out or src.resolve()!=src or not src.is_file():
            raise ValueError(name)
        out[name]=src.read_bytes()
    out["SHA256SUMS.txt"]="".join(sha256(out[f]).hexdigest()+"  "+f+"\n" for f in sorted(out)).encode()
    return out


if __name__=="__main__":
    entries=files()
    DEST.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        path=Path(tmp)/DEST.name
        with zipfile.ZipFile(path,"w") as archive:
            for name,data in sorted(entries.items()):
                meta=zipfile.ZipInfo(name)
                meta.create_system=3
                meta.external_attr=0o100644<<16
                archive.writestr(meta,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
        with zipfile.ZipFile(path) as archive:
            if archive.testzip() or any(archive.read(k)!=v for k,v in entries.items()):
                raise ValueError("Archive verification failed")
        if DEST.exists() and DEST.read_bytes()!=path.read_bytes():
            raise FileExistsError("Preserve the previous archive before exporting a changed study.")
        if not DEST.exists():
            path.replace(DEST)
    print(DEST.name, len(entries), sha256(DEST.read_bytes()).hexdigest())
