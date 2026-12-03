"""Run the fixed assignment study using the single-attempt OpenAI journal."""
import argparse
from collections import Counter
from contextlib import closing
import csv
import fcntl
from importlib import import_module
import json
import math
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
legacy = import_module("correction-scope-live.live")
sys.path.insert(0, str(HERE))
from design import slots

RUN = HERE.parents[1] / ".runs" / HERE.name
RESULTS = HERE / "results"
BUDGET = 5.0
PACER = {"requests_per_second": 32, "tokens_per_minute": 4_500_000}
FIELDS = ("id", "model", "language", "policy", "temperature", "seed", "order", "arm", "assigned")
COLUMNS = (*FIELDS, "status", "position", "choice", "text")


def schedule():
    rates, models = {}, {}
    for name, dirname in (("mini", ""), ("luna", "luna")):
        path = HERE.parent / "three-openings-sweep" / dirname / "design-lock.json"
        lock = json.loads(path.read_bytes())
        models[name] = lock["model"]
        rates[lock["model"]] = lock["rates"]
    rows, jobs = {}, []
    for slot in slots():
        key, body = slot["id"], slot["body"]
        model = body["model"]
        if key in rows or model != models[slot["model"]]:
            raise ValueError(f"Duplicate slot or unexpected model at {key}")
        rows[key] = {k: slot[k] for k in FIELDS}
        rate = rates[model]
        # The byte envelope and framing allowances follow the previous sweep.
        schema = body["response_format"]
        inp = 256 + len(legacy.packed(schema)) + sum(len(m["content"].encode()) + 32 for m in body["messages"])
        out = body["max_completion_tokens"]
        cap = (inp * max(rate["input"], rate["cache_write"]) + out * rate["output"]) / 1e6
        jobs.append((key, model, legacy.packed(body), inp + out, cap))
    envelope = math.fsum(j[4] for j in jobs)
    if len(jobs) != 1536 or len({j[1] for j in jobs[:2]}) != 2 or envelope > BUDGET:
        raise ValueError(f"Invalid study size, canary order or rate-card envelope ({envelope:.6f} USD)")
    return rows, jobs, rates


def decode(row, receipt):
    status, content = legacy.response(receipt)
    if status != "completed":
        return status, "", "", ""
    try:
        obj = json.loads(content)
        if not isinstance(obj, dict) or set(obj) != {"position", "answer"}:
            raise ValueError
        pos, answer = obj["position"], obj["answer"]
        if type(pos) is not int or pos not in (1, 2, 3) or not isinstance(answer, str) or not answer.strip():
            raise ValueError
    except (ValueError, TypeError):
        return "invalid_schema", "", "", ""
    choice = row["order"][pos - 1]
    if row["arm"] == "assigned" and choice != str(row["assigned"]):
        return "assignment_mismatch", "", "", ""
    return "completed", pos, choice, answer


def project(db, rows, jobs, rates):
    db.row_factory = sqlite3.Row
    try:
        records = {r["id"]: r for r in db.execute("SELECT * FROM attempt")}
    finally:
        db.row_factory = None
    if records.keys() - rows.keys():
        raise ValueError("Unknown slot in the journal")
    complete = len(records) == len(rows)
    dest = RESULTS if complete else RUN / "partial"
    dest.mkdir(parents=True, exist_ok=True)
    usage, statuses, costs, unknown = Counter(), Counter(), Counter(), Counter()
    receipts = []
    with TemporaryDirectory(dir=dest) as scratch:
        path = Path(scratch) / "observations.csv"
        with path.open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
            writer.writeheader()
            for key, model, payload, token_allowance, cap in jobs:
                row, rec = rows[key], records.get(key)
                status, pos, choice, text = decode(row, rec)
                writer.writerow(dict(**row, status=status, position=pos, choice=choice, text=text))
                statuses[status] += 1
                if rec is None:
                    continue
                if rec["model"] != model or rec["request_sha256"] != legacy.sha(payload):
                    raise ValueError(f"Request identity mismatch at {key}")
                raw = rec["body"]
                receipts.append([key, rec["http"], rec["error"], legacy.sha(raw) if raw else None])
                measured = legacy.transport.meter(raw, rates[model])
                if measured is None:
                    unknown[model] += cap
                    continue
                counters, charge = measured
                max_output = json.loads(payload)["max_completion_tokens"]
                if counters["input"] > token_allowance - max_output or counters["output"] > max_output:
                    raise ValueError(f"Token allowance exceeded at {key}")
                costs[model] += charge
                usage.update(counters)
        coverage = dict(planned=len(rows), attempted=len(records), status=dict(statuses),
                        ordered_payloads_sha256=legacy.inventory(jobs), receipts_sha256=legacy.sha(legacy.packed(receipts)),
                        observations_sha256=legacy.sha(path.read_bytes()), usage=dict(usage), rates=rates,
                        usage_estimate_usd=round(sum(costs.values()), 8),
                        by_model_estimate_usd={m: round(v, 8) for m, v in costs.items()},
                        unknown_max_usd=round(sum(unknown.values()), 8))
        if complete:
            legacy.lock_file(dest / "coverage.json", coverage)
        else:
            f = Path(scratch) / "coverage.json"
            f.write_bytes(legacy.formatted(coverage))
            f.replace(dest / f.name)
        path.replace(dest / path.name)
    print(json.dumps({k: coverage[k] for k in ("planned", "attempted", "status", "usage_estimate_usd", "unknown_max_usd")}),
          flush=True)


def verify(rows, jobs):
    coverage = json.loads((RESULTS / "coverage.json").read_bytes())
    table = RESULTS / "observations.csv"
    if (coverage["ordered_payloads_sha256"] != legacy.inventory(jobs)
            or legacy.sha(table.read_bytes()) != coverage["observations_sha256"]):
        raise ValueError("Published schedule or observation digest differs")
    counts = Counter()
    with table.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Public ledger columns differ")
        for rec, key in zip(reader, rows, strict=True):
            row = rows[key]
            if any(rec[k] != str(row[k]) for k in FIELDS):
                raise ValueError(f"Coordinate mismatch at {key}")
            counts[rec["status"]] += 1
            if rec["status"] == "completed":
                pos = rec["position"]
                if (not rec["text"].strip() or pos not in ("1", "2", "3")
                        or rec["order"][int(pos)-1] != rec["choice"]
                        or (rec["arm"] == "assigned" and rec["choice"] != rec["assigned"])):
                    raise ValueError(f"Output mismatch at {key}")
            elif rec["choice"] or rec["position"] or rec["text"]:
                raise ValueError(f"Ineligible slot with projected answer at {key}")
    if (coverage["attempted"] != len(rows) or coverage["planned"] != len(rows)
            or counts != coverage["status"] or counts["unattempted"]):
        raise ValueError("Coverage mismatch")
    print(f"Verified {len(rows)} scheduled rows: {dict(counts)}")


def dispatch(db, rows, jobs, rates, limit, workers):
    # The first two planned slots exercise both model snapshots before scaling.
    for job in jobs[:min(2, limit)]:
        key = job[0]
        if db.execute("SELECT 1 FROM attempt WHERE id=?", (key,)).fetchone() is None:
            legacy.transport.run_jobs(db, [job], BUDGET, PACER, rates, key, 1)
        db.row_factory = sqlite3.Row
        try:
            rec = db.execute("SELECT * FROM attempt WHERE id=?", (key,)).fetchone()
            status = decode(rows[key], rec)[0]
        finally:
            db.row_factory = None
        if status not in ("completed", "assignment_mismatch"):
            raise ValueError(f"Canary {key}: {status}. Receipt retained.")
    remaining = jobs[2:limit]
    if remaining:
        legacy.transport.run_jobs(db, remaining, BUDGET, PACER, rates, "three-openings-assignment",
                                  workers, network_failure_limit=8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "generate", "recover", "verify"))
    parser.add_argument("--limit", type=int, help="Total schedule prefix to attempt, including previously used slots")
    parser.add_argument("--workers", type=int, default=48, choices=range(1, 49), metavar="1..48")
    args = parser.parse_args()
    rows, jobs, rates = schedule()
    limit = len(jobs) if args.limit is None else args.limit
    if limit < 1 or limit > len(jobs):
        parser.error(f"--limit must be between 1 and {len(jobs)}")
    if args.action == "plan":
        print(json.dumps(dict(planned=len(jobs), ordered_payloads_sha256=legacy.inventory(jobs),
                              maximum_rate_card_usd=round(math.fsum(j[4] for j in jobs), 6),
                              first_two=[j[0] for j in jobs[:2]])))
        return
    if args.action == "verify":
        verify(rows, jobs)
        return
    if args.action == "generate" and (RESULTS / "coverage.json").exists() and (RESULTS / "observations.csv").exists():
        verify(rows, jobs)
        return
    RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (RUN / "generation.lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = RUN / "generation.sqlite3"
        if not path.exists() and (args.action == "recover" or (RESULTS / "coverage.json").exists()):
            raise FileNotFoundError("The private generation journal is unavailable")
        with closing(legacy.transport.connect_journal("generation", RUN)) as db:
            legacy.transport.ensure_identity(db, legacy.inventory(jobs))
            try:
                if args.action == "generate":
                    dispatch(db, rows, jobs, rates, limit, args.workers)
            finally:
                project(db, rows, jobs, rates)


if __name__ == "__main__":
    main()
