"""Read the bilingual Field contrasts at matched seed and menu order."""

from itertools import permutations, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
sys.path.insert(0, str(HERE.parent))
from atlas_common import load

PAIRS = (
    ("DreamField", "ShieldField"),
    ("ThresholdField", "HeartField"),
    ("GroundField", "GentleField"),
)
LANGUAGES = ("en", "ja")
COORDS = tuple(product(range(91201, 91249), ("".join(o) for o in permutations("123"))))


def arms():
    names = {name for pair in PAIRS for name in pair} | {"baseline"}
    by = {(lang, field): {} for lang, field in product(LANGUAGES, names)}
    for row in load():
        if row["study"] != "initial" or row["policy"] not in names:
            continue
        key = int(row["seed"]), row["order"]
        group = by[row["language"], row["policy"]]
        assert key not in group and row["status"] == "completed"
        group[key] = row
    assert all(set(group) == set(COORDS) for group in by.values())
    return by


def pairs():
    groups = arms()
    return {
        (lang, left, right): [
            (groups[lang, left][k], groups[lang, right][k]) for k in COORDS
        ]
        for lang in LANGUAGES
        for left, right in PAIRS
    }
