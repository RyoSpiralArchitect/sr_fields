"""Check the subclause design, published observations and optional private provider journal offline."""

import argparse
from collections import Counter
from contextlib import closing
import csv
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import experiment

sys.path.insert(0, str(HERE.parent))
import run as original

SEEDS = range(93101, 93133)
ORDERS = {"".join(order) for order in permutations("123")}
SCENES = ("none", "heard", "bounds", "both")
MOVES = ("none", "ack", "wait", "both")
ANCHORS = {
    "baseline": "baseline",
    "intact": "real-1111",
    "src-none-none": "real-0000",
    "src-both-none": "real-1000",
    "src-none-both": "real-0100",
    "src-both-both": "real-1100",
}


def read_json(path):
    return json.loads(path.read_bytes())


def original_requests():
    jobs, rows, lock = original.design()
    assert lock == read_json(HERE.parent / "design-lock.json")
    templates = {}
    for key, _, raw, _, _ in jobs:
        row = rows[key]
        if (
            row["language"] == "en"
            and row["policy"] == "baseline"
            and row["seed"] == original.CONFIG["first_seed"]
        ):
            templates[row["order"]] = json.loads(raw)
    assert set(templates) == ORDERS
    return templates


def check_cards(systems, base):
    old = read_json(HERE.parent / "heart-followup/design-lock.json")
    for arm, old_arm in ANCHORS.items():
        assert (
            sha256(systems[arm].encode()).hexdigest() == old["instructions"][old_arm]
        ), arm
    cards = {}
    for arm, system in systems.items():
        if arm == "baseline":
            assert system == base
            continue
        assert system.startswith(base + "\n\n")
        wrapper = json.loads(system[len(base) :])
        assert set(wrapper) == {"fields"} and len(wrapper["fields"]) == 1
        (card,) = wrapper["fields"]
        assert card["id"] == "HeartField" and set(card) == {"id", "when", "moves"}
        cards[arm] = card

    words = read_json(HERE / "wording.json")
    for version in ("src", "alt"):
        for scene, move in product(SCENES, MOVES):
            arm = f"{version}-{scene}-{move}"
            if scene == move == "none":
                arm = "src-none-none"
            card = cards[arm]
            when = words[version]["scene"][scene]
            instruction = words[version]["move"][move]
            moves = [instruction] if instruction else []
            assert card["when"] == when and card["moves"] == moves
            assert bool(when) == (scene != "none")
            assert len(moves) == (0 if move == "none" else 1)
            assert all(m not in cards["intact"]["moves"][1:] for m in moves)
    full = cards["src-both-both"]
    neutral = cards["neutral-neutral"]
    assert neutral["when"] == words["format_control"]["scene"]
    assert neutral["moves"] == [words["format_control"]["move"]]
    assert cards["neutral-both"] == dict(full, when=neutral["when"])
    assert cards["both-neutral"] == dict(full, moves=neutral["moves"])
    assert len(neutral["when"].split()) == len(full["when"].split())
    assert len(neutral["moves"][0].split()) == len(full["moves"][0].split())


def check_design():
    jobs, rows, lock = experiment.design()
    assert lock == read_json(HERE / "design-lock.json")
    templates = original_requests()
    arms = {f"{v}-{s}-{m}" for v, s, m in product(("src", "alt"), SCENES, MOVES)}
    arms.remove("alt-none-none")
    arms.update(
        ("baseline", "intact", "neutral-neutral", "neutral-both", "both-neutral")
    )
    assert len(arms) == 36
    assert len(jobs) == len(rows) == lock["requests"] == 36 * 6 * 32
    seen, systems = set(), {}
    for key, model, raw, tokens, usd in jobs:
        row = rows[key]
        policy, order, seed = row["policy"], row["order"], row["seed"]
        assert row["id"] == key and row["language"] == "en"
        body = json.loads(raw)
        assert original.live.cost_limit(body) == (tokens, usd)
        template = templates[order]
        system = body["messages"][0]["content"]
        assert systems.setdefault(policy, system) == system
        assert body == dict(
            template,
            seed=seed,
            messages=[dict(role="system", content=system), template["messages"][1]],
        )
        assert body["model"] == model == original.MODEL
        seen.add((policy, order, seed))
    assert seen == set(product(arms, ORDERS, SEEDS))
    assert len(set(systems.values())) == len(arms)
    assert original.live.inventory(jobs) == lock["ordered_payloads_sha256"]
    envelope = round(sum(j[-1] for j in jobs), 6)
    assert envelope == lock["maximum_rate_card_usd"] < original.CONFIG["budget_usd"]
    check_cards(systems, templates["123"]["messages"][0]["content"])
    return jobs, rows, lock


def check_public(rows):
    dest = HERE / "results"
    coverage = read_json(dest / "coverage.json")
    path = dest / "observations.csv"
    assert sha256(path.read_bytes()).hexdigest() == coverage["observations_sha256"]
    with path.open(newline="", encoding="utf-8") as f:
        observations = list(csv.DictReader(f))
    assert len(observations) == coverage["planned"] == coverage["sent"] == len(rows)
    assert {r["id"] for r in observations} == set(rows)
    assert dict(Counter(r["status"] for r in observations)) == coverage["status"]
    for r in observations:
        assert all(str(v) == r[k] for k, v in rows[r["id"]].items())
        if r["status"] == "completed":
            assert r["position"] in {"1", "2", "3"} and r["reason"].strip()
            assert r["choice"] == r["order"][int(r["position"]) - 1]
        else:
            assert not any(r[k] for k in ("choice", "position", "reason"))
    return coverage, {r["id"]: r for r in observations}


def check_journal(path, jobs, lock, observations, coverage):
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        meta = dict(db.execute("select name, value from meta"))
        assert meta["request_inventory_sha256"] == lock["ordered_payloads_sha256"]
        receipts = {r["id"]: r for r in db.execute("select * from attempt")}
    assert set(receipts) == set(observations)
    hashes, usage, fingerprints = [], Counter(), Counter()
    cost = unknown_bound = 0.0
    for key, model, raw, token_limit, cost_limit in jobs:
        rec = receipts[key]
        row = observations[key]
        assert (rec["model"], rec["request_sha256"], rec["max_cost"]) == (
            model,
            sha256(raw).hexdigest(),
            cost_limit,
        )
        status, message = original.live.response(rec)
        if status == "completed":
            try:
                parts = json.loads(message)
                valid = (
                    isinstance(parts, dict)
                    and set(parts) == {"reason", "position"}
                    and type(parts["position"]) is int
                    and parts["position"] in (1, 2, 3)
                    and isinstance(parts["reason"], str)
                    and bool(parts["reason"].strip())
                )
            except ValueError:
                valid = False
            if valid:
                assert (
                    parts["reason"] == row["reason"]
                    and str(parts["position"]) == row["position"]
                )
            else:
                status = "invalid_schema"
        assert status == row["status"]
        metered = original.live.transport.meter(rec["body"], original.live.RATES[model])
        if metered:
            usage.update(metered[0])
            cost += metered[1]
            assert (
                metered[0]["input"]
                <= token_limit - original.CONFIG["max_completion_tokens"]
            )
            fp = json.loads(rec["body"]).get("system_fingerprint")
            fingerprints[
                sha256(fp.encode()).hexdigest()[:12] if fp else "unreported"
            ] += 1
        else:
            unknown_bound += cost_limit
        body_hash = sha256(rec["body"]).hexdigest() if rec["body"] else None
        hashes.append([key, rec["http"], rec["error"], body_hash])
    assert (
        sha256(original.live.packed(hashes)).hexdigest() == coverage["receipts_sha256"]
    )
    assert (
        dict(usage) == coverage["usage"]
        and dict(fingerprints) == coverage["fingerprints"]
    )
    assert (
        round(cost, 8) == coverage["usage_estimate_usd"]
        and round(unknown_bound, 8) == coverage["unknown_max_usd"]
    )
    assert cost + unknown_bound <= original.CONFIG["budget_usd"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design-only", action="store_true")
    args = parser.parse_args()
    jobs, rows, lock = check_design()
    print(
        f"Verified {len(jobs)} frozen requests and {len(ANCHORS)} unchanged anchor policies."
    )
    if not args.design_only:
        coverage, observations = check_public(rows)
        print(f"Matched public receipt and design to all {len(rows)} observation IDs.")
        journal = experiment.RUN / "generation.sqlite3"
        if journal.exists():
            check_journal(journal, jobs, lock, observations, coverage)
            print(
                f"Reconciled {len(jobs)} private receipts, response statuses, selections, reasons and usage."
            )
