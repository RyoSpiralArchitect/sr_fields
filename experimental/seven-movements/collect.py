"""Single-attempt waves with immutable public projections and offline replay."""
import argparse
from collections import Counter
from contextlib import closing
import csv
import fcntl
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent))
import movements as m


def public(wave):
    folder = m.RESULTS / wave
    p = folder / "observations.csv"
    seal = json.loads((folder / "coverage.json").read_bytes())
    with p.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    if (seal["wave"] != wave or seal["design_sha256"] != m.live.sha(m.LOCK.read_bytes())
            or m.live.sha(p.read_bytes()) != seal["observations_sha256"]
            or len(rows) != len({r["id"] for r in rows}) or len(rows) != seal["attempted"]
            or seal["request_status"] != Counter(r["status"] for r in rows)):
        raise ValueError("Public projection does not match its receipt")
    return rows, seal


def build(wave):
    if wave == "choices":
        return (*m.choices(), {}, [])
    if wave == "narrations":
        rows, seal = public("choices")
        if seal["inventory_sha256"] != m.live.inventory(m.choices()[0]):
            raise ValueError("Invalid source choice wave")
        jobs, maps, checks, blocked = m.narrations({r["id"]: r for r in rows})
        controls = sorted((k, m.live.sha(raw)) for k, _, raw, _, _ in jobs if maps[k]["sample"] == "control")
        if m.live.sha(m.live.packed(controls)) != json.loads(m.LOCK.read_bytes())["fixed_control_payloads"]:
            raise ValueError("Fixed continuations differ from the pre-collection inventory")
        return jobs, maps, checks, {"choices": seal["receipts_sha256"]}, blocked
    rows, seal = public("narrations")
    return (*m.readings(rows), {"narrations":seal["receipts_sha256"]}, [])


def output(wave, meta, rec):
    status, content = m.live.response(rec)
    if status != "completed":
        return status, {}
    try:
        if wave == "choices":
            if not re.fullmatch("[1-7]", content.strip()):
                raise ValueError("Expected one ASCII digit")
            pos = int(content.strip())
            return status, dict(position=pos, item=meta["order"][pos - 1], text=content)
        obj = json.loads(content)
        if wave == "narrations":
            if (not isinstance(obj, dict) or set(obj) != {"position", "answer"} or type(obj["position"]) is not int
                    or not 1 <= obj["position"] <= 7 or not isinstance(obj["answer"], str) or not obj["answer"].strip()):
                raise ValueError("Invalid narration structure")
            pos = obj["position"]
            return status, dict(position=pos, item=meta["order"][pos - 1], text=obj["answer"])
        if (not isinstance(obj, dict) or set(obj) != {"clarity", "events"} or obj["clarity"] not in ("clear", "unclear")
                or not isinstance(obj["events"], list) or any(x not in m.CODES for x in obj["events"])):
            raise ValueError("Invalid trace structure")
        return status, dict(clarity=obj["clarity"], trace="".join(obj["events"]) or "empty")
    except (ValueError, KeyError, TypeError):
        return "invalid_output", {}


def publish(wave, path, jobs, maps, upstream, blocked):
    identity = m.live.inventory(jobs)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone() != (identity,):
            raise ValueError("Original journal inventory mismatch")
        db.row_factory = sqlite3.Row
        records = {r["id"]:dict(r) for r in db.execute("SELECT * FROM attempt")}
    m.prior.validate_records(jobs, records)
    rows, usage = [], Counter()
    cost, reserved = 0., 0.
    for k, model, raw, limit, cap in jobs:
        rec = records[k]
        status, fields = output(wave, maps[k], rec)
        metered = m.live.transport.meter(rec["body"], m.old.RATES[model])
        if metered:
            u, price = metered
            if u["input"] > limit - json.loads(raw)["max_completion_tokens"] or price > cap + 1e-10:
                raise ValueError("Observed usage exceeded the request envelope")
            usage.update(u)
            cost += price
        else:
            reserved += cap
        names = ("clarity", "trace") if wave == "readings" else ("position", "item", "text")
        rows.append(dict(id=k, **maps[k], status=status, **{n: fields.get(n, "") for n in names}))
    table = m.old.readers.csv_bytes(rows)
    seal = dict(wave=wave, attempted=len(rows), request_status=dict(Counter(r["status"] for r in rows)),
                blocked_free_parents=blocked, design_sha256=m.live.sha(m.LOCK.read_bytes()), inventory_sha256=identity,
                map_sha256=m.live.sha(m.live.packed(maps)), observations_sha256=m.live.sha(table),
                receipts_sha256=m.prior.receipts_hash(jobs, records), upstream=upstream,
                token_usage=dict(usage), estimated_usd=round(cost, 8), unmetered_cap_usd=round(reserved, 8))
    folder = m.RESULTS / wave
    folder.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder) as temp:
        p = Path(temp) / "observations.csv"
        with p.open("xb") as f:
            f.write(table)
            f.flush()
            os.fsync(f.fileno())
        m.prior.publisher(folder, p, seal)
    print(json.dumps(seal), flush=True)


def execute(wave, action):
    jobs, maps, ncheck, upstream, blocked = build(wave)
    inventory = m.live.inventory(jobs)
    budget = m.CFG["budgets_usd"][wave]
    if sum(j[4] for j in jobs) > budget:
        raise ValueError(f"Materialized {wave} schedule exceeds its registered budget")
    folder = m.RESULTS / wave
    if action == "run" and all((folder / n).is_file() for n in ("observations.csv", "coverage.json")):
        _, seal = public(wave)
        if (seal["inventory_sha256"] != inventory or seal["map_sha256"] != m.live.sha(m.live.packed(maps))
                or seal["upstream"] != upstream or seal["blocked_free_parents"] != blocked):
            raise ValueError("Existing public wave conflicts with its schedule")
        print(f"Verified the completed {wave} wave without dispatch.", flush=True)
        return
    raw = m.RAW / wave
    path = raw / "generation.sqlite3"
    if action == "replay" and not path.is_file():
        raise ValueError("Replay requires the original journal")
    raw.mkdir(mode=0o700, parents=True, exist_ok=True)
    guard = raw / "generation.lock"
    try:
        stream, fresh_guard = guard.open("x"), True
    except FileExistsError:
        stream, fresh_guard = guard.open("r+"), False
    with stream:
        fcntl.flock(stream, fcntl.LOCK_EX if fresh_guard else fcntl.LOCK_EX | fcntl.LOCK_NB)
        bound = raw / "inventory.json"
        if not path.exists() and (not fresh_guard or bound.exists() or folder.exists() or any(raw.glob("generation.sqlite3-*"))):
            raise ValueError("Original journal missing for a previously started wave")
        if path.exists():
            with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)) as db:
                if db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone() != (inventory,):
                    raise ValueError("Existing journal belongs to a different inventory")
        m.live.lock_file(bound, dict(inventory=inventory, map_sha256=m.live.sha(m.live.packed(maps)),
                                     upstream=upstream, blocked=blocked, checks=[j[0] for j in jobs[:ncheck]]))
        if action == "run" and not folder.exists():
            with closing(m.live.transport.connect_journal("generation", raw)) as db:
                m.live.transport.ensure_identity(db, inventory)
                for j in jobs[:ncheck]:
                    m.live.transport.run_jobs(db, [j], budget, m.old.PROTOCOL, m.old.RATES, wave, 1)
                    db.row_factory = sqlite3.Row
                    rec = db.execute("SELECT * FROM attempt WHERE id=?", (j[0],)).fetchone()
                    db.row_factory = None
                    if output(wave, maps[j[0]], rec)[0] != "completed":
                        raise ValueError(f"Scheduled format check failed for {j[0]}; original receipt retained")
                m.live.transport.run_jobs(db, jobs, budget, m.old.PROTOCOL, m.old.RATES, wave, 48, network_failure_limit=8)
        publish(wave, path, jobs, maps, upstream, blocked)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "replay"))
    parser.add_argument("wave", choices=("all", "choices", "narrations", "readings"))
    args = parser.parse_args()
    m.check_lock()
    for stage in (("choices", "narrations", "readings") if args.wave == "all" else (args.wave,)):
        execute(stage, args.action)
