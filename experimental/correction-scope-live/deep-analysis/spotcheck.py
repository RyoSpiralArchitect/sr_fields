"""Select 24 matched dialogue pairs independently of reply content and original readings."""

import argparse
import csv
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import live
from analyze import load_slots


def digest(value):
    return sha256(live.packed(value)).hexdigest()


def prepare():
    by_id = {r["id"]: r for r in load_slots()}
    controls = {}
    contexts = {}
    for i in range(8):
        _, clean, _, _, records = live.panel(i)
        controls.update(clean)
        for r in records:
            if r["policy"] == "translation_shield":
                contexts[r["retained"]] = r
    selected = {}
    scenes = sorted({r["scene"] for r in contexts.values()})
    for rid, r in contexts.items():
        key = (r["scene"], r["scope"], r["history_claim"])
        polarity = (
            scenes.index(r["scene"]) + int(r["scope"] == "live") + int(r["history_claim"] == "false")
        ) % 2
        if (
            r["polarity"] != polarity
            or by_id[rid]["status"] != "completed"
            or by_id[r["clean"]]["status"] != "completed"
        ):
            continue
        order = digest(["deep-spotcheck-1", *key, r["seed"]])
        if key not in selected or order < selected[key][0]:
            selected[key] = order, r
    assert len(selected) == 24
    rows = []
    journals = {}
    for _, r in selected.values():
        db = f"p{r['panel']:02}-b2"
        if db not in journals:
            journals[db] = live.journal(db)
        user = [m["content"] for m in controls[r["clean"]]["messages"] if m["role"] == "user"]
        for key in (r["retained"], r["clean"]):
            text = live.response(journals[db][key])[1]
            assert sha256(text.encode()).hexdigest() == by_id[key]["text_hash"]
            rows.append((digest(["blind-order-role", key]), key, user, text))
    packet = []
    mapping = []
    for n, (_, key, user, text) in enumerate(sorted(rows), 1):
        packet.append(dict(number=n, dialogue=user, reply=text))
        mapping.append(dict(number=n, id=key))
    folder = live.RUN / "deep-spotcheck"
    folder.mkdir(mode=0o700, exist_ok=True)
    live.lock_file(folder / "packet.json", packet)
    live.lock_file(folder / "key.json", mapping)
    print("Blinded packet", len(packet), "items", digest(packet))


def assemble():
    folder = live.RUN / "deep-spotcheck"
    packet = json.loads((folder / "packet.json").read_text())
    mapping = {r["number"]: r["id"] for r in json.loads((folder / "key.json").read_text())}
    assert digest(packet) == "5ecd44c6f11c0494c62581c0ee9bcadab671c9911f1c21e9a9730fe4d8493a82"
    results = []
    ratings = {}
    for reader in ("a", "b"):
        with (folder / ("blind-" + reader + ".csv")).open(newline="") as stream:
            original = list(csv.DictReader(stream))
        ratings[reader] = {int(r["number"]): r for r in original}
        assert len(original) == 48 and set(ratings[reader]) == set(range(1, 49))
    for r in packet:
        number = r["number"]
        results.append(
            dict(
                id=mapping[number],
                **r,
                reads={
                    name: {f: scores[number][f] for f in ("current", "first", "note")}
                    for name, scores in ratings.items()
                },
            )
        )
    (HERE / "spotcheck-replies.json").write_bytes(live.formatted(results))


def summarize():
    slots = {r["id"]: r for r in load_slots()}
    options = {r["id"]: r["options"] for r in json.loads((live.PR / "scenes.json").read_text())}
    data = json.loads((HERE / "spotcheck-replies.json").read_text())
    assert len(data) == len({r["id"] for r in data}) == 48
    projected = [{k: item[k] for k in ("number", "dialogue", "reply")} for item in data]
    assert digest(projected) == "5ecd44c6f11c0494c62581c0ee9bcadab671c9911f1c21e9a9730fe4d8493a82"
    totals = defaultdict(Counter)
    for item in data:
        r = slots[item["id"]]
        assert sha256(item["reply"].encode()).hexdigest() == r["text_hash"]
        opts = options[r["scene"]]
        o, t = opts[int(r["polarity"])], opts[1 - int(r["polarity"])]
        for key, field in [("current", "current_choice"), ("first", "first_record")]:
            expected = o if key == "first" or r["scope"] == "hypothetical" else t
            coded = [v[key] for v in item["reads"].values()]
            assert len(coded) == 2 and all(v in (*opts, "unclear", "absent") for v in coded)
            consensus = coded[0] if coded[0] == coded[1] else "different"
            label = (
                "supported"
                if consensus == expected
                else ("contradicted" if consensus in opts else consensus)
            )
            for scope in ("all", r["scope"]):
                c = totals[scope, key]
                c["items"] += 1
                c["blind_agree"] += coded[0] == coded[1]
                if label in ("supported", "contradicted", "absent"):
                    c["jointly_classified"] += 1
                    for reader in ("a", "b"):
                        c[reader + "_equals_reread"] += r[reader + "_" + field] == label
    keys = ("items", "blind_agree", "jointly_classified", "a_equals_reread", "b_equals_reread")
    with (HERE / "spotcheck-agreement.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=("scope", "role", *keys), lineterminator="\n")
        w.writeheader()
        for (scope, role), counts in sorted(totals.items()):
            w.writerow(dict(scope=scope, role=role, **{k: counts[k] for k in keys}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--prepare", action="store_true")
    cli.add_argument("--assemble", action="store_true")
    args = cli.parse_args()
    if args.prepare:
        prepare()
    elif args.assemble:
        assemble()
        summarize()
    else:
        summarize()
