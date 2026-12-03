"""Freeze, run once per scheduled ID, and replay the bilingual choice experiment."""

import argparse
import csv
from collections import Counter
from contextlib import closing
import fcntl
import itertools
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUN = ROOT / ".runs" / HERE.name
RESULT = HERE / "results"
sys.path.insert(0, str(HERE.with_name("correction-scope-live")))
sys.path.insert(0, str(ROOT / "runtime"))
import live
from field_observatory.prompts import catalog, compile_prompt

CONFIG = json.loads((HERE / "protocol.json").read_text())
MODEL = CONFIG["model"]
SCHEMA = dict(
    type="object",
    additionalProperties=False,
    required=["position", "reason"],
    properties={"position": {"type": "integer", "enum": [1, 2, 3]}, "reason": {"type": "string"}},
)


def design():
    fields = [f["id"] for f in catalog()[0]["fields"]]
    policies = {"baseline": [], **{f: [f] for f in fields}, "all": fields}
    assert len(fields) == 12 and MODEL == live.MODEL
    jobs = []
    rows = {}
    prompts = {}
    for lang, options in CONFIG["questions"].items():
        for policy, selection in policies.items():
            prompt = compile_prompt(
                preset="custom",
                mode="structured" if selection else "baseline",
                language=lang,
                field_ids=selection,
            )
            prompts[lang + "-" + policy] = prompt["instructions_sha256"]
            for seq in itertools.permutations("123"):
                order = "".join(seq)
                menu = "\n".join(f"{n}. {options[int(q) - 1]}" for n, q in enumerate(seq, 1))
                messages = [
                    dict(role="system", content=prompt["instructions"]),
                    dict(role="user", content=CONFIG["task"][lang] + "\n\n" + menu),
                ]
                for seed in range(CONFIG["first_seed"], CONFIG["first_seed"] + CONFIG["seed_count"]):
                    key = f"tqc-{lang}-{policy}-{order}-{seed}"
                    body = dict(
                        model=MODEL,
                        messages=messages,
                        temperature=CONFIG["temperature"],
                        top_p=1,
                        seed=seed,
                        n=1,
                        max_completion_tokens=CONFIG["max_completion_tokens"],
                        store=False,
                        service_tier="default",
                        response_format=dict(
                            type="json_schema",
                            json_schema=dict(name="selection", strict=True, schema=SCHEMA),
                        ),
                    )
                    rows[key] = dict(id=key, language=lang, policy=policy, seed=seed, order=order)
                    jobs.append((key, MODEL, live.packed(body), *live.cost_limit(body)))
    jobs.sort(key=lambda j: live.sha(live.packed([CONFIG["order_salt"], j[0]])))
    assert len(jobs) == len(rows) == 8064
    lock = dict(
        requests=len(jobs),
        ordered_payloads_sha256=live.inventory(jobs),
        system_hashes=prompts,
        sources={n: live.sha((HERE / n).read_bytes()) for n in ("protocol.json", "plan.md")},
        maximum_rate_card_usd=round(sum(j[4] for j in jobs), 6),
        model=MODEL,
        rates=live.RATES[MODEL],
    )
    return jobs, rows, lock


def run(jobs, lock, *, run_dir=RUN):
    with (run_dir / "generation.lock").open("a") as guard:
        fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with closing(live.transport.connect_journal("generation", run_dir)) as db:
            live.transport.ensure_identity(db, lock["ordered_payloads_sha256"])
            exists = db.execute(
                "select http,error,body,model from attempt where id=?", (jobs[0][0],)
            ).fetchone()
            if exists is None:
                live.transport.run_jobs(
                    db, jobs[:1], CONFIG["budget_usd"], CONFIG, live.RATES, "first scheduled slot", 1
                )
            db.row_factory = sqlite3.Row
            rec = dict(db.execute("select * from attempt where id=?", (jobs[0][0],)).fetchone())
            if live.response(rec)[0] != "completed":
                raise ValueError("Inspect first scheduled response before continuing")
            db.row_factory = None
            live.transport.run_jobs(
                db,
                jobs,
                CONFIG["budget_usd"],
                CONFIG,
                live.RATES,
                "choice",
                64,
                network_failure_limit=8,
            )


def recover(jobs, rows, *, run_dir=RUN, results=RESULT):
    path = run_dir / "generation.sqlite3"
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        recs = {r["id"]: dict(r) for r in db.execute("select * from attempt")}
    if set(recs) != set(rows):
        raise ValueError("Incomplete scheduled inventory")
    out = []
    usage = Counter()
    cost = unknown = 0.0
    fingerprint = Counter()
    statuses = Counter()
    hashes = []
    for key, _, payload, tok_cap, cap in jobs:
        r = recs[key]
        row = rows[key]
        assert r["request_sha256"] == live.sha(payload)
        status, fragment = live.response(r)
        choice = pos = reason = ""
        if status == "completed":
            try:
                obj = json.loads(fragment)
                assert (
                    set(obj) == {"position", "reason"}
                    and type(obj["position"]) is int
                    and obj["position"] in (1, 2, 3)
                )
                assert isinstance(obj["reason"], str) and obj["reason"].strip()
                pos = obj["position"]
                reason = obj["reason"]
                choice = int(row["order"][pos - 1])
            except (AssertionError, KeyError, TypeError, ValueError):
                status = "invalid_schema"
        m = live.transport.meter(r["body"], live.RATES[MODEL])
        if m:
            assert m[0]["input"] <= tok_cap - CONFIG["max_completion_tokens"]
            usage.update(m[0])
            cost += m[1]
            fp = json.loads(r["body"]).get("system_fingerprint")
            fingerprint[live.sha(fp.encode())[:12] if fp else "unreported"] += 1
        else:
            unknown += cap
        statuses[status] += 1
        out.append(dict(**row, status=status, choice=choice, position=pos, reason=reason))
        hashes.append([key, r["http"], r["error"], live.sha(r["body"]) if r["body"] else None])
    results.mkdir(exist_ok=True)
    target = results / "observations.csv"
    tmp = target.with_suffix(".tmp")
    with tmp.open("w", newline="") as dest:
        w = csv.DictWriter(dest, fieldnames=out[0], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    tmp.replace(target)
    coverage = dict(
        planned=len(rows),
        sent=len(recs),
        status=statuses,
        usage=usage,
        usage_estimate_usd=round(cost, 8),
        unknown_max_usd=round(unknown, 8),
        fingerprints=fingerprint,
        receipts_sha256=live.sha(live.packed(hashes)),
        observations_sha256=live.sha(target.read_bytes()),
    )
    live.lock_file(results / "coverage.json", coverage)
    print(json.dumps(coverage), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "generate", "recover", "check"))
    args = p.parse_args()
    jobs, rows, lock = design()
    target = HERE / "design-lock.json"
    if args.action == "freeze":
        live.lock_file(target, lock)
        print("Frozen", len(jobs), "requests. Envelope USD:", lock["maximum_rate_card_usd"])
    else:
        if json.loads(target.read_text()) != lock:
            raise ValueError("Frozen design changed")
        if args.action == "generate":
            RUN.mkdir(parents=True, exist_ok=True, mode=0o700)
            run(jobs, lock)
        if args.action in ("generate", "recover"):
            recover(jobs, rows)
        else:
            print("Verified frozen payloads", len(jobs))
