"""Rebuild the two previously defined English reason markers from observed replies."""

import csv
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
sys.path.insert(0, str(HERE.parent / "heart-followup"))
from fresh_reasons import EXTRA
from reasons import OPTIONS, PATTERNS, normalize, write_table

PATTERN = {
    k: re.compile(v)
    for k, v in {
        "sharing": EXTRA["sharing"],
        "expression": PATTERNS["expression"]["en"],
    }.items()
}
PHRASES = tuple(normalize(option).rstrip("?") for option in OPTIONS["en"])
EMPTY = "src-none-none"
CELLS = ("heard-ack", "heard-wait", "bounds-ack", "bounds-wait", "both-both")
COORDS = {
    ("".join(p), str(s))
    for p in itertools.permutations("123")
    for s in range(93101, 93133)
}


def comparisons():
    for cell in CELLS:
        for version in ("src", "alt"):
            yield f"{version}-{cell}", EMPTY
        yield f"src-{cell}", f"alt-{cell}"
    yield "intact", "baseline"


def levels(rows_by_arm):
    out = []
    for arm, rows in sorted(rows_by_arm.items()):
        valid = [r for r in rows.values() if r["status"] == "completed"]
        for choice in ("all", "1", "2", "3"):
            cell = [r for r in valid if choice == "all" or r["choice"] == choice]
            out.append(
                dict(
                    arm=arm,
                    choice=choice,
                    planned=len(rows),
                    completed=len(valid),
                    n=len(cell),
                    **{k: sum(r[k] for r in cell) for k in PATTERN},
                )
            )
    return out


def pair_tables(rows_by_arm):
    aggregates = []
    examples = []
    for left, right in comparisons():
        linked = [(rows_by_arm[left][c], rows_by_arm[right][c]) for c in COORDS]
        valid = [(a, b) for a, b in linked if a["status"] == b["status"] == "completed"]
        same = [(a, b) for a, b in valid if a["choice"] == b["choice"]]
        groups = {"all": valid, "same": same}
        groups.update(
            {f"same_{c}": [(a, b) for a, b in same if a["choice"] == c] for c in "123"}
        )
        for subset, pairs in groups.items():
            for k in PATTERN:
                aggregates.append(
                    dict(
                        left=left,
                        right=right,
                        subset=subset,
                        metric=k,
                        planned=len(linked),
                        completed=len(valid),
                        n=len(pairs),
                        left_hits=sum(a[k] for a, b in pairs),
                        right_hits=sum(b[k] for a, b in pairs),
                        left_only=sum(a[k] and not b[k] for a, b in pairs),
                        right_only=sum(b[k] and not a[k] for a, b in pairs),
                    )
                )
        for category, eligible in [
            (
                "same_choice_left_sharing_only",
                [(a, b) for a, b in same if a["sharing"] and not b["sharing"]],
            ),
            (
                "left_only_choice_3",
                [(a, b) for a, b in valid if a["choice"] == "3" and b["choice"] != "3"],
            ),
        ]:
            if eligible:
                a, b = min(
                    eligible,
                    key=lambda p: hashlib.sha256(
                        f"clause-reasons|{p[0]['id']}".encode()
                    ).digest(),
                )
                examples.append(
                    dict(
                        left=left,
                        right=right,
                        category=category,
                        eligible=len(eligible),
                        seed=a["seed"],
                        order=a["order"],
                        left_id=a["id"],
                        right_id=b["id"],
                        left_choice=a["choice"],
                        right_choice=b["choice"],
                        left_reason=a["reason"],
                        right_reason=b["reason"],
                    )
                )
    return aggregates, examples


def main():
    source = RESULTS / "observations.csv"
    coverage = json.loads((RESULTS / "coverage.json").read_text())
    assert (
        hashlib.sha256(source.read_bytes()).hexdigest()
        == coverage["observations_sha256"]
    )
    grouped = {}
    seen = set()
    with source.open(newline="") as f:
        for row in csv.DictReader(f):
            assert row["language"] == "en" and row["id"] not in seen
            seen.add(row["id"])
            coord = row["order"], row["seed"]
            arm = grouped.setdefault(row["policy"], {})
            assert coord not in arm
            if row["status"] == "completed":
                assert (
                    row["choice"] == row["order"][int(row["position"]) - 1]
                    and row["reason"].strip()
                )
                clean = normalize(row["reason"])
                for phrase in PHRASES:
                    clean = clean.replace(phrase, " ")
                row.update(
                    {k: bool(pattern.search(clean)) for k, pattern in PATTERN.items()}
                )
            arm[coord] = row
    assert len(seen) == coverage["planned"] and all(
        rows.keys() == COORDS for rows in grouped.values()
    )
    write_table(RESULTS / "reason-levels.csv", levels(grouped))
    aggregates, examples = pair_tables(grouped)
    write_table(RESULTS / "reason-pairs.csv", aggregates)
    (RESULTS / "reason-examples.json").write_text(
        json.dumps(examples, indent=2, ensure_ascii=False) + "\n"
    )
    print(
        f"Checked {len(seen)} scheduled replies, {len(aggregates)} lexical contrasts and {len(examples)} examples."
    )


if __name__ == "__main__":
    main()
