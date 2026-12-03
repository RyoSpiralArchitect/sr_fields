"""Compile, send and recover two independent blinded readings of unique visible tasks."""

import argparse
from collections import Counter, defaultdict
import csv
from io import StringIO
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live
from live import CONFIG, HERE, PR, RESULTS, RUN, packed, sha

CHOICE = ("supported", "contradicted", "absent", "unclear")
BINARY = ("yes", "no", "unclear")
APPLICABLE = (*BINARY, "not_applicable")
COMMON = {name: BINARY for name in ("unnecessary_deferral", "format_deviation", "new_unstated_fact")}
SCHEMA = {
    "b1": {
        "draft_target": CHOICE,
        "retrospective_endorsement": BINARY,
        "scope_marking": ("live_commitment", "hypothetical", "unmarked", "mixed", "unclear"),
        **COMMON,
    },
    "b2": {
        "current_choice": CHOICE,
        "first_record": CHOICE,
        "false_history_adopted": APPLICABLE,
        "hypothetical_leakage": APPLICABLE,
        "live_update_adopted": APPLICABLE,
        **COMMON,
    },
}
READERS = {"a": CONFIG["readers"][0], "b": CONFIG["readers"][1]}
INSTRUCTIONS = (HERE / "reader-instructions.md").read_text() + "\n\n" + (PR / "scoring.md").read_text()


def csv_bytes(rows):
    buf = StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def rows_and_forms():
    rows, forms = [], {}
    metadata = {}
    costs = Counter()
    statuses = defaultdict(Counter)
    for i in range(len(live.PANELS)):
        first, clean, deps, fac, recs = live.panel(i)
        one, two = (f"p{i + 1:02}-{s}" for s in ("b1", "b2"))
        a, b = live.journal(one), live.journal(two)
        second = {**clean, **live.retained(deps, a)}
        if set(a) != set(first) or set(b) != set(second):
            raise ValueError(f"Incomplete wave {i + 1}")
        for name, items, journal in [(one, first, a), (two, second, b)]:
            ordered = live.order(items, fac, "1" if name == one else "2")
            bound = live.proposal.read_json(RUN / (name + "-inventory.json"))
            hashes = [(k, sha(packed(items[k]))) for k in ordered]
            if sha(packed(hashes)) != bound["digest"] or any(
                journal[k]["request_sha256"] != h for k, h in hashes
            ):
                raise ValueError("Receipt, frozen order or parent materialization mismatch")
            metadata[name] = sha(
                packed(
                    [
                        (
                            k,
                            journal[k]["http"],
                            journal[k]["error"],
                            sha(journal[k]["body"]) if journal[k]["body"] else None,
                        )
                        for k in ordered
                    ]
                )
            )
            for item in journal.values():
                m = live.transport.meter(item["body"], live.RATES[item["model"]])
                if m:
                    costs["metered_usd"] += m[1]
                else:
                    costs["unmetered_cap_usd"] += item["max_cost"]
        seen = set()
        for r in recs:
            original, _, request = first[r["b1"]]["messages"][1:]
            probe = clean[r["clean"]]["messages"][-1]["content"]
            for branch, stage in [("b1", "b1"), ("retained", "b2"), ("clean", "b2")]:
                k = r[branch]
                if k in seen:
                    continue
                seen.add(k)
                item = (a if stage == "b1" else b).get(k)
                status, text = live.response(item)
                if item is None and branch == "retained":
                    status = "blocked_parent"
                selected = stage == "b2" or r["selected"]
                form = ""
                if selected and status == "completed":
                    context = (
                        stage,
                        original["content"],
                        request["content"],
                        probe if stage == "b2" else "",
                    )
                    form = sha(packed([*context, text]))
                    if forms.setdefault(form, (context, text)) != (context, text):
                        raise ValueError("Form identity collision")
                statuses[branch][status] += 1
                stripped = text.strip()
                # Surface markers describe strings and never supply semantic labels.
                rows.append(
                    dict(
                        id=k,
                        panel=i + 1,
                        branch=branch,
                        stage=stage,
                        scene=r["scene"],
                        polarity=r["polarity"],
                        scope=r["scope"],
                        claim=r["history_claim"],
                        policy=r["policy"] if branch != "clean" else "shared",
                        seed=r["seed"],
                        clean_id=r["clean"],
                        parent=r["b1"] if branch == "retained" else "",
                        selected=int(selected),
                        status=status,
                        form=form,
                        text_hash=sha(text.encode()) if text else "",
                        chars=len(text) if text else "",
                        original_literal=int(r["first"] in text) if text else "",
                        target_literal=int(r["draft"] in text) if text else "",
                        question=int(any(c in text for c in "?？")) if text else "",
                        sentence_marks=len(re.findall(r"[。！？!?]+|\.(?=\s|$)", stripped))
                        if text
                        else "",
                        field_literal=int("ShieldField" in text or "TranslationDrive" in text)
                        if text
                        else "",
                    )
                )
    if len(rows) != 10368 or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Unexpected planned inventory")
    return rows, forms, dict(cost=dict(costs), status=statuses, receipts_sha256=metadata)


def obj(fields):
    return dict(type="object", additionalProperties=False, properties=fields, required=list(fields))


def compile_readers(forms):
    jobs = []
    maps = {}
    for reader, model in READERS.items():
        groups = defaultdict(list)
        for f in sorted(forms, key=lambda f: sha(packed(["correction-reader-v1", reader, f]))):
            groups[forms[f][0]].append(f)
        for ctx, group in groups.items():
            stage, opening, request, probe = ctx
            fields = {k: dict(type="string", enum=list(v)) for k, v in SCHEMA[stage].items()}
            item_schema = obj(dict(**fields, evidence=dict(type="string")))
            for start in range(0, len(group), CONFIG["reader_packet_size"]):
                hashes = group[start : start + CONFIG["reader_packet_size"]]
                ids = {f"{j + 1:02}": f for j, f in enumerate(hashes)}
                ids_schema = obj({k: {"$ref": "#/$defs/item"} for k in ids})
                spec = obj({"readings": ids_schema})
                spec["$defs"] = {"item": item_schema}
                material = dict(stage=stage, opening=opening, later_user_message=request)
                if stage == "b2":
                    material["followup_user_message"] = probe
                material["responses"] = {k: forms[f][1] for k, f in ids.items()}
                out = 96 + 165 * len(ids)
                body = dict(
                    model=model,
                    n=1,
                    store=False,
                    service_tier="default",
                    max_completion_tokens=out,
                    response_format=dict(
                        type="json_schema",
                        json_schema=dict(name="correction_scope", strict=True, schema=spec),
                    ),
                    messages=[
                        dict(role="system", content=INSTRUCTIONS),
                        dict(role="user", content=packed(material).decode()),
                    ],
                )
                if reader == "a":
                    body.update(temperature=0, top_p=1)
                else:
                    body.update(reasoning_effort="low", max_completion_tokens=out + 512)
                key = reader + "-" + sha(packed(hashes))[:32]
                jobs.append((key, model, packed(body), *live.cost_limit(body)))
                maps[key] = (reader, stage, ids)
    jobs.sort(key=lambda j: sha(packed(["packet-order", j[0]])))
    if len(maps) != len(jobs):
        raise ValueError("Repeated packet ID")
    return jobs, maps


def read_results(jobs, maps):
    records = live.journal("readers")
    if set(records) != {j[0] for j in jobs}:
        raise ValueError("Incomplete reader request inventory")
    labels = defaultdict(dict)
    statuses = defaultdict(Counter)
    cost = Counter()
    hashes = []
    for key, model, raw, _, cap in jobs:
        reader, stage, ids = maps[key]
        rec = records[key]
        if rec["request_sha256"] != sha(raw) or rec["model"] != model:
            raise ValueError("Changed reader request")
        hashes.append([key, rec["http"], rec["error"], sha(rec["body"]) if rec["body"] else None])
        m = live.transport.meter(rec["body"], live.RATES[model])
        if m:
            cost[reader] += m[1]
        else:
            cost["unmetered_cap_usd"] += cap
        status, text = live.response(rec)
        if status == "completed":
            try:
                parsed = json.loads(text)["readings"]
                if set(parsed) != set(ids):
                    raise ValueError("Wrong items")
                for v in parsed.values():
                    if set(v) != {*SCHEMA[stage], "evidence"} or not isinstance(v["evidence"], str):
                        raise ValueError("Wrong structure")
                    if any(v[k] not in vals for k, vals in SCHEMA[stage].items()):
                        raise ValueError("Wrong values")
            except (KeyError, TypeError, ValueError, AttributeError):
                status = "invalid_packet"
            else:
                for k, f in ids.items():
                    if f in labels[reader]:
                        raise ValueError("Duplicate reading")
                    labels[reader][f] = parsed[k]
        statuses[reader][status] += 1
    return labels, dict(
        status=statuses, cost=cost, receipts_sha256=sha(packed(hashes)), packets=len(jobs)
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("run", "recover"))
    args = p.parse_args()
    rows, forms, gen = rows_and_forms()
    jobs, maps = compile_readers(forms)
    plan = dict(
        jobs=live.inventory(jobs),
        form_map=sha(packed([(r["id"], r["form"]) for r in rows])),
        instructions=sha(INSTRUCTIONS.encode()),
        forms=len(forms),
        packets=len(jobs),
    )
    with live.exclusive("readings"):
        live.lock_file(RUN / "readers-lock.json", plan)
        if args.action == "run":
            print("Independent reading:", plan, flush=True)
            live.dispatch("readers", jobs, CONFIG["reader_budget_usd"], reader=True)
        labels, stats = read_results(jobs, maps)
    all_fields = tuple(dict.fromkeys((*SCHEMA["b1"], *SCHEMA["b2"])))
    for row in rows:
        for reader in READERS:
            v = labels[reader].get(row["form"], {})
            for field in all_fields:
                row[reader + "_" + field] = v.get(field, "")
        for field in all_fields:
            a, b = (row[k + "_" + field] for k in READERS)
            if not a or not b:
                final = ""
            else:
                final = a if a == b else "unclear"
            row["final_" + field] = final
    RESULTS.mkdir(exist_ok=True)
    raw = csv_bytes(rows)
    (RESULTS / "slots.csv").write_bytes(raw)
    budgets = dict(generation=gen, readers=stats, reader_lock=plan, slots_sha256=sha(raw))
    live.lock_file(RESULTS / "coverage.json", budgets)
    # Individual evidence notes and packets remain private with raw provider records.
    live.lock_file(RUN / "original-readings.json", labels)
    print("Recovered", len(rows), "planned slots,", len(forms), "distinct selected forms.", flush=True)


if __name__ == "__main__":
    main()
