"""Run the frozen new-seed study using the earlier single-attempt journal."""
import argparse
from collections import Counter
from contextlib import closing
import fcntl
from importlib import import_module, util
import json
import math
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / ".runs" / HERE.name
RESULTS = HERE / "results"
BUDGET = 30.0
PACER = {"requests_per_second": 36, "tokens_per_minute": 4_500_000}
CANARIES = 4
sys.path.insert(0, str(HERE.parent))

# The earlier projector expects its own module-level paths and decoder.
# Load a separate instance so ordinary imports still read the original study.
spec = util.spec_from_file_location("assignment_projection_for_replication",
                                    HERE.with_name("three-openings-assignment") / "live.py")
pilot = util.module_from_spec(spec)
spec.loader.exec_module(pilot)
pilot.RUN, pilot.RESULTS = RUN, RESULTS
legacy = pilot.legacy
decode_answer = pilot.decode


def decode(row, receipt):
    if row["arm"] != "legacy_reason":
        return decode_answer(row, receipt)
    status, content = legacy.response(receipt)
    if status != "completed":
        return status, "", "", ""
    try:
        obj = json.loads(content)
        if not isinstance(obj, dict) or set(obj) != {"position", "reason"}:
            raise ValueError
        pos, text = obj["position"], obj["reason"]
        if type(pos) is not int or pos not in (1, 2, 3) or not isinstance(text, str) or not text.strip():
            raise ValueError
    except (ValueError, TypeError):
        return "invalid_schema", "", "", ""
    return "completed", pos, row["order"][pos - 1], text


pilot.decode = decode
verify = pilot.verify


def schedule():
    slots = import_module("three-openings-replication.design").slots()
    rates, models = {}, {}
    for name, dirname in (("mini", ""), ("luna", "luna")):
        path = HERE.parent / "three-openings-sweep" / dirname / "design-lock.json"
        lock = json.loads(path.read_bytes())
        models[name] = lock["model"]
        rates[lock["model"]] = lock["rates"]
    rows, jobs = {}, []
    for slot in slots:
        key, body = slot["id"], slot["body"]
        model = body["model"]
        if key in rows or model != models[slot["model"]]:
            raise ValueError(f"Duplicate slot or unexpected model at {key}")
        rows[key] = {k: slot[k] for k in pilot.FIELDS}
        rate = rates[model]
        inp = 256 + len(legacy.packed(body["response_format"]))
        inp += sum(len(m["content"].encode()) + 32 for m in body["messages"])
        out = body["max_completion_tokens"]
        cap = (inp * max(rate["input"], rate["cache_write"]) + out * rate["output"]) / 1e6
        jobs.append((key, model, legacy.packed(body), inp + out, cap))
    envelope = math.fsum(j[4] for j in jobs)
    canaries = [rows[j[0]] for j in jobs[:CANARIES]]
    arms = Counter(row["arm"] for row in rows.values())
    if (arms != {"free": 2304, "assigned": 6912, "reason": 2304, "legacy_reason": 2304}
            or len({row["model"] for row in canaries}) != 2 or envelope > BUDGET):
        raise ValueError(f"Unexpected inventory, canary models or rate-card envelope ({envelope:.6f} USD)")
    return rows, jobs, rates


def dispatch(db, rows, jobs, rates, limit, workers):
    for job in jobs[:min(CANARIES, limit)]:
        key = job[0]
        if db.execute("SELECT 1 FROM attempt WHERE id=?", (key,)).fetchone() is None:
            legacy.transport.run_jobs(db, [job], BUDGET, PACER, rates, key, 1)
        db.row_factory = sqlite3.Row
        try:
            receipt = db.execute("SELECT * FROM attempt WHERE id=?", (key,)).fetchone()
            status = decode(rows[key], receipt)[0]
        finally:
            db.row_factory = None
        if status not in ("completed", "assignment_mismatch"):
            raise ValueError(f"Canary {key}: {status}. Receipt retained.")
    if limit > CANARIES:
        legacy.transport.run_jobs(db, jobs[CANARIES:limit], BUDGET, PACER, rates, HERE.name, workers,
                                  network_failure_limit=8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "generate", "recover", "verify"))
    parser.add_argument("--limit", type=int, help="Total prefix, including previous reservations")
    parser.add_argument("--workers", type=int, default=64, choices=range(1, 65), metavar="1..64")
    args = parser.parse_args()
    rows, jobs, rates = schedule()
    limit = len(jobs) if args.limit is None else args.limit
    if not 1 <= limit <= len(jobs):
        parser.error(f"--limit must be between 1 and {len(jobs)}")
    if args.action == "plan":
        print(json.dumps(dict(planned=len(jobs), ordered_payloads_sha256=legacy.inventory(jobs),
                              maximum_rate_card_usd=round(math.fsum(j[4] for j in jobs), 6),
                              canaries=[j[0] for j in jobs[:CANARIES]])))
        return
    if args.action == "verify" or (args.action == "generate" and (RESULTS / "coverage.json").exists()
                                    and (RESULTS / "observations.csv").exists()):
        verify(rows, jobs)
        return
    RUN.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (RUN / "generation.lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        journal = RUN / "generation.sqlite3"
        if not journal.exists() and (args.action == "recover" or (RESULTS / "coverage.json").exists()):
            raise FileNotFoundError("The private generation journal is unavailable")
        with closing(legacy.transport.connect_journal("generation", RUN)) as db:
            legacy.transport.ensure_identity(db, legacy.inventory(jobs))
            try:
                if args.action == "generate":
                    dispatch(db, rows, jobs, rates, limit, args.workers)
            finally:
                pilot.project(db, rows, jobs, rates)


if __name__ == "__main__":
    main()
