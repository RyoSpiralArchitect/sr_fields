"""Read the two archived observation ledgers and write repeatable content tables."""
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
RESULTS = HERE / "results"


def observations():
    for model, folder in (("mini", STUDY), ("luna", STUDY / "luna")):
        folder = folder / "results"
        coverage = json.loads((folder / "coverage.json").read_bytes())
        raw = (folder / "observations.csv").read_bytes()
        if sha256(raw).hexdigest() != coverage["observations_sha256"]:
            raise ValueError(f"Observation digest differs for {model}")
        statuses = Counter()
        seen = set()
        for row in csv.DictReader(io.StringIO(raw.decode("utf-8"), newline="")):
            if row["id"] in seen:
                raise ValueError(f"Repeated {model} slot {row['id']}")
            seen.add(row["id"])
            statuses[row["status"]] += 1
            if row["status"] == "completed" and row["task"] == "choice":
                if row["position"] not in ("1", "2", "3") or row["order"][int(row["position"]) - 1] != row["choice"]:
                    raise ValueError(f"Invalid choice in {row['id']}")
            yield dict(model=model, **row)
        if statuses != coverage["status"] or len(seen) != coverage["planned"]:
            raise ValueError(f"Coverage differs for {model}")


def save(filename, rows):
    rows = iter(rows)
    first = next(rows)
    RESULTS.mkdir(exist_ok=True)
    target = RESULTS / filename
    tmp = target.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(first), lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)
    tmp.replace(target)
