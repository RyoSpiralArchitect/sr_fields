"""Collect the registered waves or replay their original receipts without network access."""
import argparse
from collections import Counter
from contextlib import closing
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as s


def public(wave):
    folder = s.RESULTS / wave
    seal = json.loads((folder / "coverage.json").read_bytes())
    path = folder / "observations.csv"
    rows = s.read_csv(path)
    if (seal["wave"] != wave or seal["design_sha256"] != s.live.sha(s.LOCK.read_bytes())
            or seal["observations_sha256"] != s.live.sha(path.read_bytes())
            or len(rows) != len({r["id"] for r in rows}) or len(rows) != seal["attempted"]
            or Counter(r["status"] for r in rows) != seal["request_status"]):
        raise ValueError(f"Invalid public seal for {wave}")
    return rows, seal


def fresh_frame():
    jobs, maps, _ = s.fresh()
    rows, seal = public("parents")
    records = {r["id"]: r for r in rows}
    if seal["inventory_sha256"] != s.live.inventory(jobs) or set(records) != set(maps):
        raise ValueError("Missing or mismatched fresh choices")
    data = []
    for k, _, raw, _, _ in jobs:
        r, m = records[k], maps[k]
        if any(r[n] != str(m[n]) for n in m):
            raise ValueError("Fresh slot factors differ from design")
        data.append(dict(m, parent=k, status=r["status"], position=r["position"],
                         choice=r["choice"], digit=r["text"], old_task="", old_position="",
                         old_choice="", body=json.loads(raw)))
    return data, seal["receipts_sha256"]


def build(wave):
    if wave == "parents":
        return (*s.fresh(), {})
    if wave == "replies":
        fresh, digest = fresh_frame()
        return (*s.replies([*s.source()[0], *fresh]), dict(fresh=digest))
    rows, seal = public("replies")
    return (*s.readings(rows), dict(replies=seal["receipts_sha256"]))


def output(wave, meta, rec):
    if wave == "parents":
        return s.previous.parse("choice", dict(meta, mode="preview"), rec)
    if wave == "replies":
        return s.previous.parse("followup", meta, rec)
    status, text = s.live.response(rec)
    if status != "completed":
        return status, {}
    try:
        obj = json.loads(text)
        if not isinstance(obj, dict) or set(obj) != {"role"} or obj["role"] not in s.ROLES:
            raise ValueError("Unknown role")
    except (ValueError, KeyError, TypeError):
        return "invalid_role", {}
    return status, obj


def recover(wave, db_path, jobs, maps, dependencies):
    identity = s.live.inventory(jobs)
    with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone() != (identity,):
            raise ValueError("Receipt inventory mismatch")
        db.row_factory = sqlite3.Row
        records = {r["id"]: dict(r) for r in db.execute("SELECT * FROM attempt")}
    s.previous.validate_records(jobs, records)
    rows, usage, price, reserved = [], Counter(), 0.0, 0.0
    for k, model, raw, limit, cap in jobs:
        status, value = output(wave, maps[k], records[k])
        measured = s.live.transport.meter(records[k]["body"], s.old.RATES[model])
        if measured:
            tokens, cost = measured
            if tokens["input"] > limit - json.loads(raw)["max_completion_tokens"] or cost > cap + 1e-10:
                raise ValueError("Receipt exceeds the frozen envelope")
            usage.update(tokens)
            price += cost
        else:
            reserved += cap
        fields = ("role",) if wave == "readings" else ("position", "choice", "text")
        rows.append(dict(id=k, **maps[k], status=status, **{n: value.get(n, "") for n in fields}))
    if not rows:
        raise ValueError("No usable upstream material for this wave")
    table = s.old.readers.csv_bytes(rows)
    cover = dict(wave=wave, attempted=len(rows), request_status=dict(Counter(r["status"] for r in rows)),
                 design_sha256=s.live.sha(s.LOCK.read_bytes()), inventory_sha256=identity,
                 map_sha256=s.live.sha(s.live.packed(maps)), observations_sha256=s.live.sha(table),
                 receipts_sha256=s.previous.receipts_hash(jobs, records), upstream=dependencies,
                 token_usage=dict(usage), estimated_usd=round(price, 8), unmetered_cap_usd=round(reserved, 8))
    folder = s.RESULTS / wave
    folder.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=folder) as temp:
        p = Path(temp) / "observations.csv"
        with p.open("xb") as f:
            f.write(table)
            f.flush()
            os.fsync(f.fileno())
        s.previous.publisher(folder, p, cover)
    print(json.dumps(cover, ensure_ascii=False), flush=True)


def run_wave(wave, action):
    jobs, maps, ncheck, dependencies = build(wave)
    identity = s.live.inventory(jobs)
    if sum(j[4] for j in jobs) > s.BUDGET[wave]:
        raise ValueError(f"Materialized {wave} wave exceeds the registered rate-card ceiling")
    public_dir = s.RESULTS / wave
    if action == "run" and (public_dir / "coverage.json").is_file() and (public_dir / "observations.csv").is_file():
        _, seal = public(wave)
        if (seal["inventory_sha256"] != identity or seal["upstream"] != dependencies
                or seal["map_sha256"] != s.live.sha(s.live.packed(maps))):
            raise ValueError("Completed wave belongs to a different schedule")
        print(f"Verified {wave} from existing public receipts; no dispatch.", flush=True)
        return
    folder = s.RAW / wave
    folder.mkdir(mode=0o700, exist_ok=True, parents=True)
    guard = folder / "generation.lock"
    path = folder / "generation.sqlite3"
    if action == "replay" and not path.is_file():
        raise ValueError("Replay requires the original private journal")
    try:
        stream = guard.open("x")
        new_guard = True
    except FileExistsError:
        stream = guard.open("r+")
        new_guard = False
    with stream:
        fcntl.flock(stream, fcntl.LOCK_EX if new_guard else fcntl.LOCK_EX | fcntl.LOCK_NB)
        bound = folder / "inventory.json"
        if not path.exists() and (not new_guard or bound.exists() or public_dir.exists()
                                  or any(folder.glob("generation.sqlite3-*"))):
            raise ValueError("Prior wave state exists without its original journal")
        if path.exists():
            with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)) as db:
                if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone() != (identity,):
                    raise ValueError("Existing journal does not match this schedule")
        s.live.lock_file(bound, dict(inventory_sha256=identity, map_sha256=s.live.sha(s.live.packed(maps)),
                                     first_checks=[j[0] for j in jobs[:ncheck]], upstream=dependencies))
        if action == "run" and not public_dir.exists():
            with closing(s.live.transport.connect_journal("generation", folder)) as db:
                s.live.transport.ensure_identity(db, identity)
                for check in jobs[:ncheck]:
                    s.live.transport.run_jobs(db, [check], s.BUDGET[wave], s.old.PROTOCOL, s.old.RATES, wave, 1)
                    db.row_factory = sqlite3.Row
                    rec = db.execute("SELECT * FROM attempt WHERE id=?", (check[0],)).fetchone()
                    db.row_factory = None
                    if output(wave, maps[check[0]], rec)[0] != "completed":
                        raise ValueError(f"Scheduled format check failed for {check[0]}; receipt retained")
                s.live.transport.run_jobs(db, jobs, s.BUDGET[wave], s.old.PROTOCOL, s.old.RATES,
                                         wave, 40, network_failure_limit=8)
        recover(wave, path, jobs, maps, dependencies)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "replay"))
    parser.add_argument("wave", choices=("all", "parents", "replies", "readings"))
    args = parser.parse_args()
    s.verify_lock()
    for wave in (("parents", "replies", "readings") if args.wave == "all" else (args.wave,)):
        run_wave(wave, args.action)
