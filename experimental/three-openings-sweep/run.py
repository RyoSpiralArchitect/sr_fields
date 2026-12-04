"""Freeze, execute and replay the bilingual three-opening sweep."""

import argparse
from collections import Counter
from contextlib import closing
import csv
import fcntl
from importlib import import_module
import itertools
import json
import math
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / ".runs" / HERE.name
RESULTS = HERE / "results"
sys.path.insert(0, str(HERE.parent))
original = import_module("three-questions-choice.run")
live = original.live
COLUMNS = ("id", "task", "language", "policy", "temperature", "seed", "item",
           "order", "status", "text", "position", "choice")


def stimuli(config, lang):
    options = config["questions"][lang]
    for item, utterance in enumerate(options, 1):
        yield "direct", item, "", utterance
    for perm in itertools.permutations("123"):
        order = "".join(perm)
        menu = "\n".join(f"{i}. {options[int(q) - 1]}" for i, q in enumerate(perm, 1))
        yield "choice", "", order, config["task"][lang] + "\n\n" + menu


def design():
    cfg = json.loads((HERE / "protocol.json").read_bytes())
    model = cfg["model"]
    fields = [f["id"] for f in original.catalog()[0]["fields"]]
    policies = {"baseline": [], **{field: [field] for field in fields}, "all": fields}
    if (len(policies) != 14 or model != original.MODEL or set(cfg["questions"]) != {"ja", "en"}
            or any(len(q) != 3 or len(set(q)) != 3 for q in cfg["questions"].values())
            or cfg["temperatures"] != [0, 0.4, 0.8, 1.2] or cfg["seed_count"] != 32):
        raise ValueError("The sweep requires the planned 32,256 coordinates")
    seeds = range(cfg["first_seed"], cfg["first_seed"] + cfg["seed_count"])
    jobs, rows, prompts = [], {}, {}
    for lang in ("ja", "en"):
        for policy, selection in policies.items():
            prompt = original.compile_prompt(preset="custom", mode="structured" if selection else "baseline",
                                             language=lang, field_ids=selection)
            prompts[lang + "-" + policy] = prompt["instructions_sha256"]
            for task, item, order, utterance in stimuli(cfg, lang):
                body = dict(model=model, messages=[dict(role="system", content=prompt["instructions"]),
                                                   dict(role="user", content=utterance)],
                            max_completion_tokens=cfg["max_completion_tokens"], top_p=1, n=1,
                            store=False, service_tier="default")
                if task == "choice":
                    body["response_format"] = dict(type="json_schema", json_schema=dict(
                        name="selection", strict=True, schema=original.SCHEMA))
                allowance = live.cost_limit(body)
                for temp, seed in itertools.product(cfg["temperatures"], seeds):
                    key = f"open-{task}-{lang}-{policy}-t{temp:g}-{item or order}-{seed}"
                    rows[key] = dict(id=key, task=task, language=lang, policy=policy, temperature=temp,
                                     seed=seed, item=item, order=order)
                    jobs.append((key, model, live.packed(dict(body, temperature=temp, seed=seed)), *allowance))
    jobs.sort(key=lambda j: live.sha(live.packed([cfg["order_salt"], j[0]])))
    # The actual first two requests exercise both formats and are part of the frozen schedule.
    second = next(i for i, job in enumerate(jobs) if rows[job[0]]["task"] != rows[jobs[0][0]]["task"])
    jobs.insert(1, jobs.pop(second))
    assert len(jobs) == len(rows) == 32256
    cap = math.fsum(j[4] for j in jobs)
    if cap > cfg["budget_usd"]:
        raise ValueError(f"Full rate-card bound USD {cap:.6f} exceeds budget USD {cfg['budget_usd']}")
    lock = dict(requests=len(rows), by_task=dict(Counter(r["task"] for r in rows.values())),
                model=model, rates=live.RATES[model], system_hashes=prompts,
                first_two=[j[0] for j in jobs[:2]], ordered_payloads_sha256=live.inventory(jobs),
                sources={n: live.sha((HERE / n).read_bytes()) for n in ("protocol.json", "plan.md", "metrics.json")},
                maximum_rate_card_usd=round(cap, 6))
    return cfg, jobs, rows, lock


def outcome(row, rec):
    status, fragment = live.response(rec)
    if status != "completed" or row["task"] == "direct":
        return status, fragment, "", ""
    try:
        obj = json.loads(fragment)
        if (not isinstance(obj, dict) or set(obj) != {"position", "reason"}
                or type(obj["position"]) is not int or obj["position"] not in (1, 2, 3)
                or not isinstance(obj["reason"], str) or not obj["reason"].strip()):
            raise ValueError("Invalid menu response")
        pos = obj["position"]
        return status, obj["reason"], pos, int(row["order"][pos - 1])
    except (ValueError, TypeError):
        return "invalid_schema", "", "", ""


def generate(cfg, jobs, rows, lock):
    if any(p.suffix in {".csv", ".json", ".svg"} for p in RESULTS.rglob("*")):
        if not all((RESULTS / name).is_file() for name in ("coverage.json", "observations.csv")):
            raise ValueError("Incomplete public results; recover from the original journal")
        verify(jobs, rows)
        return
    RUN.mkdir(parents=True, exist_ok=True, mode=0o700)
    guard_path = RUN / "generation.lock"
    try:
        stream = guard_path.open("x")
        first_run = True
    except FileExistsError:
        stream = guard_path.open("r+")
        first_run = False
    with stream as guard:
        # A concurrent follower may briefly lock a just-created file before its creator.
        flags = fcntl.LOCK_EX if first_run else fcntl.LOCK_EX | fcntl.LOCK_NB
        fcntl.flock(guard, flags)
        journal = RUN / "generation.sqlite3"
        existing_journal = journal.exists()
        if not existing_journal and (not first_run or (RUN / "partial").exists()
                                     or any(RUN.glob("generation.sqlite3-*"))):
            raise ValueError("Prior generation state exists without the original journal")
        if existing_journal:
            connection = sqlite3.connect(journal.resolve().as_uri() + "?mode=rw", uri=True, timeout=10)
        else:
            connection = live.transport.connect_journal("generation", RUN)
        with closing(connection) as db:
            if existing_journal:
                try:
                    identity = db.execute("SELECT value FROM meta WHERE name='request_inventory_sha256'").fetchone()
                except sqlite3.DatabaseError as error:
                    raise ValueError("Existing journal lacks the matching request inventory") from error
                if identity != (lock["ordered_payloads_sha256"],):
                    raise ValueError("Existing journal lacks the matching request inventory")
            else:
                live.transport.ensure_identity(db, lock["ordered_payloads_sha256"])
            for job in jobs[:2]:
                key = job[0]
                if db.execute("select 1 from attempt where id=?", (key,)).fetchone() is None:
                    live.transport.run_jobs(db, [job], cfg["budget_usd"], cfg, live.RATES, key, 1)
                db.row_factory = sqlite3.Row
                rec = db.execute("select * from attempt where id=?", (key,)).fetchone()
                db.row_factory = None
                if outcome(rows[key], rec)[0] != "completed":
                    raise ValueError(f"First {rows[key]['task']} slot failed; inspect the preserved receipt")
            state = live.transport.run_jobs(db, jobs, cfg["budget_usd"], cfg, live.RATES,
                                            "three-openings", 64, network_failure_limit=8)
            if state["attempts"] != len(jobs):
                raise ValueError("Generation ended before the schedule was exhausted")
        recover(cfg, jobs, rows, lock)


def publish_projection(directory, table, coverage):
    """Complete the public pair from staged files, preserving any surviving evidence."""
    summary = table.with_name("coverage.json")
    summary_bytes = live.formatted(coverage)
    with summary.open("xb") as stream:
        stream.write(summary_bytes)
        stream.flush()
        os.fsync(stream.fileno())
    ledger = directory / table.name
    seal = directory / summary.name
    fd = os.open(directory, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        has_ledger = ledger.exists()
        if has_ledger and live.sha(ledger.read_bytes()) != coverage["observations_sha256"]:
            raise ValueError("Recovered observations differ from the surviving public ledger")
        existing = seal.read_bytes() if seal.exists() else None
        if existing is not None and existing != summary_bytes:
            # Older writers could leave a JSON prefix before publishing the table.
            if not summary_bytes.startswith(existing):
                raise ValueError("Recovered coverage differs from the surviving public record")
            if not has_ledger and not any(
                f'"{key}": "{coverage[key]}"'.encode("ascii") in existing
                for key in ("observations_sha256", "receipts_sha256")
            ):
                raise ValueError("Partial coverage needs the original public ledger or a complete archived digest")
        if not has_ledger:
            os.link(table, ledger)
        if existing is None:
            os.link(summary, seal)
        elif existing != summary_bytes:
            summary.replace(seal)
        os.fsync(fd)
    finally:
        os.close(fd)


def recover(cfg, jobs, rows, lock):
    path = RUN / "generation.sqlite3"
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        identity = db.execute("select value from meta where name='request_inventory_sha256'").fetchone()
        if not identity or identity[0] != lock["ordered_payloads_sha256"]:
            raise ValueError("Wrong generation journal")
        records = {r["id"]: r for r in db.execute("select * from attempt")}
    if records.keys() - rows.keys():
        raise ValueError("Unknown attempted slot in journal")
    complete = len(records) == len(jobs)
    dest = RESULTS if complete else RUN / "partial"
    dest.mkdir(exist_ok=True)
    usage, statuses, fingerprints = Counter(), Counter(), Counter()
    hashes = []
    cost = unknown = 0.0
    with TemporaryDirectory(dir=dest) as scratch:
        table = Path(scratch) / "observations.csv"
        with table.open("w", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
            writer.writeheader()
            for key, model, payload, tokens, cap in jobs:
                row, rec = rows[key], records.get(key)
                status, value, pos, choice = outcome(row, rec)
                writer.writerow(dict(**row, status=status, text=value, position=pos, choice=choice))
                statuses[status] += 1
                if rec is None:
                    continue
                if rec["model"] != model or rec["request_sha256"] != live.sha(payload):
                    raise ValueError(f"Request identity mismatch at {key}")
                raw = rec["body"]
                measured = live.transport.meter(raw, live.RATES[model])
                if measured:
                    counters, charge = measured
                    if (counters["input"] > tokens - cfg["max_completion_tokens"]
                            or counters["output"] > cfg["max_completion_tokens"]):
                        raise ValueError(f"Usage exceeded the slot envelope at {key}")
                    cost += charge
                    usage.update(counters)
                    fp = json.loads(raw).get("system_fingerprint")
                    fingerprints[live.sha(fp.encode())[:12] if fp else "unreported"] += 1
                else:
                    unknown += cap
                hashes.append([key, rec["http"], rec["error"], live.sha(raw) if raw else None])
            if complete:
                out.flush()
                os.fsync(out.fileno())
        coverage = dict(planned=len(rows), attempted=len(records), status=dict(statuses),
                        usage=dict(usage), usage_estimate_usd=round(cost, 8), unknown_max_usd=round(unknown, 8),
                        fingerprints=dict(fingerprints), receipts_sha256=live.sha(live.packed(hashes)),
                        observations_sha256=live.sha(table.read_bytes()))
        if complete:
            publish_projection(dest, table, coverage)
        else:
            (dest / "coverage.json").write_bytes(live.formatted(coverage))
            table.replace(dest / table.name)
    print(json.dumps({k: coverage[k] for k in ("planned", "attempted", "status", "usage_estimate_usd",
                                                "unknown_max_usd")}), flush=True)


def verify(jobs, rows):
    coverage = json.loads((RESULTS / "coverage.json").read_bytes())
    table = RESULTS / "observations.csv"
    if live.sha(table.read_bytes()) != coverage["observations_sha256"]:
        raise ValueError("Published observation ledger digest changed")
    status_counts = Counter()
    with table.open(newline="", encoding="utf-8") as dest:
        reader = csv.DictReader(dest)
        if tuple(reader.fieldnames or ()) != COLUMNS:
            raise ValueError("Wrong public columns")
        for job, record in itertools.zip_longest(jobs, reader):
            if job is None or record is None:
                raise ValueError("Public ledger length differs from plan")
            row = rows[job[0]]
            if any(record[k] != str(v) for k, v in row.items()):
                raise ValueError(f"Public coordinate mismatch: {job[0]}")
            status_counts[record["status"]] += 1
            if record["status"] == "completed":
                if not record["text"].strip():
                    raise ValueError("Empty completed outcome")
                if row["task"] == "choice":
                    pos = record["position"]
                    if pos not in ("1", "2", "3") or record["choice"] != row["order"][int(pos) - 1]:
                        raise ValueError("Choice/position mismatch")
                    continue
            elif record["text"]:
                raise ValueError("Ineligible slot has nonempty text")
            if record["position"] or record["choice"]:
                raise ValueError("Unexpected menu result")
    if (dict(status_counts) != coverage["status"] or coverage["attempted"] != len(jobs)
            or coverage["planned"] != len(rows) or status_counts["unattempted"]):
        raise ValueError("Coverage does not match the complete public ledger")
    print("Verified", len(rows), "public slots.", dict(status_counts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["freeze", "check", "generate", "recover", "verify"])
    action = parser.parse_args().action
    config, jobs, rows, lock = design()
    lock_path = HERE / "design-lock.json"
    if action == "freeze":
        live.lock_file(lock_path, lock)
        print("Frozen", len(rows), "slots; maximum rate-card USD", lock["maximum_rate_card_usd"])
    elif json.loads(lock_path.read_bytes()) != lock:
        raise ValueError("Frozen experiment has changed")
    elif action == "check":
        print("Verified frozen schedule", lock["requests"], lock["ordered_payloads_sha256"])
    elif action == "verify":
        verify(jobs, rows)
    elif action == "generate":
        generate(config, jobs, rows, lock)
    else:
        recover(config, jobs, rows, lock)


if __name__ == "__main__":
    main()
