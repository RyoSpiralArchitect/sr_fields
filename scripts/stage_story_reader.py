"""Copy only the public three-language reader, its assets and the allowlisted ZIP."""
from importlib import import_module
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experimental"))
bundle = import_module("story-wish-ukrainian.bundle")
SOURCE = bundle.ROOT + "results/analysis/"
WEB = "https://github.com/RyoSpiralArchitect/sr_fields/blob/main/" + bundle.ROOT


def stage(destination):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / bundle.DEST.name
        receipt = bundle.write(path)
        with ZipFile(path) as archive:
            page = archive.read(SOURCE + "explorer.html").decode()
            if page.count('href="../../') != 3 or page.count('<footer id="foot">') != 1:
                raise ValueError("Check the hosted note links and download placement")
            page = page.replace('href="../../', 'href="' + WEB)
            download = f'<p class="links"><a download href="{path.name}">ZIP · EN / 日本語 / Українська</a></p>'
            page = page.replace('<footer id="foot">', download + '\n<footer id="foot">')
            assets = {"index.html": page.encode(), path.name: path.read_bytes()}
            for name in archive.namelist():
                if name.startswith(SOURCE) and name.endswith((".csv", ".svg")):
                    rel = name.removeprefix(SOURCE)
                    if Path(rel).name != rel:
                        raise ValueError("Unexpected reader path")
                    assets[rel] = archive.read(name)
        destination.mkdir(parents=True, exist_ok=True)
        if any(p.name not in assets or p.is_symlink() for p in destination.iterdir()):
            raise ValueError("Unexpected file in page destination")
        for name, body in assets.items():
            (destination / name).write_bytes(body)
    print(receipt)


if __name__ == "__main__":
    stage(ROOT / "build" / "public-artifact" / "stories")
