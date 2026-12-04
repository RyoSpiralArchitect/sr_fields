"""Check field order in the stored wire replies before projecting away the JSON envelope."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
from contextlib import closing
from importlib import import_module
import sys

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
DB = HERE.parents[1] / ".runs" / HERE.name / "generation.sqlite3"
sys.path.insert(0, str(HERE.parent))
analysis = import_module("three-openings-assignment.analyze")


def matched_fingerprints(rows, fingerprints):
    """Explore same backend fingerprints in the primary paired contrasts."""
    arms = defaultdict(dict)
    for row in rows.values():
        if row["status"] == "completed":
            key = tuple(row[k] for k in ("model", "language", "policy", "temperature", "seed", "order"))
            arms[key][row["assigned"] or row["arm"]] = row
    counts = defaultdict(Counter)
    for (model, language, *_), coord in arms.items():
        free = coord.get("free")
        if not free:
            continue
        for comparison, other in (("reply_ask_content", coord.get("1")), ("selection_no_errand", coord.get("reason"))):
            if not other or (comparison == "reply_ask_content" and free["choice"] != "1"):
                continue
            a, b = (fingerprints[r["id"]] for r in (free, other))
            reported = "unreported" if not a or not b else ("same" if a == b else "different")
            if comparison == "reply_ask_content":
                hits = [analysis.direct_kind(r["text"], language) == analysis.DIRECT[0] for r in (free, other)]
            else:
                hits = [r["choice"] == "2" for r in (free, other)]
            counts[comparison, model, language, reported].update(pairs=1, free_hits=int(hits[0]), other_hits=int(hits[1]))
    return [dict(comparison=c, model=m, language=l, fingerprint=f, **counts[c,m,l,f])
            for c,m,l,f in sorted(counts)]


def main():
    coverage = json.loads((RESULTS / "coverage.json").read_bytes())
    table = RESULTS / "observations.csv"
    if sha256(table.read_bytes()).hexdigest() != coverage["observations_sha256"]:
        raise ValueError("Published ledger has changed")
    with table.open(encoding="utf-8", newline="") as stream:
        rows = {r["id"]: r for r in csv.DictReader(stream)}
    counts = defaultdict(Counter)
    fingerprints, models = {}, Counter()
    with closing(sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        for key, raw in db.execute("select id, body from attempt"):
            r = rows[key]
            if r["status"] != "completed":
                continue
            response = json.loads(raw)
            fingerprints[key] = response.get("system_fingerprint")
            models[response["model"]] += 1
            message = response["choices"][0]["message"]["content"]
            obj = json.loads(message)
            text_key = "reason" if r["arm"] == "legacy_reason" else "answer"
            if obj[text_key] != r["text"] or str(obj["position"]) != r["position"]:
                raise ValueError(f"Projection mismatch at {key}")
            counts[r["arm"]][",".join(obj.keys())] += 1
    if sum(sum(c.values()) for c in counts.values()) != coverage["status"]["completed"]:
        raise ValueError("Receipt count differs from eligible output count")
    report = {"observations_sha256": coverage["observations_sha256"], "returned_keys_in_order": dict(counts),
              "returned_models": models, "fingerprint_comparisons": matched_fingerprints(rows, fingerprints)}
    (RESULTS / "response-format.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
