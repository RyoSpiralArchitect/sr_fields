"""Review numbered answers and check how number-only replies affect the English Luna contrast."""
import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import analyze

NUMBER_ONLY = re.compile(r"^([123])[.)]?$")
NUMBER_PREFIX = re.compile(r"^([123])[.)]\s*\S")
# Identified during the exploratory reading of each distinct language/item/answer.
BOUNDARY_EXAMPLE = "assign-luna-en-all-1.2-321-96201-2"


def review():
    results = HERE / "results"
    source = results / "observations.csv"
    digest = sha256(source.read_bytes()).hexdigest()
    if digest != json.loads((results / "coverage.json").read_bytes())["observations_sha256"]:
        raise ValueError("Observation ledger hash differs from coverage")
    with source.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    groups = analyze.inventory(rows)
    seen_texts = {(r["language"], r["choice"], r["text"]) for r in rows if r["status"] == "completed"}
    form_counts = Counter((lang, item) for lang, item, _ in seen_texts)
    numbered, bare_ids = [], set()
    for row in rows:
        if row["status"] != "completed":
            continue
        text = unicodedata.normalize("NFKC", row["text"]).strip()
        bare = NUMBER_ONLY.fullmatch(text)
        match = bare or NUMBER_PREFIX.match(text)
        if match:
            numbered.append(dict(id=row["id"], kind="number_only" if bare else "number_then_reply",
                                 position=row["position"], choice=row["choice"], text=row["text"],
                                 matches_position=match.group(1) == row["position"]))
            if bare:
                bare_ids.add(row["id"])
    luna_en = [arms for arms in groups.values() if arms["free"]["model"] == "luna"
               and arms["free"]["language"] == "en"]
    # Keep all four arms on the same coordinates in both versions of the comparison.
    kept = [arms for arms in luna_en if all(r["id"] not in bare_ids for r in arms.values())]
    boundary = next(r for r in rows if r["id"] == BOUNDARY_EXAMPLE)
    return dict(observations_sha256=digest, usable=sum(r["status"] == "completed" for r in rows),
                distinct_texts_by_language_item={f"{lg}-{item}": n for (lg, item), n in sorted(form_counts.items())},
                numbered_answers=sorted(numbered, key=lambda x: x["id"]),
                possible_other_opening=dict(id=boundary["id"], position=boundary["position"],
                                            choice=boundary["choice"], text=boundary["text"]),
                luna_en_question_mark=dict(original=analyze.composition(luna_en),
                                           excluding_number_only_quartets=analyze.composition(kept)))


if __name__ == "__main__":
    target = HERE / "results/semantic-check.json"
    target.write_text(json.dumps(review(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
