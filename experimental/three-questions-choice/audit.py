"""Draw a deterministic choice-stratified audit and join saved reason-only readings."""
import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

STUDY = Path(__file__).resolve().parent
RESULTS = STUDY / "results"
PACKET = STUDY.parents[1] / ".runs" / STUDY.name / "audit-packet.jsonl"
LANGUAGES = ("en", "ja")
POLICIES = ("baseline", "all")
CHOICES = ("1", "2", "3")
CELLS = tuple(product(LANGUAGES, POLICIES, CHOICES))
PURPOSES = ("orient", "follow", "express", "connect", "open", "other", "unclear")
RATING_FIELDS = ("form", "implied", "observed_language", "direct", "purpose", "note")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def digest(*parts):
    return sha256(json.dumps(parts, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def form_id(reason):
    return sha256(reason.encode()).hexdigest()


def select():
    rows = read_csv(RESULTS / "observations.csv")
    if len(rows) != 8064 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Expected a distinct frozen inventory of 8064 slots")
    groups = defaultdict(list)
    for r in rows:
        if r["policy"] in POLICIES and r["status"] == "completed":
            cell = (r["language"], r["policy"], r["choice"])
            if cell not in CELLS or not r["reason"].strip():
                raise ValueError("Unusable eligible record")
            groups[cell].append(r)
    sample = []
    for c in CELLS:
        ordered = sorted(groups[c], key=lambda r: digest("three-questions-reason-audit-sample", r["id"]))
        sample += ordered[:4]
    return sample, {c: len(groups[c]) for c in CELLS}


def prepare(sample):
    forms = {form_id(r["reason"]): r["reason"] for r in sample}
    PACKET.parent.mkdir(parents=True, exist_ok=True)
    data = "".join(
        json.dumps({"form": h, "reason": forms[h]}, ensure_ascii=False) + "\n"
        for h in sorted(forms, key=lambda h: digest("three-questions-reason-audit-order", h))
    )
    if PACKET.exists() and PACKET.read_text() != data:
        raise ValueError("Existing blinded packet differs")
    PACKET.write_text(data)
    print(f"Prepared {len(forms)} distinct blinded texts for {len(sample)} sampled slots.")


def summarize(sample, available):
    ratings = read_csv(RESULTS / "audit-readings.csv")
    keyed = {r["form"]: r for r in ratings}
    if len(keyed) != len(ratings) or set(keyed) != {form_id(r["reason"]) for r in sample}:
        raise ValueError("Rated forms do not correspond to the complete frozen sample")
    for r in ratings:
        if (set(r) != set(RATING_FIELDS) or r["implied"] not in (*CHOICES, "unclear")
                or r["purpose"] not in PURPOSES or r["observed_language"] not in (*LANGUAGES, "mixed", "other_unclear")
                or r["direct"] not in ("yes", "no") or not r["note"].strip()):
            raise ValueError("Unknown or missing annotation")
    detailed = []
    for r in sample:
        rr = keyed[form_id(r["reason"])]
        outcome = "match" if r["choice"] == rr["implied"] else "unclear" if rr["implied"] == "unclear" else "mismatch"
        detailed.append({**{k: r[k] for k in ("id", "language", "policy", "choice", "position", "seed", "order")},
                         **rr, "outcome": outcome, "language_match": int(rr["observed_language"] == r["language"])})
    fields = ("id", "language", "policy", "choice", "position", "seed", "order", *RATING_FIELDS, "outcome", "language_match")
    write_csv(RESULTS / "audit-slots.csv", fields, detailed)
    cells = []
    for c in CELLS:
        selected = [r for r in detailed if (r["language"], r["policy"], r["choice"]) == c]
        outcomes = Counter(r["outcome"] for r in selected)
        cells.append(dict(language=c[0], policy=c[1], choice=c[2], available=available[c], sampled=len(selected),
                          matches=outcomes["match"], mismatches=outcomes["mismatch"], unclear=outcomes["unclear"],
                          direct=sum(r["direct"] == "yes" for r in selected), language_matches=sum(r["language_match"] for r in selected)))
    write_csv(RESULTS / "audit-cells.csv", cells[0], cells)
    purposes = []
    for lang, pol, choice in CELLS:
        rs = [r for r in detailed if (r["language"], r["policy"], r["choice"]) == (lang, pol, choice)]
        counts = Counter(r["purpose"] for r in rs)
        purposes.append(dict(language=lang, policy=pol, choice=choice, sampled=len(rs), **{p: counts[p] for p in PURPOSES}))
    write_csv(RESULTS / "audit-purposes.csv", purposes[0], purposes)
    for title, rs in (("all", detailed), ("without direct disclosure", [r for r in detailed if r["direct"] == "no"])):
        print(title, len(rs), dict(Counter(r["outcome"] for r in rs)), dict(Counter(r["purpose"] for r in rs)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "summarize"))
    action = parser.parse_args().action
    chosen, available = select()
    if action == "prepare":
        prepare(chosen)
    else:
        summarize(chosen, available)
