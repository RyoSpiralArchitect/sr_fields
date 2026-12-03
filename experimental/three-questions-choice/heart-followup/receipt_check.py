"""Verify the actual factorial payloads against the first study and reconstruct the main paired contrasts."""

import csv
from collections import Counter
from hashlib import sha256
import itertools
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from experiment import design, original, SEEDS


def check():
    jobs, design_rows, lock = design()
    assert lock == json.loads((HERE / "design-lock.json").read_text())
    original_jobs, original_rows, _ = original.design()
    menus = {}
    anchors = {}
    for k, _, raw, _, _ in original_jobs:
        r = original_rows[k]
        if r["language"] == "en":
            body = json.loads(raw)
            menus[r["order"]] = body["messages"][1]
            anchors[r["policy"]] = body["messages"][0]["content"]
    base = anchors["baseline"]
    full_card = json.loads(anchors["HeartField"][len(base) :])["fields"][0]
    all_cards = json.loads(anchors["all"][len(base) :])["fields"]
    by_coord = {}
    for k, _, raw, _, _ in jobs:
        b = json.loads(raw)
        r = design_rows[k]
        pol = r["policy"]
        prompt = b["messages"][0]["content"]
        assert b["messages"][1] == menus[r["order"]]
        if pol in ("baseline", "all"):
            assert prompt == anchors[pol]
        elif pol == "other11":
            assert json.loads(prompt[len(base) :])["fields"] == [c for c in all_cards if c != full_card]
        else:
            label, mask = pol.split("-")
            (card,) = json.loads(prompt[len(base) :])["fields"]
            assert card["id"] == ("HeartField" if label == "real" else "FieldCard")
            assert card["when"] == (full_card["when"] if mask[0] == "1" else "")
            assert card["moves"] == [v for n, v in enumerate(full_card["moves"], 1) if mask[n] == "1"]
            if pol == "real-1111":
                assert prompt == anchors["HeartField"]
        assert b["seed"] in SEEDS
        by_coord[r["order"], r["seed"], pol] = k
    assert len(by_coord) == 35 * 6 * 32
    coverage = json.loads((HERE / "results/coverage.json").read_text())
    p = HERE / "results/observations.csv"
    assert sha256(p.read_bytes()).hexdigest() == coverage["observations_sha256"]
    with p.open(newline="") as f:
        observed = {r["id"]: r for r in csv.DictReader(f)}
    assert set(observed) == set(design_rows)
    for k, r in observed.items():
        assert all(r[field] == str(value) for field, value in design_rows[k].items())
        if r["status"] == "completed":
            assert r["choice"] == r["order"][int(r["position"]) - 1] and r["reason"].strip()
    comparisons = []
    for left, right in [
        ("real-1111", "baseline"),
        ("real-1111", "alias-1111"),
        ("all", "other11"),
        ("real-0000", "alias-0000"),
        ("real-1111", "real-0111"),
        ("real-1111", "real-1011"),
        ("real-1111", "real-1101"),
        ("real-1111", "real-1110"),
    ]:
        pairs = Counter()
        for order, seed in itertools.product(menus, SEEDS):
            a, b = [observed[by_coord[order, seed, arm]] for arm in (left, right)]
            if a["status"] == b["status"] == "completed":
                pairs[int(a["choice"] == "3"), int(b["choice"] == "3")] += 1
        comparisons.append(
            dict(
                left=left,
                right=right,
                n=pairs.total(),
                choices_left=pairs[1, 0] + pairs[1, 1],
                choices_right=pairs[0, 1] + pairs[1, 1],
                gain=pairs[1, 0],
                loss=pairs[0, 1],
            )
        )
    print(json.dumps(comparisons, indent=1))


if __name__ == "__main__":
    check()
