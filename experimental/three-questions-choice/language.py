"""Check the observed language of every eligible reason against its assigned language."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
RESULT = HERE / "results"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detect", action="store_true", help="Use the macOS NaturalLanguage detector")
    args = parser.parse_args()
    with (RESULT / "observations.csv").open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["status"] == "completed"]
    forms = {sha256(r["reason"].encode()).hexdigest(): r["reason"] for r in rows}
    path = RESULT / "reason-languages.csv"
    if args.detect:
        req = [dict(form=k, reply=v) for k, v in sorted(forms.items())]
        run = subprocess.run(
            ["swift", str(HERE / "identify.swift")],
            input=json.dumps(req).encode(),
            stdout=subprocess.PIPE,
            check=True,
        )
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=("form", "language"), lineterminator="\n")
            w.writeheader()
            w.writerows(json.loads(run.stdout))
    with path.open(newline="") as f:
        languages = {r["form"]: r["language"] for r in csv.DictReader(f)}
    assert set(languages) == set(forms)
    counts = Counter((r["language"], languages[sha256(r["reason"].encode()).hexdigest()]) for r in rows)
    review = {r["id"]: r for r in json.loads((RESULT / "language-review.json").read_text())}
    final = Counter()
    flagged = set()
    for row in rows:
        h = sha256(row["reason"].encode()).hexdigest()
        observed = languages[h]
        if observed != row["language"]:
            flagged.add(row["id"])
            note = review[row["id"]]
            assert (
                note["sha256"] == h and note["detected"] == observed and note["reason"] == row["reason"]
            )
            observed = note["reviewed"]
        final[row["language"], observed] += 1
    assert flagged == set(review)
    print("Detector with recorded review of mismatches", dict(final))
    print("Assigned vs detected language", dict(counts))


if __name__ == "__main__":
    main()
