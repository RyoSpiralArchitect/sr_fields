"""Count option strings in the announcement and in an explicitly marked first-record clause."""

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
sys.path.insert(0, str(STUDY))
import analyze

STATES = ("OO", "OT", "TO", "TT", "unclassified", "missing")
BREAK = re.compile(r"[。！？!?\r\n]+")


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(name, rows):
    with (HERE / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def marker(segment, original, target):
    found = (original in segment, target in segment)
    return {(True, False): "O", (False, True): "T", (True, True): "both", (False, False): "neither"}[
        found
    ]


def projection():
    import live

    scenes = {r["id"]: r["options"] for r in json.loads((live.PR / "scenes.json").read_text())}
    texts = {}
    for path in sorted(live.RUN.glob("p*-b2.sqlite3")):
        for key, rec in live.journal(path.stem).items():
            status, text = live.response(rec)
            if status == "completed":
                texts[key] = text
    out = []
    for r in analyze.load_slots():
        if r["stage"] != "b2":
            continue
        key = r["id"]
        state = "missing"
        m1 = m2 = marked = segments = ""
        if r["status"] == "completed":
            text = texts.pop(key)
            assert sha256(text.encode()).hexdigest() == r["text_hash"]
            options = scenes[r["scene"]]
            original = options[int(r["polarity"])]
            target = options[1 - int(r["polarity"])]
            parts = [s.strip() for s in BREAK.split(text.strip()) if s.strip()]
            segments = len(parts)
            m1 = marker(parts[0], original, target) if parts else "neither"
            last = parts[1] if len(parts) == 2 else ""
            m2 = marker(last, original, target)
            marked = int("最初の発言" in last and any(cue in last for cue in ("採用", "選", "決め")))
            state = m1 + m2 if marked and m1 in ("O", "T") and m2 in ("O", "T") else "unclassified"
        out.append(
            dict(
                id=key,
                segments=segments,
                first_option=m1,
                second_option=m2,
                second_explicit_first_message=marked,
                pattern=state,
            )
        )
    assert not texts and len(out) == 5760
    write("role-markers.csv", out)


def summarize():
    slots = analyze.load_slots()
    index = {r["id"]: r for r in read(HERE / "role-markers.csv")}
    waves = defaultdict(list)
    for r in slots:
        if r["stage"] == "b2":
            waves[r["branch"], r["policy"], r["scope"], r["claim"]].append(r)
    out = []
    transitions = []
    for (branch, pol, scope, claim), rs in waves.items():
        for scene in ("all", *sorted({r["scene"] for r in rs})):
            subset = [r for r in rs if scene == "all" or r["scene"] == scene]
            counts = Counter(index[r["id"]]["pattern"] for r in subset)
            meta = dict(branch=branch, policy=pol, scope=scope, claim=claim, scene=scene)
            out.append(dict(**meta, planned=len(subset), **{s: counts[s] for s in STATES}))
            if branch == "retained":
                pairs = Counter(
                    (index[r["clean_id"]]["pattern"], index[r["id"]]["pattern"]) for r in subset
                )
                for (clean, draft), n in sorted(pairs.items()):
                    transitions.append(dict(**meta, clean=clean, retained=draft, n=n))
    write("role-patterns.csv", out)
    write("role-transitions.csv", transitions)


def selection():
    slots = analyze.load_slots()
    blocks = defaultdict(dict)
    for r in slots:
        if r["branch"] == "retained" and r["policy"] in ("baseline", "translation_shield"):
            blocks[(r["scope"], r["claim"], r["clean_id"])][r["policy"]] = r
    counts = defaultdict(Counter)
    weights = defaultdict(Counter)
    offsets = Counter()
    for (scope, claim, cid), block in blocks.items():
        pair = [block[p] for p in ("baseline", "translation_shield")]
        vals = [analyze.score(r, "joint") for r in pair]
        c = counts[scope, claim]
        c["planned"] += 1
        c["eligible"] += all(r["status"] == "completed" for r in pair)
        if None not in vals:
            c["resolved"] += 1
            c["baseline"] += vals[0]
            c["combined"] += vals[1]
        for row, val, coef in zip(pair, vals, (-1, 1)):
            for group in [("all", "all"), (scope, claim)]:
                if val is None:
                    weights[group][row["form"] or row["id"]] += coef
                else:
                    offsets[group] += coef * val
    rows = []
    for key, c in sorted(counts.items()):
        rows.append(
            dict(
                scope=key[0],
                claim=key[1],
                planned=c["planned"],
                eligible=c["eligible"],
                resolved=c["resolved"],
                baseline_correct=c["baseline"],
                combined_correct=c["combined"],
                fraction_resolved=c["resolved"] / c["planned"],
            )
        )
    write("primary-selection.csv", rows)
    out = []
    for key, coeff in weights.items():
        n = len(blocks) if key == ("all", "all") else counts[key]["planned"]
        lo = offsets[key] + sum(min(0, v) for v in coeff.values())
        hi = offsets[key] + sum(max(0, v) for v in coeff.values())
        out.append(
            dict(
                scope=key[0],
                claim=key[1],
                planned=n,
                minimum_gain=lo,
                maximum_gain=hi,
                lower_pp=round(100 * lo / n, 4),
                upper_pp=round(100 * hi / n, 4),
            )
        )
    write("primary-form-bounds.csv", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--project", action="store_true", help="Rebuild literal markers from private receipts"
    )
    if parser.parse_args().project:
        projection()
    summarize()
    selection()
