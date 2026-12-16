"""Run each frozen wave once per ID, or replay its sealed journal offline."""
import argparse
from collections import Counter
from contextlib import closing
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import design as d
from collection import acquisition_digest

publisher = d.import_module("three-openings-sweep.run").publish_projection


def reader_output(text, items):
    obj = json.loads(text)["readings"]
    if set(obj) != {r["position"] for r in items}:
        raise ValueError("Unexpected response IDs")
    fields = d.readers.SCHEMA["b2"]
    for item in obj.values():
        if (not isinstance(item, dict) or set(item) != {*fields, "evidence"}
                or not isinstance(item["evidence"], str)
                or any(item[k] not in allowed for k, allowed in fields.items())):
            raise ValueError("Invalid reader output")
    return obj


def parse(wave, meta, rec):
    status, text = d.live.response(rec)
    output = {}
    if status == "completed":
        try:
            if wave == "reader":
                output = reader_output(text, meta)
            elif wave == "choice" and meta["mode"] == "preview":
                if not re.fullmatch("[123]", text.strip()):
                    raise ValueError("Expected one ASCII digit")
                output = dict(position=int(text.strip()), text=text)
            else:
                item = json.loads(text)
                if (not isinstance(item, dict) or set(item) != {"position", "answer"}
                        or type(item["position"]) is not int or item["position"] not in (1, 2, 3)
                        or not isinstance(item["answer"], str) or not item["answer"].strip()):
                    raise ValueError("Invalid selection")
                output = dict(position=item["position"], text=item["answer"])
        except (ValueError, KeyError, TypeError, AttributeError):
            status = "invalid_output"
    if wave != "reader" and output:
        output["choice"] = int(meta["order"][output["position"] - 1])
    return status, output


def journal(wave, inventory):
    path = d.RAW / wave / "generation.sqlite3"
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone() != (inventory,):
            raise ValueError("Source journal does not match the expected wave")
        db.row_factory = sqlite3.Row
        return {r["id"]: dict(r) for r in db.execute("SELECT * FROM attempt")}


def validate_records(jobs, records):
    if set(records) != {j[0] for j in jobs}:
        raise ValueError("Journal inventory is incomplete or contains extra attempts")
    for k, model, raw, _, _ in jobs:
        if records[k]["request_sha256"] != d.sha(raw) or records[k]["model"] != model:
            raise ValueError("Receipt does not match the scheduled request")


def verified_csv(wave):
    folder = d.RESULTS / wave
    seal = json.loads((folder / "coverage.json").read_bytes())
    if (seal["wave"] != wave
            or d.sha((folder / "observations.csv").read_bytes()) != seal["observations_sha256"]
            or seal["design_sha256"] != acquisition_digest(d.LOCK)):
        raise ValueError("Public wave does not match its seal")
    return seal


def followups():
    wave = "choice"
    first, first_map, _ = d.choices()
    seal = verified_csv(wave)
    inventory = d.live.inventory(first)
    records = journal(wave, inventory)
    validate_records(first, records)
    if seal["receipts_sha256"] != receipts_hash(first, records):
        raise ValueError("Follow-up source is not the sealed parent wave")
    jobs, maps, families, blocked = [], {}, {}, []
    for key, _, raw, _, _ in first:
        m = first_map[key]
        if m["mode"] != "preview":
            continue
        status, output = parse(wave, m, records[key])
        k = key + "-follow"
        info = dict(m, parent=key, parent_status=status,
                    locked_position=output.get("position", ""), locked_choice=output.get("choice", ""))
        maps[k] = info
        if status == "completed":
            jobs.append(d.job(k, d.followup_body(json.loads(raw), output["text"], m["actual"])))
            families[k] = m["actual"]
        else:
            blocked.append(k)
    jobs, checks = d.schedule(jobs, families)
    if len(jobs) + len(blocked) != 1152:
        raise ValueError("Follow-up parents incomplete")
    return jobs, maps, checks, sorted(blocked)


def receipts_hash(jobs, records):
    return d.sha(d.packed([[k, records[k]["http"], records[k]["error"],
                            d.sha(records[k]["body"]) if records[k]["body"] else None]
                           for k, *_ in jobs]))


def projection(wave, jobs, maps, blocked, records):
    rows, usages, request_status, unmetered = [], Counter(), Counter(), 0.0
    cost = 0.0
    for k, model, raw, limit, cap in jobs:
        m = maps[k]
        rec = records[k]
        status, output = parse(wave, m, rec)
        measured = d.live.transport.meter(rec["body"], d.RATES[model])
        if measured:
            usage, price = measured
            if usage["input"] > limit - json.loads(raw)["max_completion_tokens"] or price > cap + 1e-10:
                raise ValueError("Receipt exceeds the input or cost envelope")
            usages.update(usage)
            cost += price
        else:
            unmetered += cap
        request_status[status] += 1
        if wave == "reader":
            for item in m:
                labels = output.get(item["position"], {})
                rows.append(dict(id=k, **item, status=status, **{
                    f: labels.get(f, "") for f in d.readers.SCHEMA["b2"]}))
        else:
            rows.append(dict(id=k, **m, status=status, position=output.get("position", ""),
                             choice=output.get("choice", ""), text=output.get("text", "")))
    for k in blocked:
        rows.append(dict(id=k, **maps[k], status="blocked_parent", position="", choice="", text=""))
    table = d.readers.csv_bytes(rows)
    coverage = dict(wave=wave, planned_requests=len(jobs) + len(blocked), attempted=len(records),
                    blocked=len(blocked), request_status=dict(request_status), projected_rows=len(rows),
                    row_status=dict(Counter(r["status"] for r in rows)), token_usage=dict(usages),
                    estimated_usd=round(cost, 8), unmetered_cap_usd=round(unmetered, 8),
                    observations_sha256=d.sha(table), receipts_sha256=receipts_hash(jobs, records),
                    inventory_sha256=d.live.inventory(jobs), design_sha256=acquisition_digest(d.LOCK))
    directory = d.RESULTS / wave
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as td:
        table_path = Path(td) / "observations.csv"
        with table_path.open("xb") as f:
            f.write(table)
            f.flush()
            os.fsync(f.fileno())
        publisher(directory, table_path, coverage)
    print(json.dumps(coverage, ensure_ascii=False), flush=True)


def run_wave(wave, action):
    if wave == "followup":
        jobs, maps, ncheck, blocked = followups()
    else:
        jobs, maps, ncheck = d.reading() if wave == "reader" else d.choices()
        blocked = []
    identity = d.live.inventory(jobs)
    if wave != "followup" and d.summary(jobs, maps, ncheck) != json.loads(d.LOCK.read_bytes())[wave]:
        raise ValueError("Request schedule differs from the design lock")
    if sum(j[4] for j in jobs) > d.BUDGET[wave]:
        raise ValueError("Materialized cost exceeds its ceiling")
    directory = d.RAW / wave
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    guard = directory / "generation.lock"
    try:
        stream = guard.open("x")
        new_guard = True
    except FileExistsError:
        stream = guard.open("r+")
        new_guard = False
    with stream:
        fcntl.flock(stream, fcntl.LOCK_EX if new_guard else fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = directory / "generation.sqlite3"
        public = d.RESULTS / wave
        bound = directory / "inventory.json"
        existing = path.exists()
        if not existing and (action != "run" or not new_guard or public.exists() or bound.exists()
                             or any(directory.glob("generation.sqlite3-*"))):
            raise ValueError("Original private journal is required to resume or replay this wave")
        if existing:
            with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)) as db:
                if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone() != (identity,):
                    raise ValueError("Existing journal has no matching identity")
        d.live.lock_file(bound, dict(inventory=identity, map_sha256=d.sha(d.packed(maps)), blocked=blocked,
                                     parent_receipts_sha256=verified_csv("choice")["receipts_sha256"]
                                     if wave == "followup" else None))
        if action == "run" and not public.exists():
            with closing(d.live.transport.connect_journal("generation", directory)) as db:
                d.live.transport.ensure_identity(db, identity)
                for j in jobs[:ncheck]:
                    d.live.transport.run_jobs(db, [j], d.BUDGET[wave], d.PROTOCOL, d.RATES, wave, 1)
                    db.row_factory = sqlite3.Row
                    rec = db.execute("SELECT * FROM attempt WHERE id=?", (j[0],)).fetchone()
                    db.row_factory = None
                    if parse(wave, maps[j[0]], rec)[0] != "completed":
                        raise ValueError(f"First format check failed for {j[0]}; original receipt retained")
                if jobs:
                    d.live.transport.run_jobs(db, jobs, d.BUDGET[wave], d.PROTOCOL, d.RATES,
                                              wave, 52, network_failure_limit=8)
        records = journal(wave, identity)
        validate_records(jobs, records)
        projection(wave, jobs, maps, blocked, records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "replay"))
    parser.add_argument("wave", choices=("reader", "choice", "followup", "all"))
    args = parser.parse_args()
    if d.design_lock() != json.loads(d.LOCK.read_bytes()):
        raise ValueError("Source, schedule or pre-registered plan differs from its freeze")
    for wave in (("reader", "choice", "followup") if args.wave == "all" else (args.wave,)):
        run_wave(wave, args.action)
