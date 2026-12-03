"""Validate and read the three frozen three-choice ledgers without calling a provider."""

from collections import Counter
import csv
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
RESULTS = HERE / "results"
SOURCES = {
    "initial": (
        STUDY,
        8064,
        14,
        ("en", "ja"),
        range(91201, 91249),
        "0936f05e94c21f23d3f4415158220a8bd1c935ad9353a7c7bffa71a1d27e461e",
    ),
    "lines": (
        STUDY / "heart-followup",
        6720,
        35,
        ("en",),
        range(92301, 92333),
        "99143669b3122b19388e469261c5a86cda799cc68012f91285e4ffb5c2572060",
    ),
    "clauses": (
        STUDY / "heart-clauses",
        6912,
        36,
        ("en",),
        range(93101, 93133),
        "cc0fa64abfbcfb67263c50e121f82489f33ffd796af805aefe5cd63c1c5fe404",
    ),
}


def load():
    rows, all_ids = [], set()
    orders = {"".join(p) for p in permutations("123")}
    for study, (
        directory,
        expected,
        n_arms,
        languages,
        seeds,
        digest,
    ) in SOURCES.items():
        source = directory / "results/observations.csv"
        receipt = json.loads((source.parent / "coverage.json").read_text())
        assert (
            sha256(source.read_bytes()).hexdigest()
            == receipt["observations_sha256"]
            == digest
        )
        with source.open(newline="") as handle:
            observed = list(csv.DictReader(handle))
        assert len(observed) == expected == receipt["planned"] == receipt["sent"]
        assert dict(Counter(r["status"] for r in observed)) == receipt["status"]
        coords = set()
        for r in observed:
            assert r["id"] not in all_ids
            all_ids.add(r["id"])
            coords.add((r["language"], r["policy"], int(r["seed"]), r["order"]))
            if r["status"] == "completed":
                assert (
                    r["position"] in ("1", "2", "3")
                    and r["choice"] == r["order"][int(r["position"]) - 1]
                )
                assert r["reason"].strip()
            rows.append(dict(r, study=study))
        arms = sorted({r["policy"] for r in observed})
        assert len(arms) == n_arms and coords == set(
            product(languages, arms, seeds, orders)
        )
    return rows


if __name__ == "__main__":
    records = load()
    print(dict(Counter((r["study"], r["language"], r["status"]) for r in records)))
