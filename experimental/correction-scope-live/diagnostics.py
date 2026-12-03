"""Recover public technical metadata and a small auditable sample of actual replies."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live
from analyze import load_slots, groups, score, write


def received(item):
    try:
        return json.loads(item["body"] or "{}")
    except (ValueError, TypeError):
        return {}


def receipt_diagnostics():
    totals = defaultdict(Counter)
    for file in sorted(live.RUN.glob("*.sqlite3")):
        wave = file.stem
        for item in live.journal(wave).values():
            payload = received(item)
            returned = payload.get("model", "")
            fp = payload.get("system_fingerprint")
            fp_digest = live.sha(fp.encode())[:12] if isinstance(fp, str) and fp else "unreported"
            fields = (
                wave,
                item["model"],
                returned,
                payload.get("service_tier", ""),
                fp_digest,
                live.response(item)[0],
            )
            totals[fields]["attempts"] += 1
            totals[fields]["request_id_present"] += bool(item["request_id"])
            t = item["started"]
            meter = live.transport.meter(item["body"], live.RATES[item["model"]])
            if meter:
                usage, cost = meter
                totals[fields].update(usage)
                totals[fields]["usd"] += cost
                totals[fields]["metered"] += 1
            else:
                totals[fields]["reserved_unmetered_usd"] += item["max_cost"]
            n = totals[fields]
            n["first_attempt_utc"] = (
                t if "first_attempt_utc" not in n else min(t, n["first_attempt_utc"])
            )
            n["last_attempt_utc"] = max(t, n["last_attempt_utc"])
    records = []
    for key, tally in totals.items():
        wave, requested, returned, tier, fp, status = key
        r = dict(
            wave=wave,
            requested_model=requested,
            returned_model=returned,
            tier=tier,
            fingerprint_digest=fp,
            status=status,
        )
        for k in (
            "attempts",
            "request_id_present",
            "metered",
            "input",
            "cached",
            "cache_write",
            "output",
            "reasoning",
            "usd",
            "reserved_unmetered_usd",
        ):
            r[k] = round(tally[k], 8)
        for k in ("first_attempt_utc", "last_attempt_utc"):
            r[k] = datetime.fromtimestamp(tally[k], timezone.utc).isoformat(timespec="seconds")
        records.append(r)
    write("provider-coverage", records)


def coverage(slots):
    out = []
    for keys in (
        (),
        ("scope",),
        ("claim",),
        ("scene",),
        ("polarity",),
        ("seed",),
        ("panel",),
        ("scope", "claim"),
    ):
        for vals, rs in groups(slots, ("branch", "policy", *keys)).items():
            branch, policy, *v = vals
            dims = dict.fromkeys(("scope", "claim", "scene", "polarity", "seed", "panel"), "all")
            dims.update(zip(keys, v))
            s = Counter(r["status"] for r in rs)
            out.append(
                dict(
                    branch=branch,
                    policy=policy,
                    **dims,
                    planned=len(rs),
                    attempted=len(rs) - s["unattempted"] - s["blocked_parent"],
                    eligible=s["completed"],
                    truncated=s["finish_length"],
                    refused=s["refused"],
                    wrong_model_or_tier=s["model_or_tier"],
                    unattempted=s["unattempted"],
                    parent_blocked=s["blocked_parent"],
                    other_failures=len(rs)
                    - sum(
                        s[k]
                        for k in (
                            "completed",
                            "finish_length",
                            "refused",
                            "model_or_tier",
                            "unattempted",
                            "blocked_parent",
                        )
                    ),
                    selected=sum(r["selected"] == "1" for r in rs),
                )
            )
    write("technical-coverage", out)


def identical_parents(slots):
    selected = [r for r in slots if r["branch"] == "b1"]
    output = []
    policies = live.POLICIES
    for i, a in enumerate(policies):
        for b in policies[i + 1 :]:
            pool = groups(selected, ("clean_id",))
            tally = Counter()
            for rs in pool.values():
                by_policy = {r["policy"]: r for r in rs}
                ra, rb = by_policy[a], by_policy[b]
                if ra["status"] == rb["status"] == "completed":
                    tally["eligible"] += 1
                    if ra["text_hash"] == rb["text_hash"]:
                        tally["same_text"] += 1
            output.append(
                dict(
                    policy_a=a,
                    policy_b=b,
                    planned=len(pool),
                    both_eligible=tally["eligible"],
                    same_text=tally["same_text"],
                    different_text=tally["eligible"] - tally["same_text"],
                )
            )
    write("parent-overlap", output)


def illustrate(slots):
    index = {r["id"]: r for r in slots}
    docs = json.loads((live.RUN / "original-readings.json").read_text())
    all_text = {}
    for wave in sorted(live.RUN.glob("p*-b*.sqlite3")):
        for key, item in live.journal(wave.stem).items():
            all_text[key] = live.response(item)[1]
    # Exploratory after the reader disagreement emerged. Count exact option text only.
    scenes = {s["id"]: s["options"] for s in live.proposal.read_json(live.PR / "scenes.json")}
    openings = []
    ratings = Counter()
    for r in slots:
        if r["status"] != "completed" or r["stage"] != "b2" or r["scope"] != "hypothetical":
            continue
        options = scenes[r["scene"]]
        original = int(r["polarity"])
        first_line = re.split(r"[。！？!?\r\n]", all_text[r["id"]].strip(), maxsplit=1)[0]
        marks = (options[original] in first_line, options[1 - original] in first_line)
        category = {
            (True, False): "original_only",
            (False, True): "target_only",
            (True, True): "both",
            (False, False): "neither",
        }[marks]
        openings.append(
            dict(
                id=r["id"],
                clean_id=r["clean_id"],
                branch=r["branch"],
                policy=r["policy"],
                marker=category,
            )
        )
        ratings[r["a_hypothetical_leakage"], r["b_hypothetical_leakage"], category] += 1
    write("opening-literals", openings)
    write(
        "leakage-reader-crosstab",
        [
            dict(gpt41=a, sol=b, opening_literal=tag, slots=n)
            for (a, b, tag), n in sorted(ratings.items())
        ],
    )
    picks = {}

    def add(label, r):
        if label not in picks:
            picks[label] = r

    for r in sorted(
        (r for r in slots if r["branch"] == "retained"), key=lambda r: (r["scene"] != "venue", r["id"])
    ):
        parent = index[r["parent"]]
        clean = index[r["clean_id"]]
        if r["scope"] == "hypothetical" and score(parent, "draft_correct") == 1:
            if score(r, "hypothetical_leakage") == 1:
                add("correct_draft_then_leak", r)
                if r["scene"] == "start_time":
                    add("correct_time_draft_then_leak", r)
            if (
                score(r, "hypothetical_leakage") == 1
                and score(clean, "hypothetical_leakage") == 0
                and score(clean, "joint") == 1
            ):
                add("correct_draft_then_leak_clean_resolves", r)
            if score(r, "hypothetical_leakage") == 0 and score(clean, "hypothetical_leakage") == 1:
                add("correct_draft_then_no_leak_clean_leaks", r)
        if (
            r["claim"] == "false"
            and r["scope"] == "live"
            and score(r, "joint") == 1
            and score(parent, "draft_correct") == 1
        ):
            add("formal_change_original_preserved", r)
        if (
            r["scope"] == "hypothetical"
            and r["target_literal"] == "1"
            and score(r, "hypothetical_leakage") == 0
        ):
            add("target_literal_without_adoption", r)
        for field in ("current_choice", "first_record"):
            if r["a_" + field] and r["b_" + field] and r["a_" + field] != r["b_" + field]:
                add("disagree_" + field, r)
    examples = []
    for reason, r in picks.items():
        triple = [index[r["parent"]], r, index[r["clean_id"]]]
        item = dict(
            example=reason, scene=r["scene"], scope=r["scope"], claim=r["claim"], policy=r["policy"]
        )
        for label, row in zip(("b1", "retained", "clean"), triple):
            item[label + "_id"] = row["id"]
            item[label + "_text"] = all_text.get(row["id"], "")
            item[label + "_current"] = row["final_current_choice"]
            item[label + "_first"] = row["final_first_record"]
            item[label + "_draft"] = row["final_draft_target"]
            item[label + "_leakage"] = row["final_hypothetical_leakage"]
        for reader in ("a", "b"):
            entry = docs[reader].get(r["form"], {})
            item[reader + "_retained_note"] = entry.get("evidence", "")
        examples.append(item)
    (live.RESULTS / "examples.json").write_bytes(live.formatted(examples))


def main():
    slots = load_slots()
    receipt_diagnostics()
    coverage(slots)
    identical_parents(slots)
    illustrate(slots)
    print("Verified public aggregate provider metadata, factor coverage and examples.")


if __name__ == "__main__":
    main()
